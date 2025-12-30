from flask import Blueprint, render_template, request
from flask_login import login_required
from sqlalchemy import func # 1. Mang cái này lên đầu
from app.models.hotel import Hotel

search_bp = Blueprint('search', __name__)

@search_bp.route('/')
@login_required
def results():
    # 2. Thêm .strip() để xóa khoảng trắng thừa ở đầu/cuối (Ví dụ: "Hanoi " -> "Hanoi")
    query = request.args.get('q', '').strip() 
    min_price = request.args.get('min_price', type=int, default=0)
    
    hotels_query = Hotel.query
    
    if query:
        # Chuẩn bị từ khóa: Chuyển về chữ thường
        search_term = query.lower()

        # 3. So sánh: Ép tên trong DB về chữ thường v.s. Từ khóa chữ thường
        hotels_query = hotels_query.filter(
            func.lower(Hotel.name).contains(search_term) | 
            func.lower(Hotel.city).contains(search_term)
        )
    
    # Chỉ lọc giá nếu min_price > 0
    if min_price > 0:
        hotels_query = hotels_query.filter(Hotel.price >= min_price)
        
    results = hotels_query.limit(50).all()
    
    return render_template('search/results.html', hotels=results, query=query)