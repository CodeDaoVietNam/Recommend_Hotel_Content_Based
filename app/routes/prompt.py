from flask import Blueprint, request, jsonify
from app.utils.ai_engine import HotelRecommender

prompt_bp = Blueprint('prompt', __name__)

@prompt_bp.route('/process', methods=['POST'])
def process_prompt():
    try:
        data = request.get_json()
        user_text = data.get('prompt', '').strip()

        if not user_text:
            return jsonify({'success': False, 'message': 'Prompt trống'})

        # 1. Gọi AI để lấy danh sách ID
        recommender = HotelRecommender.get_instance()
        suggested_ids = recommender.predict(user_text)

        if not suggested_ids:
            return jsonify({'success': False, 'message': 'Không tìm thấy khách sạn phù hợp'})

        # 2. Chuyển list ID thành chuỗi để gửi xuống client
        # Ví dụ: [1, 5, 10] -> "1,5,10"
        ids_str = ",".join(map(str, suggested_ids))

        # 3. Trả về format mà assistant.js mong đợi
        # assistant.js sẽ tự tạo URL: /search?recommend_ids=1,5,10
        return jsonify({
            'success': True,
            'interpreted_filters': {
                'recommend_ids': ids_str  # Đây là tham số mới ta sẽ dùng
            }
        })

    except Exception as e:
        print(f"Lỗi API Prompt: {e}")
        return jsonify({'success': False, 'message': 'Lỗi server'})