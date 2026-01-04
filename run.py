import os
import random
import numpy as np
import pandas as pd
from app import create_app, db
from app.models.user import User
from app.models.hotel import Hotel

app = create_app()

def initialize_database():
    with app.app_context():
        db_path = os.path.join(app.root_path, '..', 'hotel_finder.db')
        
        # --- 1. CẤU HÌNH ĐƯỜNG DẪN TỚI FILE ĐÃ PRE-PROCESS ---
        # Đảm bảo file nằm ở: RECOMMEND_HOTEL/data/processed_data/HOTEL_PREPROCESSED_FULL.csv
        csv_path = os.path.join(app.root_path, '..', 'data', 'processed_data', 'HOTEL_PREPROCESSED_FULL.csv')

        # Tạo bảng nếu chưa có
        db.create_all()

        # Tạo Admin mặc định
        if not User.query.filter_by(email='admin@hotel.com').first():
            print("⚡ Đang tạo Admin...")
            admin = User(username='Admin', email='admin@hotel.com', password_hash='123456')
            db.session.add(admin)
            db.session.commit()

        # --- 2. IMPORT DỮ LIỆU ---
        # Chỉ import nếu bảng khách sạn đang trống
        if Hotel.query.count() == 0:
            print(f"⚡ Đang đọc dữ liệu từ: {csv_path}")
            
            try:
                # Đọc CSV
                df = pd.read_csv(csv_path)
                
                # Xử lý NaN thành None
                df = df.replace({np.nan: None})
                
                print(f" -> Tìm thấy {len(df)} dòng. Đang import vào Database...")
                
                count = 0
                for index, row in df.iterrows():
                    
                    # --- Xử lý Giá (price_filled) ---
                    # Vì là 'filled', ta giả định nó là số, nhưng cần ép kiểu cho chắc
                    try:
                        price_val = int(float(row.get('price_filled', 0)))
                    except:
                        price_val = 0

                    # --- ÁNH XẠ CỘT (MAPPING) ---
                    hotel = Hotel(
                        # 1. name_clean -> name
                        name = str(row.get('name_clean', 'Unknown Hotel')),
                        
                        # 2. city -> city
                        city = str(row.get('city', 'Unknown City')),
                        
                        # 3. price_filled -> price
                        price = price_val,
                        
                        # 4. overall_rating -> rating
                        rating = float(row.get('overall_rating') or 0.0),
                        
                        # 5. facility_clean -> facilities
                        # (Lưu nguyên chuỗi đại diện cho list vào DB)
                        facilities = str(row.get('facility_clean', '')),
                        
                        # 6. nearby_clean -> nearby_places
                        nearby_places = str(row.get('nearby_clean', '')),

                        # --- CÁC TRƯỜNG PHỤ (Sinh ngẫu nhiên hoặc để mặc định để App đẹp hơn) ---
                        # Vì file clean có thể thiếu số sao, ta random tạm để giao diện hiển thị sao
                        hotel_class = float(row.get('hotel_class', random.choice([3, 4, 5]))),
                        
                        reviews_count = int(float(row.get('reviews_count') or 0)),
                        
                        # Loại hình: Nếu trong CSV có cột 'type' thì lấy, không thì random
                        type = str(row.get('type', random.choice(['Hotel', 'Resort', 'Homestay']))),
                        address = str(row.get('address', '')),
                        
                        # Ảnh: Dùng ảnh mẫu vì file clean thường không có ảnh
                        image_url = "https://images.unsplash.com/photo-1566073771259-6a8506099945?auto=format&fit=crop&w=800&q=80"
                    )
                    
                    db.session.add(hotel)
                    count += 1
                    
                    if count % 100 == 0:
                        db.session.commit()
                        print(f"    -> Đã xử lý {count} dòng...")

                db.session.commit()
                print(f"✅ HOÀN TẤT! Đã import thành công {count} khách sạn.")
                
            except FileNotFoundError:
                print(f"❌ LỖI: Không tìm thấy file tại {csv_path}")
                print("👉 Hãy kiểm tra lại tên file hoặc đường dẫn thư mục 'data'.")
            except Exception as e:
                print(f"❌ LỖI KHI IMPORT: {e}")
                import traceback
                traceback.print_exc()
        else:
            print("✅ Dữ liệu đã có sẵn trong Database.")

if __name__ == '__main__':
    # Gọi hàm khởi tạo trước khi run server
    initialize_database()
    
    print("\n🚀 Server đang chạy tại: http://127.0.0.1:5000")
    print("👉 Tài khoản Admin: admin@hotel.com | 123456")
    app.run(debug=True)