from flask import Blueprint, render_template, request
from flask_login import login_required
from sqlalchemy import func, or_
from app.models.hotel import Hotel
from app import db 
from collections import Counter

search_bp = Blueprint('search', __name__)

@search_bp.route('/')
# @login_required
def results():
    # --- 1. LẤY THAM SỐ TỪ URL ---
    query = request.args.get('q', '').strip()
    sort_option = request.args.get('sort', 'best_match')
    
    # Giá
    min_price = request.args.get('min_price', type=int, default=0)
    max_price = request.args.get('max_price', type=int, default=5000000)
    
    # Các bộ lọc danh sách
    selected_types = request.args.getlist('type') 
    selected_facilities = request.args.getlist('facilities')
    selected_neighborhoods = request.args.getlist('neighborhood')
    recommend_ids_str = request.args.get('recommend_ids', '')

    # --- 2. XÂY DỰNG QUERY ---
    # --- 2. XÂY DỰNG BASE QUERY (AI / ID / SQL) ---
    hotels_query = Hotel.query
    
    # Biến để lưu thứ tự ưu tiên từ ID (nếu có)
    # List tuple: [(ID, index), ...]
    id_ordering = []

    # CASE A: Tìm theo ID cụ thể (thường do Prompt gợi ý)
    if recommend_ids_str:
        try:
            target_ids = [int(x) for x in recommend_ids_str.split(',') if x.strip()]
            if target_ids:
                hotels_query = hotels_query.filter(Hotel.id.in_(target_ids))
                id_ordering = target_ids
        except:
            pass

    # CASE B: Tìm theo Query text -> Dùng AI
    # CASE B: Tìm theo Query text -> Dùng AI
    elif query:
        from app.utils.ai_engine import HotelRecommender
        print(f"[Search Route] Calling AI for query: {query}")
        
        # Gọi AI dự đoán
        ai_ids = HotelRecommender.get_instance().predict(query)
        
        if ai_ids:
            print(f"[Search Route] AI found {len(ai_ids)} hotels.")
            hotels_query = hotels_query.filter(Hotel.id.in_(ai_ids))
            id_ordering = ai_ids
        else:
            print("[Search Route] AI found no results. Fallback to SQL LIKE.")
            search_term = query.lower()
            hotels_query = hotels_query.filter(
                func.lower(Hotel.name).contains(search_term) | 
                func.lower(Hotel.city).contains(search_term)
            )

    # CASE C: Không làm gì specialized, chỉ hiện tất cả (để lọc sau)
    else:
        pass

    # --- 3. ÁP DỤNG BỘ LỌC SIDEBAR (CHẠY CHO MỌI TRƯỜNG HỢP) ---
    
    # 3.1. Lọc Giá
    hotels_query = hotels_query.filter(Hotel.price >= min_price)
    hotels_query = hotels_query.filter(Hotel.price <= max_price)

    # 3.2. Lọc Loại hình (Checkboxes - OR logic)
    if selected_types:
        hotels_query = hotels_query.filter(Hotel.type.in_(selected_types))

    # 3.3. Lọc Tiện ích (Checkboxes - AND logic)
    # Khách phải có ĐỦ các tiện ích đã chọn
    if selected_facilities:
        conditions = []
        for facility in selected_facilities:
            conditions.append(func.lower(Hotel.facilities).contains(facility.lower()))
        for condition in conditions:
            hotels_query = hotels_query.filter(condition)

    # 3.4. Lọc Khu vực (Checkboxes - OR logic)
    # Chỉ cần nằm gần 1 trong các khu vực đã chọn
    if selected_neighborhoods:
        conditions = []
        for area in selected_neighborhoods:
            conditions.append(func.lower(Hotel.nearby_places).contains(area.lower()))
        hotels_query = hotels_query.filter(or_(*conditions))


    # --- 4. XỬ LÝ SẮP XẾP (SORTING) ---
    
    if sort_option == 'price_desc':
        hotels_query = hotels_query.order_by(Hotel.price.desc())
    elif sort_option == 'price_asc':
        hotels_query = hotels_query.order_by(Hotel.price.asc())
    elif sort_option == 'rating_desc':
        hotels_query = hotels_query.order_by(Hotel.rating.desc())
    elif sort_option == 'rating_asc':
        hotels_query = hotels_query.order_by(Hotel.rating.asc())
    elif sort_option == 'top_reviewed':
        hotels_query = hotels_query.order_by(Hotel.reviews_count.desc())
    else:
        # Default: 'best_match'
        # Nếu có list ID từ AI, sắp xếp theo thứ tự đó
        if id_ordering:
            from sqlalchemy import case
            # Tạo mệnh đề CASE: WHEN id=id1 THEN 1, WHEN id=id2 THEN 2...
            order_clauses = [(Hotel.id == b_id, i) for i, b_id in enumerate(id_ordering)]
            hotels_query = hotels_query.order_by(case(*order_clauses, else_=len(id_ordering)))
        else:
            # Nếu không có AI, random hoặc sort theo rating nhẹ
            hotels_query = hotels_query.order_by(Hotel.rating.desc())

    # --- 5. LẤY KẾT QUẢ & PHÂN TRANG ---
    page = request.args.get('page', 1, type=int)
    per_page = 27 
    
    pagination = hotels_query.paginate(page=page, per_page=per_page, error_out=False)
    results = pagination.items

    # --- 6. TÍNH TOÁN COUNTERS (CHO SIDEBAR) ---
    # Lưu ý: Thông thường counters nên đếm trên tập "chưa lọc" hoặc "lọc một phần"
    # Nhưng để đơn giản, ta đếm trên tập results của trang hiện tại hoặc query gốc.
    # Để chính xác nhất (như Tiki/Shopee), ta cần query riêng group_by không có filter đó.
    # Ở mức độ MVP này, ta đếm trên tập kết quả trả về của trang này để hiển thị nhanh.
    
    all_facilities = []
    all_neighborhoods = []
    for h in results:
        all_facilities.extend(h.get_facilities_list())
        all_neighborhoods.extend(h.get_nearby_list())
        
    facility_counts = Counter(all_facilities).most_common()
    neighborhood_counts = Counter(all_neighborhoods).most_common()

    type_counts = db.session.query(
        Hotel.type, func.count(Hotel.id)
    ).group_by(Hotel.type).all()
    type_counts_dict = {t[0]: t[1] for t in type_counts if t[0]}

    # --- 7. URL ARGUMENTS ---
    current_args = request.args.to_dict(flat=False)
    if 'page' in current_args:
        del current_args['page']
    
    return render_template(
        'search/results.html', 
        hotels=results, 
        pagination=pagination,
        query=query,
        current_sort=sort_option, 
        current_min_price=min_price,
        current_max_price=max_price,
        selected_types=selected_types,
        selected_facilities=selected_facilities,
        selected_neighborhoods=selected_neighborhoods,
        type_counts=type_counts_dict,
        facility_counts=facility_counts,
        neighborhood_counts=neighborhood_counts,
        current_args=current_args
    )