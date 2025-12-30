from flask import Blueprint, render_template, request
from flask_login import login_required
from sqlalchemy import func # 1. Mang cái này lên đầu
from app.models.hotel import Hotel
from app import db # Import db để query count

search_bp = Blueprint('search', __name__)

@search_bp.route('/')
@login_required
def results():
    # --- 1. LẤY THAM SỐ TỪ URL ---
    query = request.args.get('q', '').strip()
    
    # Giá (Mặc định: 0 - 5.000.000)
    min_price = request.args.get('min_price', type=int, default=0)
    max_price = request.args.get('max_price', type=int, default=5000000)
    
    # Các bộ lọc dạng danh sách (Checkbox)
    # getlist giúp lấy nhiều giá trị cùng 1 tên (vd: type=Hotel&type=Resort)
    selected_types = request.args.getlist('type') 
    selected_facilities = request.args.getlist('facilities')
    selected_neighborhoods = request.args.getlist('neighborhood')

    # --- 2. XÂY DỰNG QUERY CHÍNH ---
    hotels_query = Hotel.query

    # Lọc theo từ khóa (Search Bar)
    if query:
        search_term = query.lower()
        hotels_query = hotels_query.filter(
            func.lower(Hotel.name).contains(search_term) | 
            func.lower(Hotel.city).contains(search_term)
        )

    # Lọc theo Giá
    hotels_query = hotels_query.filter(Hotel.price >= min_price)
    hotels_query = hotels_query.filter(Hotel.price <= max_price)

    # Lọc theo Loại hình (Property Type)
    if selected_types:
        hotels_query = hotels_query.filter(Hotel.type.in_(selected_types))

    # Lọc theo Tiện ích (Facilities) - Dùng vòng lặp để check từng tiện ích
    # Lưu ý: Vì lưu dạng chuỗi trong DB, nên dùng contains
    if selected_facilities:
        conditions = []
        for facility in selected_facilities:
            conditions.append(func.lower(Hotel.facilityDetail).contains(facility.lower()))
        # Dùng or_ nếu muốn "Có cái này HOẶC cái kia", dùng and_ (mặc định) nếu muốn "Phải có tất cả"
        # Ở đây mình để mặc định là phải có tất cả các tiện ích đã chọn
        for condition in conditions:
            hotels_query = hotels_query.filter(condition)

    # Lọc theo Khu vực (Neighborhood)
    if selected_neighborhoods:
        conditions = []
        for area in selected_neighborhoods:
             conditions.append(func.lower(Hotel.nearby_places).contains(area.lower()))
        # Tương tự, dùng OR logic cho khu vực (Ở khu A hoặc khu B)
        hotels_query = hotels_query.filter(or_(*conditions))

    # Lấy kết quả cuối cùng
    results = hotels_query.limit(50).all()

    # --- 3. TÍNH TOÁN COUNTER (Đếm số lượng cho Sidebar) ---
    # Phần này query riêng để lấy số liệu hiển thị bên cạnh checkbox (ví dụ: Hotel (5))
    
    # Đếm Property Type
    type_counts = db.session.query(
        Hotel.type, func.count(Hotel.id)
    ).group_by(Hotel.type).all()
    # Chuyển về dạng dict cho dễ dùng: {'Hotel': 10, 'Resort': 5}
    type_counts_dict = {t[0]: t[1] for t in type_counts if t[0]}

    return render_template(
        'search/results.html', 
        hotels=results, 
        query=query,
        # Truyền lại các tham số để giữ trạng thái input
        current_min_price=min_price,
        current_max_price=max_price,
        selected_types=selected_types,
        selected_facilities=selected_facilities,
        selected_neighborhoods=selected_neighborhoods,
        # Truyền dữ liệu counter
        type_counts=type_counts_dict
    )