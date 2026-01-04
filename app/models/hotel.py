# app/models/hotel.py
from app import db
import json
import ast # Thư viện để parse string dạng list "['a', 'b']" thành list thật

class Hotel(db.Model):
    __tablename__ = 'hotels'

    id = db.Column(db.Integer, primary_key=True)
    
    # --- 1. Thông tin cơ bản (Map từ name_clean, city) ---
    name = db.Column(db.String(500), nullable=False) # name_clean
    city = db.Column(db.String(100))                 # city
    
    # --- 2. Giá & Xếp hạng (Map từ price_filled, overall_rating) ---
    price = db.Column(db.Integer)                    # price_filled
    rating = db.Column(db.Float)                     # overall_rating
    
    # --- 3. Tiện ích & Khu vực (Map từ facility_clean, nearby_clean) ---
    # Lưu ý: Dữ liệu đã clean thường ở dạng chuỗi dài hoặc list string, nên dùng db.Text
    facilities = db.Column(db.Text)                  # facility_clean
    nearby_places = db.Column(db.Text)               # nearby_clean
    
    # --- 4. Các trường bổ trợ (Giữ lại để app không lỗi, có thể để trống hoặc random) ---
    type = db.Column(db.String(50))           # Hotel/Resort...
    image_url = db.Column(db.String(500))     # Link ảnh
    hotel_class = db.Column(db.Float)         # Số sao
    reviews_count = db.Column(db.Integer)     # Số lượng review
    address = db.Column(db.Text)              # address

    def __repr__(self):
        return f'<Hotel {self.name}>'
    
    # --- Helper: Chuyển chuỗi lưu trong DB thành List Python để dùng ở Frontend ---
    def get_facilities_list(self):
        # 1. Nếu dữ liệu trong DB là rỗng hoặc None -> Trả về list rỗng []
        if not self.facilities:
            return []
            
        try:
            # 2. Thử parse string dạng list "['Wifi', 'Pool']"
            data = ast.literal_eval(self.facilities)
            
            # [QUAN TRỌNG] Nếu parse ra kết quả là None (do DB lưu chữ "None") -> Trả về []
            if data is None:
                return []
                
            # Nếu parse ra đúng là List -> trả về data
            if isinstance(data, list):
                return data
                
            # Nếu parse ra cái gì đó không phải list -> Trả về []
            return []
            
        except:
            # 3. Fallback: Nếu lỗi parse (ví dụ lưu dạng "Wifi, Pool"), tách chuỗi theo dấu phẩy
            # Thêm check if x.strip() để tránh tạo ra phần tử rỗng
            return [x.strip() for x in self.facilities.split(',') if x.strip()]
        
        
    def get_nearby_list(self):
        # 1. Nếu dữ liệu trống -> Trả về list rỗng
        if not self.nearby_places:
            return []
            
        try:
            # 2. Thử parse string
            data = ast.literal_eval(self.nearby_places)
            
            # [QUAN TRỌNG] Nếu parse ra None (do DB lưu chữ "None") -> Trả về []
            # Đây chính là dòng sửa lỗi Crash của bạn 👇
            if data is None:
                return []
                
            # Nếu là list thì trả về
            if isinstance(data, list):
                return data
                
            return []
        except:
            # 3. Fallback: Nếu lỗi parse, tách chuỗi theo dấu phẩy
            return [x.strip() for x in self.nearby_places.split(',') if x.strip()]