from flask import Blueprint, render_template
from flask_login import login_required, current_user
from app.models.hotel import Hotel

dashboard_bp = Blueprint('dashboard', __name__)

@dashboard_bp.route('/')
@dashboard_bp.route('/dashboard')
@login_required
def index():
    # Lấy 6 khách sạn top rating làm popular
    popular_hotels = Hotel.query.order_by(Hotel.rating.desc()).limit(6).all()
    return render_template('dashboard/index.html', user=current_user, hotels=popular_hotels)