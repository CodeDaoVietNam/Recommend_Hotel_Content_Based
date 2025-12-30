import os
import random
from app import create_app, db
from app.models.user import User
from app.models.hotel import Hotel

app = create_app()

def initialize_database():
    """Hàm này sẽ chạy trước khi server bật để đảm bảo DB luôn sẵn sàng"""
    with app.app_context():
        # 1. Kiểm tra file DB có tồn tại không (với SQLite)
        db_path = os.path.join(app.root_path, '..', 'hotel_finder.db')
        db_exists = os.path.exists(db_path)
        
        # 2. Tạo bảng (nếu chưa có bảng nào)
        db.create_all()
        
        # 3. Kiểm tra xem đã có dữ liệu chưa (tránh tạo trùng lặp mỗi khi chạy lại)
        if not User.query.filter_by(email='admin@hotel.com').first():
            print("⚡ Đang khởi tạo dữ liệu lần đầu...")
            
            # --- Tạo Admin ---
            admin = User(username='Admin', email='admin@hotel.com', password_hash='123456')
            db.session.add(admin)
            print("   -> Đã tạo Admin (admin@hotel.com)")

            # --- Tạo dữ liệu mẫu Khách sạn (nếu bảng hotel trống) ---
            if Hotel.query.count() == 0:
                cities = ['Hanoi', 'Ho Chi Minh', 'Da Nang', 'Nha Trang', 'Dalat']
                prefixes = ['Grand', 'Royal', 'Luxury', 'Sunny', 'Blue', 'Hidden', 'Central']
                types = ['Hotel', 'Resort', 'Villa', 'Homestay']
                
                print("   -> Đang sinh 50 khách sạn mẫu...")
                for i in range(50):
                    name = f"{random.choice(prefixes)} {random.choice(types)} {i+1}"
                    city = random.choice(cities)
                    
                    # Logic giá tiền theo sao
                    stars = random.randint(3, 5)
                    base_price = stars * 200000 + random.randint(0, 500000)
                    
                    h = Hotel(
                        name=name,
                        city=city,
                        price=base_price,
                        rating=round(random.uniform(3.5, 5.0), 1),
                        facilities="Pool,Wifi,Spa,Parking,Gym,Restaurant",
                        image_url="" # Có thể thêm link ảnh placeholder nếu muốn
                    )
                    db.session.add(h)
                
            db.session.commit()
            print("✅ KHỞI TẠO DỮ LIỆU THÀNH CÔNG!")
        else:
            print("✅ Database đã tồn tại và sẵn sàng.")

if __name__ == '__main__':
    # Gọi hàm khởi tạo trước khi run server
    initialize_database()
    
    print("\n🚀 Server đang chạy tại: http://127.0.0.1:5000")
    print("👉 Tài khoản Admin: admin@hotel.com | 123456")
    app.run(debug=True)