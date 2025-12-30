# app/models/hotel.py
from app import db

class Hotel(db.Model):
    __tablename__ = 'hotels'

    id = db.Column(db.Integer, primary_key=True)
    
    # --- 1. Thông tin cơ bản ---
    hotel_id_csv = db.Column(db.String(50)) # hotelId
    name = db.Column(db.String(200), nullable=False)
    city = db.Column(db.String(100))
    type = db.Column(db.String(50)) # Hotel, Resort...
    
    # --- 2. Vị trí ---
    latitude = db.Column(db.Float)
    longitude = db.Column(db.Float)
    
    # --- 3. Giá & Xếp hạng ---
    price = db.Column(db.Integer) # price
    
    # overall_rating: Điểm đánh giá trung bình (ví dụ 8.5/10) -> Dùng hiển thị chính
    rating = db.Column(db.Float) 
    
    reviews_count = db.Column(db.Integer)
    location_rating = db.Column(db.Float)
    
    # hotel_class: Hạng sao khách sạn (ví dụ 4 sao, 5 sao)
    hotel_class = db.Column(db.Float) 
    
    # --- 4. Chi tiết & Tiện ích ---
    # Map từ 'facilityDetail'
    facilities = db.Column(db.Text) 
    
    # Map từ 'excluded_amenities'
    excluded_amenities = db.Column(db.Text)
    
    # Map từ 'free_cancellation' (Lưu text cho đơn giản)
    free_cancellation = db.Column(db.String(100))
    
    # Map từ 'nearby_places'
    nearby_places = db.Column(db.Text)
    
    # Map từ 'essential_info'
    essential_info = db.Column(db.Text)
    
    # Map từ 'review_summary' -> Sẽ dùng làm mô tả (description) luôn
    review_summary = db.Column(db.Text)

    # --- 5. Giờ giấc ---
    check_in = db.Column(db.String(50))
    check_out = db.Column(db.String(50))
    
    # Link ảnh (Tạm để trống hoặc random sau)
    image_url = db.Column(db.String(500))

    def __repr__(self):
        return f'<Hotel {self.name}>'