import os

class Config:
    SECRET_KEY = 'dev-key-very-secret'
    BASE_DIR = os.path.abspath(os.path.dirname(os.path.dirname(__file__)))
    # Sử dụng SQLite cho nhanh, tự động tạo file app.db ở root
    SQLALCHEMY_DATABASE_URI = 'sqlite:///' + os.path.join(BASE_DIR, 'hotel_finder.db')
    SQLALCHEMY_TRACK_MODIFICATIONS = False