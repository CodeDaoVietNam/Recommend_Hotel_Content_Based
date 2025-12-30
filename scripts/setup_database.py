import sys
import os
import random

# Thêm path để import được app
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app import create_app, db
from app.models.user import User
from app.models.hotel import Hotel

app = create_app()

def setup():
    with app.app_context():
        # 1. Tạo Tables
        print("⏳ Đang tạo Database Tables...")
        db.create_all()
        
        # 2. Tạo User Admin nếu chưa có
        if not User.query.filter_by(email='admin@hotel.com').first():
            admin = User(username='Admin', email='admin@hotel.com', password_hash='123456')
            db.session.add(admin)
            print("✅ Đã tạo Admin: admin@hotel.com / 123456")

        # 3. Tạo Data Khách sạn Mẫu (Mock Data)
        if Hotel.query.count() == 0:
            print("⏳ Đang sinh 50 khách sạn mẫu...")
            cities = ['Hanoi', 'Ho Chi Minh', 'Da Nang', 'Nha Trang', 'Dalat']
            prefixes = ['Grand', 'Royal', 'Luxury', 'Sunny', 'Blue', 'Hidden']
            types = ['Hotel', 'Resort', 'Villa', 'Homestay']
            
            for i in range(50):
                name = f"{random.choice(prefixes)} {random.choice(types)} {i}"
                h = Hotel(
                    name=name,
                    city=random.choice(cities),
                    price=random.randint(500000, 5000000),
                    rating=round(random.uniform(3.5, 5.0), 1),
                    facilities="Pool,Wifi,Spa,Parking",
                    image_url=""
                )
                db.session.add(h)
            
            db.session.commit()
            print(f"✅ Đã thêm 50 khách sạn vào database.")
        else:
            print("ℹ️ Dữ liệu khách sạn đã tồn tại.")

        print("\n🎉 CÀI ĐẶT HOÀN TẤT!")
        print("👉 Chạy lệnh: python run.py")

if __name__ == "__main__":
    setup()