import os
import pandas as pd
import numpy as np
import pickle
import ast
from collections import defaultdict
from sklearn.feature_extraction.text import TfidfVectorizer
from sentence_transformers import SentenceTransformer
import warnings
from tqdm import tqdm

# Suppress harmless warnings
warnings.filterwarnings("ignore")

# ==========================================
# 1. CONFIGURATION
# ==========================================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(BASE_DIR, '..'))
DATA_DIR = os.path.join(PROJECT_ROOT, 'data')
PROCESSED_DATA_PATH = os.path.join(DATA_DIR, 'processed_data', 'HOTEL_PREPROCESSED_FULL.csv')
MODELS_DIR = os.path.join(DATA_DIR, 'models')

# Ensure models directory exists
os.makedirs(MODELS_DIR, exist_ok=True)

print(f"Starting artifact generation...")
print(f"Data path: {PROCESSED_DATA_PATH}")
print(f"Models output dir: {MODELS_DIR}")

# ==========================================
# 2. LOAD DATA
# ==========================================
if not os.path.exists(PROCESSED_DATA_PATH):
    raise FileNotFoundError(f"Cannot find data file at {PROCESSED_DATA_PATH}")

df = pd.read_csv(PROCESSED_DATA_PATH)
df = df.replace({np.nan: None})
print(f"Loaded {len(df)} hotels.")

# Create DB_ID to map to Database (Assuming 1-based index)
# IMPORTANT: This must match how run.py imports data (simulated 1-based auto-increment)
df['db_id'] = range(1, len(df) + 1)

# ==========================================
# 3. CITY MAPPING & TF-IDF
# ==========================================
CITY_MAP = {
    # ===== Hồ Chí Minh =====
    "Hồ Chí Minh": "Hồ Chí Minh", "hồ chí minh": "Hồ Chí Minh", "tp hồ chí minh": "Hồ Chí Minh",
    "sài gòn": "Hồ Chí Minh", "sg": "Hồ Chí Minh", "hcm": "Hồ Chí Minh", "tp hcm": "Hồ Chí Minh",
    "tphcm": "Hồ Chí Minh",    "tân sơn nhất": "Hồ Chí Minh", "bến thành": "Hồ Chí Minh",
    "quận 1": "Hồ Chí Minh", "q1": "Hồ Chí Minh", "quận 3": "Hồ Chí Minh", "q3": "Hồ Chí Minh",
    "quận 7": "Hồ Chí Minh", "q7": "Hồ Chí Minh", "phú mỹ hưng": "Hồ Chí Minh",
    "tân bình": "Hồ Chí Minh", "quận tân bình": "Hồ Chí Minh", "bình thạnh": "Hồ Chí Minh",
    "phú nhuận": "Hồ Chí Minh", "gò vấp": "Hồ Chí Minh", "thảo điền": "Hồ Chí Minh",
    "bùi viện": "Hồ Chí Minh", "phạm ngũ lão": "Hồ Chí Minh",

    # ===== Hà Nội =====
    "Hà Nội": "Hà Nội", "hà nội": "Hà Nội", "hn": "Hà Nội", "thủ đô": "Hà Nội",
    "nội bài": "Hà Nội", "hồ hoàn kiếm": "Hà Nội", "phố cổ": "Hà Nội", "lăng bác": "Hà Nội", "ba đình": "Hà Nội",
    "hoàn kiếm": "Hà Nội", "tây hồ": "Hà Nội", "cầu giấy": "Hà Nội", "đống đa": "Hà Nội",
    "hai bà trưng": "Hà Nội", "thanh xuân": "Hà Nội", "mỹ đình": "Hà Nội",

    # ===== Đà Nẵng =====
    "Đà Nẵng": "Đà Nẵng", "đà nẵng": "Đà Nẵng", "danang": "Đà Nẵng", "dn": "Đà Nẵng",
    "bà nà": "Đà Nẵng", "bà nà hills": "Đà Nẵng", "cầu rồng": "Đà Nẵng", "mỹ khê": "Đà Nẵng", "sân bay đà nẵng": "Đà Nẵng",
    "hải châu": "Đà Nẵng", "sơn trà": "Đà Nẵng", "ngũ hành sơn": "Đà Nẵng", "sông hàn": "Đà Nẵng",

    # ===== Vịnh Hạ Long (Quảng Ninh) =====
    "Vịnh Hạ Long": "Vịnh Hạ Long", "Quảng Ninh": "Vịnh Hạ Long", "hạ long": "Vịnh Hạ Long",
    "vịnh hạ long": "Vịnh Hạ Long", "quảng ninh": "Vịnh Hạ Long", "bãi cháy": "Vịnh Hạ Long", "tuần châu": "Vịnh Hạ Long",

    # ===== Hải Phòng =====
    "Hải Phòng": "Hải Phòng", "hải phòng": "Hải Phòng", "hp": "Hải Phòng",
    "đồ sơn": "Hải Phòng", "cát bà": "Hải Phòng", "sân bay cát bi": "Hải Phòng",

    # ===== Đà Lạt =====
    "Đà Lạt": "Đà Lạt", "đà lạt": "Đà Lạt", "dalat": "Đà Lạt", "lâm đồng": "Đà Lạt",
    "hồ xuân hương": "Đà Lạt", "thung lũng tình yêu": "Đà Lạt", "langbiang": "Đà Lạt", "chợ đà lạt": "Đà Lạt",

    # ===== Bình Định (Quy Nhơn) =====
    "Bình Định": "Bình Định", "bình định": "Bình Định", "quy nhơn": "Bình Định",
    "ghềnh ráng": "Bình Định", "kỳ co": "Bình Định", "eo gió": "Bình Định", "phù cát": "Bình Định",

    # ===== Phú Quốc =====
    "Phú Quốc": "Phú Quốc", "phú quốc": "Phú Quốc", "pq": "Phú Quốc", "kiên giang": "Phú Quốc",
    "dương đông": "Phú Quốc", "bãi sao": "Phú Quốc", "bãi dài": "Phú Quốc", "bãi trường": "Phú Quốc",
    "gành dầu": "Phú Quốc", "an thới": "Phú Quốc",

    # ===== Cà Mau =====
    "Cà Mau": "Cà Mau", "cà mau": "Cà Mau", "mũi cà mau": "Cà Mau", "đất mũi": "Cà Mau",

    # ===== Sa Pa =====
    "Sa Pa": "Sa Pa", "sa pa": "Sa Pa", "sapa": "Sa Pa", "lào cai": "Sa Pa",
    "fansipan": "Sa Pa", "núi fansipan": "Sa Pa", "cát cát": "Sa Pa",

    # ===== Nha Trang =====
    "Nha Trang": "Nha Trang", "nha trang": "Nha Trang", "khánh hòa": "Nha Trang",
    "vinpearl": "Nha Trang", "bãi biển nha trang": "Nha Trang", "cam ranh": "Nha Trang",
    "hòn tre": "Nha Trang", "tháp bà": "Nha Trang", "ponagar": "Nha Trang",

    # ===== Huế =====
    "Huế": "Huế", "huế": "Huế", "thừa thiên huế": "Huế", "cố đô": "Huế",
    "đại nội": "Huế", "chùa thiên mụ": "Huế", "sông hương": "Huế",

    # ===== Vũng Tàu =====
    "Vũng Tàu": "Vũng Tàu", "vũng tàu": "Vũng Tàu", "brvt": "Vũng Tàu", "bà rịa": "Vũng Tàu",
    "bãi sau": "Vũng Tàu", "bãi trước": "Vũng Tàu", "tượng chúa kitô": "Vũng Tàu", "hồ tràm": "Vũng Tàu"
}

list_location = list(set(CITY_MAP.values()))

def build_city_sentences(city_map, city_list=None):
    city_sentences = defaultdict(list)
    for phrase, city in city_map.items():
        if city_list is None or city in city_list:
            city_sentences[city].append(phrase)
    return {city: " ".join(sorted(set(phrases))) for city, phrases in city_sentences.items()}

CITY_SENTENCES = build_city_sentences(CITY_MAP, city_list=list_location)
print("Built City Sentences.")

# Train TF-IDF for Cities
print("Training TF-IDF for cities...")
tfidf_city = TfidfVectorizer(ngram_range=(1,2))
tfidf_city_matrix = tfidf_city.fit_transform(CITY_SENTENCES.values())
print("TF-IDF Trained.")

# ==========================================
# 4. GENERATE EMBEDDINGS (SBERT)
# ==========================================
MODEL_NAME = "bkai-foundation-models/vietnamese-bi-encoder"
print(f"Loading SBERT model: {MODEL_NAME} ...")
model_sbert = SentenceTransformer(MODEL_NAME)
print("Model loaded.")

# Prepare data for encoding
# Helper to handle None/NaN safely
def safe_str(val):
    return str(val) if val is not None else ""

# Address fallback logic
address_for_encoding = [
    safe_str(row.get("address", "")).strip() or safe_str(row.get("city", ""))
    for _, row in df.iterrows()
]

print("Generating embeddings (this may take a few minutes)...")
embeddings_bkai = {
    "facility": model_sbert.encode(
        [safe_str(x) for x in df["facility_clean"].tolist()],
        normalize_embeddings=True,
        show_progress_bar=True,
        batch_size=64
    ),
    "nearby": model_sbert.encode(
        [safe_str(x) for x in df["nearby_clean"].tolist()],
        normalize_embeddings=True,
        show_progress_bar=True,
        batch_size=64
    ),
    "summary": model_sbert.encode(
        [safe_str(x) for x in df["text_summary_limited"].tolist()],
        normalize_embeddings=True,
        show_progress_bar=True,
        batch_size=64
    ),
    "address": model_sbert.encode(
        address_for_encoding,
        normalize_embeddings=True,
        show_progress_bar=True,
        batch_size=64
    ),
}
print("Embeddings generated.")

# ==========================================
# 5. SAVE ARTIFACTS
# ==========================================
artifacts = {
    "CITY_MAP": CITY_MAP,
    "CITY_SENTENCES": CITY_SENTENCES,
    "list_location": list_location,
    "tfidf_city": tfidf_city,
    "tfidf_city_matrix": tfidf_city_matrix,
    "embeddings_bkai": embeddings_bkai,
    "df_hotels": df # Save the DataFrame too for quick lookup
}

output_path = os.path.join(MODELS_DIR, "recommendation_artifacts.pkl")
print(f"Saving artifacts to {output_path}...")
with open(output_path, "wb") as f:
    pickle.dump(artifacts, f)

print("ALL DONE! Models are ready.")
