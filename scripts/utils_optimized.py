import pandas as pd
import numpy as np
import re
from unidecode import unidecode
from sklearn.cluster import KMeans
from tqdm import tqdm

# Thử import underthesea để tách từ tiếng Việt (nếu có)
try:
    from underthesea import word_tokenize
    HAS_UNDERTHESEA = True
except ImportError:
    HAS_UNDERTHESEA = False
# ================================
# 1. CLEANING & BASIC PROCESSING
# ================================

# Stopwords cơ bản tiếng Việt (có thể mở rộng sau)
VI_STOPWORDS = {
    "va", "và", "la", "là", "mot", "một", "nhung", "những", "các", "cac",
    "một số", "nhieu", "nhiều", "rất", "rat", "thì", "thi", "là", "la",
    "ở", "o", "trong", "ngoai", "cua", "của", "với", "voi", "được", "duoc",
    "tại", "tai", "nơi", "noi", "khách", "khach", "sạn", "san", "hotel",
    "resort", "homestay", "villa", "can", "phong", "phòng", "room"
}


def _basic_clean(text: str) -> str:
    """
    Chuẩn hóa cơ bản: lowercase, bỏ dấu, bỏ ký tự đặc biệt, gom khoảng trắng.
    (Hàm dùng nội bộ, không remove stopword, không tách từ)
    """
    if pd.isna(text):
        return ""
    text = str(text).lower()
    text = unidecode(text)
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def clean_text(text, remove_stopwords: bool = False, use_tokenize: bool = False) -> str:
    """
    Chuẩn hóa văn bản cho NLP / TF-IDF.

    - lowercase, bỏ dấu, bỏ ký tự đặc biệt
    - tùy chọn: remove stopwords
    - tùy chọn: dùng underthesea để tách từ (nếu có cài)
    """
    if pd.isna(text):
        return ""

    # Chuẩn hóa cơ bản trước
    raw = str(text)
    basic = _basic_clean(raw)

    # Nếu không dùng tách từ hoặc không có underthesea -> dùng basic
    if not use_tokenize or not HAS_UNDERTHESEA:
        tokens = basic.split()
    else:
        # Tách từ dạng có dấu, rồi mới unidecode, rồi clean lại
        tokens = word_tokenize(raw, format="text").lower()
        tokens = unidecode(tokens)
        tokens = re.sub(r"[^a-z0-9\s]", " ", tokens)
        tokens = re.sub(r"\s+", " ", tokens).strip().split()

    if remove_stopwords:
        tokens = [t for t in tokens if t not in VI_STOPWORDS]

    return " ".join(tokens)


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


# ==========================================
# 2. FEATURE ENGINEERING - ROOM & TIME
# ==========================================

ROOM_KEYWORDS = {
    'Suite': ['suite', 'suit'],
    'Villa': ['villa', 'biet thu', 'bietthu'],
    'Bungalow': ['bungalow', 'nha go', 'nhago'],
    'Resort/Cottage': ['resort', 'cottage', 'chalet'],
    'Apartment': ['apartment', 'can ho', 'canho', 'condo', 'studio'],
    'Family': ['family', 'gia dinh', 'giadinh', 'tap the', 'tapt he', 'dorm', 'bunk'],
    'Deluxe': ['deluxe', 'dlx'],
    'Premier/Executive': ['premier', 'executive', 'club', 'signature'],
    'Superior': ['superior', 'sup'],
    'Standard': ['standard', 'std', 'tieu chuan', 'tieuchuan', 'co ban', 'coban'],
    'Classic': ['classic', 'co dien', 'codien']
}

BED_KEYWORDS = {
    'King': ['king'],
    'Queen': ['queen'],
    'Double': ['double', 'dbl', 'doi', '1 giuong doi', '1 giuong', 'giuong lon'],
    'Twin': ['twin', 'twn', 'don', '2 giuong', 'hai giuong'],
    'Single': ['single', 'sgl', '1 giuong don'],
    'Bunk/Dorm': ['bunk', 'giuong tang', 'giuongtang', 'tap the', 'dorm']
}


def extract_room_features(room_name):
    """
    Trích xuất (room_type, bed_type) từ tên phòng (roomName).
    Giữ nguyên signature để notebook đang dùng không bị lỗi.
    """
    if pd.isna(room_name):
        return 'Unknown', 'Unknown'

    text_raw = str(room_name).lower()
    text = _basic_clean(text_raw)

    # Ưu tiên loại phòng
    r_type = 'Other'
    found_room = False
    for key, keywords in ROOM_KEYWORDS.items():
        if any(k in text for k in keywords):
            r_type = key
            found_room = True
            break
    if not found_room and len(text) < 10:
        r_type = 'Standard'

    # Loại giường
    b_type = 'Unknown'
    for key, keywords in BED_KEYWORDS.items():
        if any(k in text for k in keywords):
            b_type = key
            break

    return r_type, b_type


def time_to_minutes(time_str):
    """
    Chuyển 'HH:MM' thành tổng số phút từ 00:00.
    """
    if pd.isna(time_str) or time_str == '':
        return np.nan
    try:
        parts = str(time_str).strip().split(':')
        if len(parts) >= 2:
            return int(parts[0]) * 60 + int(parts[1])
        # Trường hợp chỉ có giờ
        return int(parts[0]) * 60
    except Exception:
        return np.nan


# ==========================================
# 3. FACILITIES
# ==========================================

FACILITY_KEYWORDS = {
    'pool': ['ho boi', 'bebo i', 'be boi', 'pool', 'swimming'],
    'spa': ['spa', 'massage', 'xong hoi', 'xonghoi', 'sauna'],
    'gym': ['gym', 'the duc', 'theduc', 'fitness', 'yoga'],
    'restaurant': ['nha hang', 'nhahang', 'restaurant', 'an uong', 'anuong', 'dining'],
    'parking': ['bai dau xe', 'baidauxe', 'parking', 'do xe', 'doxe'],
    'wifi': ['wifi', 'wi fi', 'wi-fi', 'internet'],
    'ac': ['dieu hoa', 'dieuhoa', 'may lanh', 'maylanh', 'air condition', 'aircon'],
    'shuttle': ['dua don', 'duadon', 'shuttle', 'san bay', 'sanbay', 'airport transfer']
}


def extract_facilities(text):
    """
    Tách chuỗi tiện ích thô thành 1 chuỗi tiện ích sạch, ngăn cách bởi dấu phẩy.
    Dùng cho facility_list_str.
    """
    if pd.isna(text) or not str(text).strip():
        return ""
    items = re.split(r'[;,|/•\.]', str(text))
    clean_items = [i.strip() for i in items if i.strip()]
    return ", ".join(clean_items)


def extract_facility_flags(text):
    """
    Tạo các cột has_pool, has_spa, ... (0/1) từ chuỗi tiện ích.
    """
    flags = {f'has_{k}': 0 for k in FACILITY_KEYWORDS.keys()}
    if pd.isna(text) or not str(text).strip():
        return pd.Series(flags)

    norm = _basic_clean(text)
    for key, words in FACILITY_KEYWORDS.items():
        if any(w in norm for w in words):
            flags[f'has_{key}'] = 1
    return pd.Series(flags)


def compute_facility_score(df: pd.DataFrame,
                           cols=None,
                           score_name: str = "facility_score") -> pd.DataFrame:
    """
    Tính điểm tiện nghi = tổng các cờ has_pool, has_spa, ...
    """
    if cols is None:
        cols = [c for c in df.columns if c.startswith("has_")]
    if not cols:
        df[score_name] = 0
    else:
        df[score_name] = df[cols].sum(axis=1)
    return df


# ==========================================
# 4. OUTLIERS & GEO CLUSTERING
# ==========================================

def remove_outliers_iqr(df: pd.DataFrame, column: str,
                        min_floor: float = 50000):
    """
    Lọc giá trị ngoại lai của 1 cột số bằng IQR.
    Đảm bảo giá không dưới min_floor (vd: 50.000 VNĐ).

    Trả về:
        df_clean, removed_count, (lower, upper)
    """
    series = df[column].dropna()
    Q1 = series.quantile(0.25)
    Q3 = series.quantile(0.75)
    IQR = Q3 - Q1

    lower = Q1 - 1.5 * IQR
    upper = Q3 + 1.5 * IQR

    if lower < min_floor:
        lower = min_floor

    mask = (df[column] >= lower) & (df[column] <= upper)
    df_clean = df[mask].copy()

    removed = len(df) - len(df_clean)
    print(f"IQR Outlier: Đã loại {removed} dòng (cột {column}).")
    return df_clean, removed, (lower, upper)


def cluster_locations(df: pd.DataFrame,
                      n_clusters: int = 20,
                      lat_col: str = "latitude",
                      lon_col: str = "longitude"):
    """
    Phân cụm địa lý bằng KMeans trên (latitude, longitude).
    Giữ nguyên signature (df, n_clusters=20) để không phá notebook.

    Trả về:
        df, kmeans_model
    """
    coords = df[[lat_col, lon_col]].dropna()
    if coords.empty:
        print("Không có dữ liệu tọa độ để clustering.")
        return df, None

    kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
    labels = kmeans.fit_predict(coords)

    df.loc[coords.index, 'geo_cluster'] = labels.astype(float)
    print(f"Geo Clustering: Đã gán {n_clusters} cụm cho {len(coords)} khách sạn.")
    return df, kmeans


# ==========================================
# 5. SENTIMENT (RULE-BASED)
# ==========================================

POSITIVE_KEYWORDS = [
    'tot', 'rattot', 'qua tot', 'tuyet voi', 'tuyetvoi', 'hai long', 'hailong',
    'sach se', 'sachse', 'dep', 'rat dep', 'ratai', 'ngon', 'thich',
    'than thien', 'thanthien', 'ok', 'xuat sac', 'xuatsac',
    'thoai mai', 'thoaima', 'rong', 'thoang', 'tuyet', 'vip', 'yen tinh', 'yentinh'
]

NEGATIVE_KEYWORDS = [
    'te', 'rat te', 'kem', 'kem chat luong', 'ban', 'ban thiu', 'cu',
    'on ao', 'on', 'nho', 'hep', 'mui', 'hoi', 'hoi thoi',
    'khong tot', 'khong sach', 'thai do kem', 'thoi', 'tệ', 'xau',
    'dat', 'qua dat', 'chan', 'gian', 'bad'
]


def analyze_sentiment_keyword(df: pd.DataFrame, text_col: str):
    """
    Phân tích cảm xúc dựa trên từ khóa (rule-based, không dùng Deep Learning).
    Giữ nguyên interface để thay thế cho bản cũ.

    Gán:
        - df['sentiment_score'] ∈ {0.1, 0.5, 0.9}
        - df['sentiment_label'] ∈ {"Positive", "Negative", "Neutral"}
    """
    print("Đang chạy phân tích cảm xúc (Keyword-based, tối ưu)...")

    scores = []
    labels = []

    texts = df[text_col].fillna("").astype(str)

    for text in tqdm(texts, total=len(texts)):
        raw = text.strip()
        if not raw:
            scores.append(0.5)
            labels.append("Neutral")
            continue

        norm = _basic_clean(raw)

        pos_count = sum(1 for w in POSITIVE_KEYWORDS if w in norm)
        neg_count = sum(1 for w in NEGATIVE_KEYWORDS if w in norm)

        if pos_count > neg_count:
            scores.append(0.9)
            labels.append("Positive")
        elif neg_count > pos_count:
            scores.append(0.1)
            labels.append("Negative")
        else:
            scores.append(0.5)
            labels.append("Neutral")

    df['sentiment_score'] = scores
    df['sentiment_label'] = labels
    print("Hoàn tất phân tích cảm xúc (Keyword-based).")
    return df


# ==========================================
# 6. TEXT SUMMARY HELPER
# ==========================================

def build_text_summary(df: pd.DataFrame,
                       cols: list,
                       col_name: str = "text_summary",
                       clean: bool = True) -> pd.DataFrame:
    """
    Gộp nhiều cột text thành 1 cột text_summary, phục vụ Content-based Filtering.
    """
    valid = [c for c in cols if c in df.columns]
    if not valid:
        df[col_name] = ""
        return df

    df[col_name] = df[valid].fillna("").agg(" ".join, axis=1)
    df[col_name] = df[col_name].astype(str)

    if clean:
        df[col_name] = df[col_name].apply(lambda x: re.sub(r"\s+", " ", x).strip())

    return df
