import pickle
import os
import numpy as np

class HotelRecommender:
    _instance = None
    _model = None

    @staticmethod
    def get_instance():
        if HotelRecommender._instance is None:
            HotelRecommender._instance = HotelRecommender()
        return HotelRecommender._instance

    def __init__(self):
        # Đường dẫn tới file model .pkl
        # Giả sử bạn để file model tên là 'model.pkl' trong thư mục 'app/data/'
        base_path = os.path.dirname(os.path.abspath(__file__))
        model_path = os.path.join(base_path, '..', 'data', 'model.pkl')
        
        try:
            if os.path.exists(model_path):
                with open(model_path, 'rb') as f:
                    self._model = pickle.load(f)
                print(f"✅ Đã load Model thành công từ: {model_path}")
            else:
                print(f"⚠️ Không tìm thấy file model tại: {model_path}")
        except Exception as e:
            print(f"❌ Lỗi khi load model: {e}")

    def predict(self, user_prompt):
        """
        Input: Prompt tiếng Việt (có dấu hoặc không dấu)
        Output: List các Hotel ID (Ví dụ: [10, 5, 32])
        """
        if not self._model:
            return []

        try:
            # --- KHU VỰC XỬ LÝ DỮ LIỆU ĐẦU VÀO ---
            # Tùy vào lúc train model bạn dùng gì (TF-IDF, Vectorizer...) 
            # thì phải gọi lại ở đây để biến đổi text thành vector.
            # Ví dụ giả định model của bạn nhận text trực tiếp và trả về ID:
            
            # predicted_ids = self._model.predict([user_prompt])[0]
            
            # [GIẢ LẬP ĐỂ TEST] Vì tôi chưa có file pkl của bạn, 
            # tôi sẽ giả lập nó trả về vài ID ngẫu nhiên hoặc logic đơn giản.
            # Khi chạy thật, bạn uncomment dòng self._model.predict ở trên.
            
            # --- START CODE GIẢ LẬP (Xóa khi có model thật) ---
            # Ví dụ: Luôn trả về khách sạn ID 1, 2, 3 để test
            return [1, 2, 3, 4, 5] 
            # --- END CODE GIẢ LẬP ---

            # return list(predicted_ids)
        except Exception as e:
            print(f"Lỗi khi dự đoán: {e}")
            return []