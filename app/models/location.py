from app import db

class City(db.Model):
    __tablename__ = 'cities'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    image_url = db.Column(db.String(255))
    total_hotels = db.Column(db.Integer, default=0)
    
    hotels = db.relationship('Hotel', backref='city', lazy=True)