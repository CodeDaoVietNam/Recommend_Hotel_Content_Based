import pandas as pd
import numpy as np
import re
from unidecode import unidecode
from sklearn.cluster import KMeans
from underthesea import word_tokenize
from tqdm import tqdm

#================================
# CLEANING AND BASIC PROCESSING =
#================================

def clean_text(text):
    """
    Chuẩn hóa văn bản : lowercase , bỏ dấu , bỏ ký tự đặc biệt.
    """
    if pd.isna(text): return ""
    text = str(text).lower()
    text =  unidecode(text)
    text = re.sub(r'[^a-z0-9\s]',' ',text)
    return re.sub(r'\s+', ' ', text).strip()

def process_coordinates(df: pd.DataFrame,
                        lat_col: str = "latitude",
                        lon_col: str = "longitude",
                        clip_to_vietnam: bool = True) -> pd.DataFrame:
    """
    Lọc bỏ các dòng có tọa độ (0,0), NaN, và outlier tọa độ.
    Nếu clip_to_vietnam=True -> chỉ giữ tọa độ trong khung Việt Nam (tương đối):
        - latitude: [8, 25]
        - longitude: [102, 110]
    """
    df[lat_col] = pd.to_numeric(df[lat_col], errors='coerce')
    df[lon_col] = pd.to_numeric(df[lon_col], errors='coerce')

    initial = len(df)
    df = df.dropna(subset=[lat_col, lon_col])
    df = df[(df[lat_col] != 0) & (df[lon_col] != 0)]

    if clip_to_vietnam:
        df = df[df[lat_col].between(8, 25)]
        df = df[df[lon_col].between(102, 110)]

    print(f"Geo Cleaning: Đã loại bỏ {initial - len(df)} dòng lỗi/outlier tọa độ.")
    return df


# =================================================
# 2. FEATURE ENGINEERING - ROOM & TIME
# =================================================

ROOM_KEYWORDS = {
    'Suite': ['suite', 'suit'],
    'Villa': ['villa', 'biet thu', 'biệt thự'],
    'Bungalow': ['bungalow', 'nha go'],
    'Resort/Cottage': ['resort', 'cottage', 'chalet'],
    'Apartment': ['apartment', 'can ho', 'condo', 'studio'],
    'Family': ['family', 'gia dinh', 'tap the', 'dorm', 'bunk'],
    'Deluxe': ['deluxe', 'dlx'],
    'Premier/Executive': ['premier', 'executive', 'club', 'signature'],
    'Superior': ['superior', 'sup'],
    'Standard': ['standard', 'std', 'tieu chuan', 'co ban'],
    'Classic': ['classic', 'co dien']
}

BED_KEYWORDS = {
    'King': ['king', 'fuji'],
    'Queen': ['queen'],
    'Double': ['double', 'dbl', 'doi', '1 giuong', 'giuong lon'],
    'Twin': ['twin', 'twn', 'don', '2 giuong'],
    'Single': ['single', 'sgl'],
    'Bunk/Dorm': ['bunk', 'giuong tang', 'tap the', 'dorm']
}


def extract_room_features(room_name):
    """
    Trích xuất loại phòng và loại giường
    """
    if pd.isna(room_name): return 'Unknown', 'Unknown'

    # Chuẩn hóa tên phòng trước khi tìm (quan trọng)
    text = str(room_name).lower()
    text = clean_text(text)

    # 1. Xác định Room Type
    r_type = 'Other'  # Mặc định nếu không tìm thấy (thay vì Unknown)

    # Ưu tiên tìm các loại phòng cao cấp/đặc biệt trước
    # Thứ tự trong dict quan trọng nếu dùng loop, hoặc check cụ thể
    found_room = False
    for key, keywords in ROOM_KEYWORDS.items():
        if any(k in text for k in keywords):
            r_type = key
            found_room = True
            break  # Tìm thấy thì dừng (Ưu tiên từ khóa đầu tiên khớp)

    # Nếu không tìm thấy trong danh sách trên, giữ nguyên 'Other'
    # hoặc 'Standard' nếu tên quá ngắn
    if not found_room and len(text) < 10:
        r_type = 'Standard'

    # 2. Xác định Bed Type
    b_type = 'Unknown'
    for key, keywords in BED_KEYWORDS.items():
        if any(k in text for k in keywords):
            b_type = key
            break

    return r_type, b_type
def time_to_minutes(time_str):
    """
    Chuyển đổi giờ thành phút
    """
    if pd.isna(time_str) or time_str == '': return np.nan
    try:
        parts = str(time_str).split(':')
        if len(parts) >= 2:
            return int(parts[0])*60 + int(parts[1])
        return int(parts[0])*60
    except:
        return np.nan


# =================================================
# 3. FEATURE ENGINEERING - FACILITIES             =
# =================================================
FACILITY_KEYWORDS = {
    'pool': ['ho boi', 'be boi', 'pool', 'swimming'],
    'spa': ['spa', 'massage', 'xong hoi', 'sauna'],
    'gym': ['gym', 'the duc', 'fitness', 'yoga'],
    'restaurant': ['nha hang', 'restaurant', 'an uong', 'dining'],
    'parking': ['bai dau xe', 'parking', 'do xe'],
    'wifi': ['wifi', 'internet'],
    'ac': ['dieu hoa', 'may lanh', 'air condition'],
    'shuttle': ['dua don', 'shuttle', 'san bay']
}

def extract_facilities(text):
    """Tách chuỗi tiện ích thành list ngăn cách bởi dấu phẩy."""
    if not text or pd.isna(text):
        return ""
    # Tách dựa trên các ký tự phân cách thường gặp
    items = re.split(r'[;,|/•\.]', str(text))
    # Làm sạch khoảng trắng thừa
    clean_items = [i.strip() for i in items if i.strip()]
    return ", ".join(clean_items)


def extract_facility_flags(text):
    """Tạo các cờ (0/1) cho từng tiện ích dựa trên từ khóa."""
    flags = {f'has_{k}': 0 for k in FACILITY_KEYWORDS.keys()}
    if pd.isna(text): return pd.Series(flags)

    text = clean_text(str(text))  # Chuẩn hóa trước khi tìm
    for key, words in FACILITY_KEYWORDS.items():
        if any(w in text for w in words):
            flags[f'has_{key}'] = 1
    return pd.Series(flags)

# =================================================
# 4. ADVANCED ALGORITHMS (Clustering & Sentiment)
# =================================================

def remove_outliers_iqr(df, column):
    """
    Lọc giá trị ngoại lai bằng IQR và đảm bảo giá không âm.
    """
    Q1 = df[column].quantile(0.25)
    Q3 = df[column].quantile(0.75)
    IQR = Q3 - Q1

    # Tính cận dưới và cận trên
    lower = Q1 - 1.5 * IQR
    upper = Q3 + 1.5 * IQR

    # Giá tiền không thể âm, nên nếu lower < 0 thì gán bằng 0 (hoặc mức sàn tùy chọn)
    if lower < 10000: lower = 100000

    # Lọc dữ liệu
    df_clean = df[(df[column] >= lower) & (df[column] <= upper)]

    return df_clean, len(df) - len(df_clean), (lower, upper)


def cluster_locations(df, n_clusters=20):
    """Phân cụm địa lý bằng K-Means."""
    coords = df[['latitude', 'longitude']].dropna()
    if coords.empty: return df, None

    kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
    df.loc[coords.index, 'geo_cluster'] = kmeans.fit_predict(coords)
    return df, kmeans



POSITIVE_KEYWORDS = [
    'tot', 'tuyet voi', 'hai long', 'sach se', 'dep', 'ngon', 'thich',
    'than thien', 'ok', 'xuat sac', 'thoai mai', 'rong', 'thoang', 'tuyet', 'vip'
]

NEGATIVE_KEYWORDS = [
    'te', 'kem', 'ban', 'cu', 'on', 'nho', 'hep', 'mui', 'hoi',
    'khong tot', 'khong sach', 'thai do', 'dat', 'chan', 'gian', 'bad'
]


def analyze_sentiment_keyword(df, text_col):
    """
    Phân tích cảm xúc dựa trên từ khóa (Rule-based).
    Nhanh, nhẹ, không cần model AI.
    """
    print("Đang chạy phân tích cảm xúc (Keyword-based)...")

    scores = []
    labels = []

    # Lấy dữ liệu cột text và xử lý
    texts = df[text_col].fillna("").astype(str)

    for text in texts:
        # Nếu không có review, mặc định là trung tính
        if not text.strip():
            scores.append(0.5)
            labels.append("Neutral")
            continue

        # Chuẩn hóa text trước khi so sánh
        text_clean = clean_text(text)

        # Đếm từ khóa tích cực và tiêu cực
        pos_count = sum(1 for w in POSITIVE_KEYWORDS if w in text_clean)
        neg_count = sum(1 for w in NEGATIVE_KEYWORDS if w in text_clean)

        # Logic chấm điểm
        if pos_count > neg_count:
            scores.append(0.9)  # Tượng trưng cho Positive
            labels.append("Positive")
        elif neg_count > pos_count:
            scores.append(0.1)  # Tượng trưng cho Negative
            labels.append("Negative")
        else:
            scores.append(0.5)  # Trung tính hoặc Mixed
            labels.append("Neutral")

    df['sentiment_score'] = scores
    df['sentiment_label'] = labels
    print("Hoàn tất phân tích cảm xúc.")
    return df

