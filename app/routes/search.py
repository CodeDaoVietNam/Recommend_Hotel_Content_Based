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
    hotels_query = Hotel.query

    if recommend_ids_str:
        try:
            # Chuyển chuỗi "1,5,10" thành list [1, 5, 10]
            target_ids = [int(x) for x in recommend_ids_str.split(',') if x.strip()]
            
            if target_ids:
                # Lọc: Chỉ lấy những khách sạn có ID nằm trong danh sách này
                hotels_query = hotels_query.filter(Hotel.id.in_(target_ids))
                
                # (Tùy chọn) Sắp xếp theo thứ tự ID AI đưa ra (nếu cần thiết phức tạp hơn)
                # Nhưng tạm thời để mặc định
        except:
            pass # Nếu lỗi parse ID thì bỏ qua, tìm kiếm bình thường
    else:
        # --- LOGIC CŨ (Chỉ chạy khi KHÔNG CÓ recommend_ids) ---
        # (Bạn bọc toàn bộ logic lọc theo tên, giá, tiện ích cũ vào trong khối else này)
        # Hoặc bạn để nó chạy song song (vừa lọc ID vừa lọc giá) tùy nhu cầu.
        # Ở đây tôi đề xuất: Nếu AI gợi ý, ta hiển thị đúng gợi ý đó, bỏ qua bộ lọc tên/giá.

        # Lọc từ khóa
        if query:
            search_term = query.lower()
            hotels_query = hotels_query.filter(
                func.lower(Hotel.name).contains(search_term) | 
                func.lower(Hotel.city).contains(search_term)
            )

        # Lọc giá
        hotels_query = hotels_query.filter(Hotel.price >= min_price)
        hotels_query = hotels_query.filter(Hotel.price <= max_price)

        # Lọc loại hình
        if selected_types:
            hotels_query = hotels_query.filter(Hotel.type.in_(selected_types))

        # Lọc tiện ích
        if selected_facilities:
            conditions = []
            for facility in selected_facilities:
                conditions.append(func.lower(Hotel.facilities).contains(facility.lower()))
            for condition in conditions:
                hotels_query = hotels_query.filter(condition)

        # Lọc khu vực
        if selected_neighborhoods:
            conditions = []
            for area in selected_neighborhoods:
                conditions.append(func.lower(Hotel.nearby_places).contains(area.lower()))
            hotels_query = hotels_query.filter(or_(*conditions))

        # --- 3. XỬ LÝ SẮP XẾP ---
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
            hotels_query = hotels_query.order_by(func.random()) 

    # --- 4. LẤY KẾT QUẢ & PHÂN TRANG (PAGINATION) --- [QUAN TRỌNG]
    page = request.args.get('page', 1, type=int)
    per_page = 27 # Hiển thị 50 khách sạn mỗi trang
    
    # Tạo đối tượng phân trang
    pagination = hotels_query.paginate(page=page, per_page=per_page, error_out=False)
    results = pagination.items # Chỉ lấy list khách sạn của trang hiện tại

    # --- 5. TÍNH TOÁN CÁC BỘ ĐẾM (DYNAMIC COUNTERS) ---
    
    # Đếm Tiện ích
    all_facilities = []
    for h in results:
        all_facilities.extend(h.get_facilities_list())
    facility_counts = Counter(all_facilities).most_common()

    # Đếm Khu vực
    all_neighborhoods = []
    for h in results:
        all_neighborhoods.extend(h.get_nearby_list())
    neighborhood_counts = Counter(all_neighborhoods).most_common()

    # Đếm Loại hình (Sidebar)
    type_counts = db.session.query(
        Hotel.type, func.count(Hotel.id)
    ).group_by(Hotel.type).all()
    type_counts_dict = {t[0]: t[1] for t in type_counts if t[0]}

    # --- 6. XỬ LÝ THAM SỐ URL ĐỂ PHÂN TRANG KHÔNG BỊ LỖI ---
    # Lấy tất cả tham số hiện tại dưới dạng Dict (bao gồm cả các list như facilities)
    # flat=False giúp giữ nguyên danh sách (ví dụ: facilities=['Wifi', 'Pool'])
    current_args = request.args.to_dict(flat=False)
    
    # Xóa tham số 'page' cũ đi (nếu có) để tránh bị trùng lặp khi tạo link mới
    if 'page' in current_args:
        del current_args['page']
    
    # --- 6. TRẢ VỀ HTML ---
    return render_template(
        'search/results.html', 
        hotels=results, 
        pagination=pagination, # <--- [QUAN TRỌNG] Phải có biến này thì HTML mới chạy được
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