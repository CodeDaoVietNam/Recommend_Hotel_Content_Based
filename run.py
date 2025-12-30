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
        
        # Đường dẫn tới file CSV dữ liệu gốc của bạn
        # Đảm bảo bạn đã để file HOTEL_RS_DATASET.csv vào đúng chỗ nhé!
        csv_path = os.path.join(app.root_path, '..', 'data', 'processed_data', 'HOTEL_RS_DATASET.csv')

        # 1. Tạo bảng mới
        if not os.path.exists(db_path):
            print("⚡ Database chưa tồn tại. Đang tạo mới...")
        db.create_all()

        # 2. Tạo Admin (nếu chưa có)
        if not User.query.filter_by(email='admin@hotel.com').first():
            print("⚡ Đang tạo Admin...")
            admin = User(username='Admin', email='admin@hotel.com', password_hash='123456')
            db.session.add(admin)
            db.session.commit()

        # 3. Import dữ liệu từ CSV
        if Hotel.query.count() == 0:
            print(f"⚡ Đang đọc dữ liệu từ: {csv_path}")
            
            try:
                # Đọc CSV
                df = pd.read_csv(csv_path)
                
                # Xử lý NaN (giá trị rỗng) -> thành None để Python hiểu
                df = df.replace({np.nan: None})
                
                print(f" -> Tìm thấy {len(df)} dòng. Đang import vào Database...")
                
                count = 0
                for index, row in df.iterrows():
                    
                    # --- Xử lý làm sạch giá tiền (Quan trọng) ---
                    # Giá trong CSV có thể là string kiểu "2,000,000" hoặc float
                    try:
                        raw_price = row.get('price', 0)
                        if isinstance(raw_price, str):
                            # Xóa dấu phẩy, ký tự lạ nếu có
                            clean_price = ''.join(filter(str.isdigit, raw_price))
                            price_val = int(clean_price) if clean_price else 0
                        else:
                            price_val = int(float(raw_price or 0))
                    except:
                        price_val = 0

                    # --- Ánh xạ cột CSV -> Cột Database ---
                    hotel = Hotel(
                        hotel_id_csv = str(row.get('hotelId', '')),
                        name = str(row.get('name', 'Unknown Hotel')),
                        city = str(row.get('city', 'Unknown')),
                        type = str(row.get('type', 'Hotel')),
                        
                        latitude = float(row.get('latitude') or 0.0),
                        longitude = float(row.get('longitude') or 0.0),
                        
                        price = price_val,
                        
                        rating = float(row.get('overall_rating') or 0.0),
                        reviews_count = int(float(row.get('reviews_count') or 0)),
                        location_rating = float(row.get('location_rating') or 0.0),
                        hotel_class = float(row.get('hotel_class') or 3.0),
                        
                        check_in = str(row.get('check_in', '')),
                        check_out = str(row.get('check_out', '')),
                        
                        facilities = str(row.get('facilityDetail', '')),
                        excluded_amenities = str(row.get('excluded_amenities', '')),
                        free_cancellation = str(row.get('free_cancellation', '')),
                        
                        nearby_places = str(row.get('nearby_places', '')),
                        essential_info = str(row.get('essential_info', '')),
                        review_summary = str(row.get('review_summary', ''))
                    )
                    
                    db.session.add(hotel)
                    count += 1
                    
                    # Cứ 100 dòng lưu 1 lần
                    if count % 100 == 0:
                        db.session.commit()
                        print(f"    -> Đã xử lý {count} dòng...")

                db.session.commit()
                print(f"✅ HOÀN TẤT! Đã import thành công {count} khách sạn.")
                
            except Exception as e:
                print(f"❌ LỖI KHI IMPORT: {e}")
                # In chi tiết lỗi để debug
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