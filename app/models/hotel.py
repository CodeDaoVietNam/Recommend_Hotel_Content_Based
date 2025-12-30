from app import db

class Hotel(db.Model):
    __tablename__ = 'hotels'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(255), nullable=False)
    city = db.Column(db.String(100))
    price = db.Column(db.Float)
    rating = db.Column(db.Float)
    facilities = db.Column(db.String(500)) # Lưu chuỗi dạng "Pool,Wifi,Gym" cho đơn giản
    image_url = db.Column(db.String(255))
    
    def get_facilities_list(self):
        return self.facilities.split(',') if self.facilities else []