from flask import Blueprint, render_template
from flask_login import login_required
from sqlalchemy import func
from app import db
from app.models.hotel import Hotel

dashboard_bp = Blueprint('dashboard', __name__)

@dashboard_bp.route('/')
@dashboard_bp.route('/dashboard')
# @login_required
def index():
    # 1. Truy vấn SQL: "Chọn Thành phố và Đếm số lượng, sau đó Gom nhóm theo Thành phố, Sắp xếp giảm dần"
    # Tương đương SQL: SELECT city, COUNT(id) FROM hotels GROUP BY city ORDER BY COUNT(id) DESC LIMIT 5
    
    top_cities_data = db.session.query(
        Hotel.city, 
        func.count(Hotel.id).label('total')
    ).group_by(Hotel.city).order_by(func.count(Hotel.id).desc()).limit(5).all()
    
    # Kết quả trả về sẽ là list các tuple: [('Hanoi', 150), ('Da Nang', 120), ...]

    return render_template('dashboard/index.html', top_cities=top_cities_data)