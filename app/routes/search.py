from flask import Blueprint, render_template, request
from flask_login import login_required
from app.models.hotel import Hotel

search_bp = Blueprint('search', __name__)

@search_bp.route('/')
@login_required
def results():
    query = request.args.get('q', '')
    min_price = request.args.get('min_price', type=int, default=0)
    
    # Logic tìm kiếm cơ bản
    hotels_query = Hotel.query
    if query:
        hotels_query = hotels_query.filter(Hotel.name.contains(query) | Hotel.city.contains(query))
    
    hotels_query = hotels_query.filter(Hotel.price >= min_price)
    results = hotels_query.limit(50).all()
    
    return render_template('search/results.html', hotels=results, query=query)