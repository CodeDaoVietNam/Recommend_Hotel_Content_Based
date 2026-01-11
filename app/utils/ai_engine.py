import os
import pickle
import re
import ast
import numpy as np
import torch
import warnings
from collections import Counter
from sklearn.metrics.pairwise import cosine_similarity
from sentence_transformers import SentenceTransformer, util
from transformers import pipeline

warnings.filterwarnings("ignore")

# ==========================================
# CONSTANTS & CONFIG
# ==========================================
# Price keywords
LOW_PRICE = ["giá rẻ","giá thấp","giá mềm","giá bình dân","giá phải chăng", "tiết kiệm", "dưới", "chưa đến", "<"]
HIGH_PRICE = ["giá cao","giá đắt","sang trọng", "cao cấp", "trên", "hơn", ">"]
APPROX_PRICE = ["khoảng", "tầm", "cỡ", "dao động", "xấp xỉ"]
LOW_THAN_PRICE = ["dưới", "chưa đến", "không quá", "tối đa", "<", "nhà nghỉ", "rẻ"]
HIGH_THAN_PRICE = ["trên", "hơn", "từ", "ít nhất", ">", "sang", "xịn"]

TEMPLATE_GROUPS = {
    "low": LOW_PRICE,
    "high": HIGH_PRICE,
    "medium": APPROX_PRICE,
    "low_than": LOW_THAN_PRICE,
    "high_than": HIGH_THAN_PRICE,
}

class HotelRecommender:
    _instance = None

    @staticmethod
    def get_instance():
        if HotelRecommender._instance is None:
            # Lazy loading singleton
            HotelRecommender._instance = HotelRecommender()
        return HotelRecommender._instance

    def __init__(self):
        print("[AI Engine] Initializing HotelRecommender...")
        self.base_dir = os.path.dirname(os.path.abspath(__file__))
        self.artifacts_path = os.path.join(self.base_dir, '..', '..', 'data', 'models', 'recommendation_artifacts.pkl')
        
        self.artifacts = {}
        self.model_sbert = None
        self.ner = None
        self.template_emb = {}
        self.cache = {} # Simple in-memory cache

        # Load resources
        self.load_resources()

    def load_resources(self):
        # 1. Load Generated Artifacts
        if os.path.exists(self.artifacts_path):
            try:
                print(f"[AI Engine] Loading artifacts from {self.artifacts_path}...")
                with open(self.artifacts_path, 'rb') as f:
                    self.artifacts = pickle.load(f)
                print("[AI Engine] Artifacts loaded.")
            except Exception as e:
                print(f"[AI Engine] Failed to load artifacts: {e}")
        else:
            print(f"[AI Engine] Artifacts file not found. Please run 'generate_artifacts.py' first.")

        # 2. Load Models
        try:
            device = 'cpu' # Use CPU for web server stability
            print("[AI Engine] Loading SBERT (bkai-foundation-models/vietnamese-bi-encoder)...")
            self.model_sbert = SentenceTransformer("bkai-foundation-models/vietnamese-bi-encoder", device=device)
            print("[AI Engine] SBERT loaded.")

            print("[AI Engine] Loading NER (NlpHUST/ner-vietnamese-electra-base)...")
            self.ner = pipeline("ner", model="NlpHUST/ner-vietnamese-electra-base", aggregation_strategy="simple", device=-1)
            print("[AI Engine] NER loaded.")
            
            # Pre-compute price template embeddings
            if self.model_sbert:
                self.template_emb = {
                    k: self.model_sbert.encode(v, convert_to_tensor=True)
                    for k, v in TEMPLATE_GROUPS.items()
                }

        except Exception as e:
            print(f"[AI Engine] Failed to load models: {e}")


    # ==========================================
    # CORE PREDICTION METHODS
    # ==========================================
    
    def predict(self, user_text):
        """
        Main entry point for the App.
        Input: "User prompt string"
        Output: List of Hotel IDs [1, 5, 20]
        """
        if not self.artifacts or not self.model_sbert:
            print("[AI Engine] Engine not ready (missing artifacts or model).")
            return []
            
        # Check Cache
        cache_key = user_text.strip().lower()
        if cache_key in self.cache:
            print(f"[AI Engine] Cache HIT for: '{cache_key}'")
            return self.cache[cache_key]

        try:
            # Run the search logic
            results_df, price_info = self.search_hotels_city_tfidf_semantic(
                user_query=user_text,
                top_k= 200  # Get top 50 matches
            )
            
            final_ids = []
            if results_df is None or results_df.empty:
                print("[AI Engine] Search returned Empty DataFrame.")
                final_ids = []
            
            # Return list of IDs (using the 'db_id' column from the dataframe)
            elif 'db_id' in results_df.columns:
                 final_ids = results_df['db_id'].astype(int).tolist()
            
            # Fallback if db_id missing
            elif 'id' in results_df.columns:
                 print("[AI Engine] 'db_id' column missing, trying 'id'...")
                 final_ids = results_df['id'].astype(int).tolist()
                
            # Last resort: index + 1
            else:
                 print("⚠️ [AI Engine] 'id' column missing, using Index+1...")
                 final_ids = (results_df.index + 1).tolist()
            
            # Save to cache
            self.cache[cache_key] = final_ids
            return final_ids
            
        except Exception as e:
            print(f"[AI Engine] Error during prediction: {e}")
            import traceback
            traceback.print_exc()
            return []

    # ==========================================
    # HELPER 1: PRICE EXTRACTION
    # ==========================================
    def parse_price_value(self, num_str, unit):
        # Handle delimiters: 1.5 -> 1.5; 1,5 -> 1.5
        # But 1.000.000 -> 1000000
        # Simple heuristic: if '.' or ',' appears once and followed by <3 digits, likely a decimal.
        # If multiple '.' or ',' or followed by 3 digits (like 1.000), it's a separator.
        
        # Normalize
        num_str = num_str.replace(',', '.')
        
        if num_str.count('.') > 1:
             # Case 1.000.000 -> 1000000
             num_val = float(num_str.replace('.', ''))
        else:
             # Case 1.5 -> 1.5
             # Case 500 -> 500
             try:
                 num_val = float(num_str)
             except:
                 num_val = 0
                 
        if unit:
            unit = unit.lower().strip()
            
        if unit in ["k", "nghìn", "ngàn"]:
            return int(num_val * 1000)
        if unit in ["củ", "triệu", "tr"]:
            return int(num_val * 1000000)
        if unit in ["đồng", "vnd", "d", "đ"]:
             return int(num_val)
             
        # If no unit, but value is small (< 100), assume millions if user says "dưới 2" -> 2 triệu?
        # Or assume raw value?
        # Usually raw value implies VND if > 1000.
        # For now return raw.
        return int(num_val)

    def extract_price_context(self, text, window=3):
        text_lower = text.lower()
        
        # Regex explanation:
        # (\d+(?:[.,]\d+)?) : Matches numbers like 1, 1.5, 1,5, 1.000.000
        # \s*               : Optional whitespace
        # (k|nghìn|...)     : Unit capture (Optional)
        price_pattern = re.compile(r"(\d+(?:[.,]\d+)*)\s*(k|nghìn|ngàn|củ|tr|triệu|đồng|vnd|đ)?")

        words = text_lower.split()
        
        # We scan the original text instead of split words to handle spaces correctly in regex
        # But to keep 'context', we need indices.
        
        matches = list(price_pattern.finditer(text_lower))
        
        # Filter valid matches (e.g. avoid matching just "1" in "quan 1" as price unless context warrants)
        # Heuristic: if valid unit exists -> Price.
        # If no unit -> Only if number > 1000 or near keywords like "giá", "tầm".
        
        best_price = None
        best_context = text_lower
        
        for m in matches:
            num_str = m.group(1)
            unit = m.group(2)
            
            # Skip if it looks like a year (2024) or phone number
            if not unit and len(num_str) == 4 and num_str.startswith('20'):
                continue
                
            # Skip pure small integers without unit (e.g. "quan 1", "2 nguoi")
            if not unit and float(num_str.replace(',','.').replace('.','')) < 1000:
                # Check if preceded by price keywords
                start, end = m.span()
                pre_text = text_lower[max(0, start-10):start]
                if not any(kw in pre_text for kw in ["giá", "tầm", "khoảng", "dưới", "trên"]):
                    continue

            val = self.parse_price_value(num_str, unit)
            if val > 0:
                best_price = val
                # Context extraction around the match
                # Simple approach: return whole sentence or surrounding chars
                start = max(0, m.start() - 20)
                end = min(len(text_lower), m.end() + 20)
                best_context = text_lower[start:end]
                # We return the first valid price found (simple greedy)
                break
                
        return {"context": best_context, "price": best_price}

    def classify_price(self, text):
        info = self.extract_price_context(text)
        
        # 1. Rule-based override (Stronger than SBERT)
        context_lower = info["context"]
        
        # Keywords usually appearing BEFORE the number: "dưới 1tr", "trên 500k"
        if any(kw in context_lower for kw in ["dưới", "chưa đến", "bi dưới", "thấp hơn", "không quá", "tối đa", "<", "bé hơn"]):
            best_label = "low_than"
        elif any(kw in context_lower for kw in ["trên", "hơn", "cao hơn", "tối thiểu", "ít nhất", ">", "lớn hơn"]):
            best_label = "high_than"
        elif any(kw in context_lower for kw in ["khoảng", "tầm", "cỡ", "quanh"]):
            best_label = "medium"
        else:
            # 2. Fallback to SBERT if ambiguous
            context_emb = self.model_sbert.encode(context_lower, convert_to_tensor=True)
            
            scores = {
                key: util.cos_sim(context_emb, self.template_emb[key]).max().item()
                for key in self.template_emb
            }
            
            # Softmax
            vals = np.array(list(scores.values()))
            exps = np.exp(vals - vals.max())
            probs = dict(zip(scores.keys(), exps / exps.sum()))
            
            best_label = max(probs, key=probs.get)
            
            # If SBERT is confused but price is present, default to 'medium' or 'low'?
            # Usually users mean "around" if they just say numbers.
            # But let's trust the model for now.
            scores_dict = scores
        
        return {
            "price": info["price"],
            "label": best_label,
            # "scores": scores # Optional
        }

    # ==========================================
    # HELPER 2: LOCATION & NER
    # ==========================================
    def rebuild_location_sentence(self, text):
        """
        Uses NER to extract LOCATION entities.
        Returns: (normalized_location_string, list_of_location_dicts)
        """
        if not self.ner:
            return text.lower(), []
        
        try:
            ner_out = self.ner(text)
        except:
            return text.lower(), []

        positions = []
        for item in ner_out:
            if item.get("entity_group") == "LOCATION":
                word = item["word"].strip()
                positions.append({
                    "word": word.lower(),
                    "start": item["start"],
                    "end": item["end"]
                })
        
        if positions:
            location_sentence = " ".join(p["word"] for p in positions)
        else:
            location_sentence = text.lower()
            
        return location_sentence, positions

    # ==========================================
    # HELPER 3: CITY MATCHING (HYBRID)
    # ==========================================
    def match_city_tfidf(self, text):
        location_sentence, positions = self.rebuild_location_sentence(text)
        
        if not positions:
            # Fallback if no specific location found
            return None 

        last_location = positions[-1]["word"]
        
        # Load artifacts
        tfidf_city = self.artifacts['tfidf_city']
        tfidf_matrix = self.artifacts['tfidf_city_matrix']
        cities = list(self.artifacts['CITY_SENTENCES'].keys())
        
        # Transform
        vec_full = tfidf_city.transform([location_sentence])
        vec_last = tfidf_city.transform([last_location])
        
        # Similarity
        sim_full = cosine_similarity(vec_full, tfidf_matrix)[0]
        sim_last = cosine_similarity(vec_last, tfidf_matrix)[0]
        
        # Weighted score (Last location is usually the City/Province)
        final_scores = 0.3 * sim_full + 0.7 * sim_last
        
        # Get best match
        best_idx = final_scores.argmax()
        best_score = final_scores[best_idx]
        best_city = cities[best_idx]
        
        # Threshold check
        if best_score < 0.1: 
            return None
            
        # Get candidates (cities with score close to best)
        candidates = []
        for i, score in enumerate(final_scores):
            if best_score - score <= 0.3 and score > 0.05:
                candidates.append(cities[i])
                
        return {
            "best_city": best_city,
            "candidates": candidates,
            "scores": dict(zip(cities, final_scores))
        }

    def match_city_semantic(self, text, city_candidates=None):
        cities_map = self.artifacts['CITY_SENTENCES']
        if city_candidates:
            target_cities = {c: cities_map[c] for c in city_candidates if c in cities_map}
        else:
            target_cities = cities_map
            
        if not target_cities:
            return None

        # Encode text
        text_vec = self.model_sbert.encode([text], normalize_embeddings=True)
        city_vecs = self.model_sbert.encode(list(target_cities.values()), normalize_embeddings=True)
        
        sims = cosine_similarity(text_vec, city_vecs)[0]
        
        # Zip result
        city_names = list(target_cities.keys())
        scores = dict(zip(city_names, sims))
        
        best_city = max(scores, key=scores.get)
        return {"best_city": best_city, "scores": scores}

    def predict_city(self, text):
        text_lower = text.lower()
        
        # 0. Hard Rule for Districts (Direct Map)
        # Fixes logic: "Hoàn Kiếm" -> Must be "Hà Nội", not "Hồ Chí Minh"
        SUB_LOC_MAPPING = {
            "hoàn kiếm": "Hà Nội",
            "ba đình": "Hà Nội",
            "tây hồ": "Hà Nội",
            "hai bà trưng": "Hà Nội",
            "cầu giấy": "Hà Nội",
            "đống đa": "Hà Nội",
            "thanh xuân": "Hà Nội",
            "hoàng mai": "Hà Nội",
            "long biên": "Hà Nội",
            "nam từ liêm": "Hà Nội",
            "bắc từ liêm": "Hà Nội",
            "hà đông": "Hà Nội",
            "sơn trà": "Đà Nẵng",
            "ngũ hành sơn": "Đà Nẵng",
            "hải châu": "Đà Nẵng",
            "thanh khê": "Đà Nẵng",
            "liên chiểu": "Đà Nẵng",
            "bãi cháy": "Vịnh Hạ Long",
            "hòn gai": "Vịnh Hạ Long",
            "tuần châu": "Vịnh Hạ Long",
            "hạ long": "Vịnh Hạ Long",
            "phú quốc": "Phú Quốc",
            "dương đông": "Phú Quốc",
            "an thới": "Phú Quốc",
            "hàm tiến": "Phan Thiết",
            "mũi né": "Phan Thiết",
            "cẩm lệ": "Đà Nẵng",
            "nha trang": "Nha Trang",
            "vũng tàu": "Vũng Tàu",
            "đà lạt": "Đà Lạt",
            "sapa": "Sa Pa",
            "sa pa": "Sa Pa",
            "hội an": "Hội An",
            "quy nhơn": "Bình Định", # Or Quy Nhơn depending on your DB
            "bình định": "Bình Định",
            "phong nha": "Quảng Bình",
            "quảng bình": "Quảng Bình",
            "huế": "Thừa Thiên Huế",
            # HCM Districts
            "quận 1": "Hồ Chí Minh",
            "quận 3": "Hồ Chí Minh",
            "quận 10": "Hồ Chí Minh",
            "quận 7": "Hồ Chí Minh",
            "bình thạnh": "Hồ Chí Minh",
            "phú nhuận": "Hồ Chí Minh",
            "thảo điền": "Hồ Chí Minh",
            "tân bình": "Hồ Chí Minh",
            "tân phú": "Hồ Chí Minh",
            "gò vấp": "Hồ Chí Minh",
            "thủ đức": "Hồ Chí Minh",
            "bến thành": "Hồ Chí Minh",
        }
        
        # Check explicit sub-locations in text
        for sub, city in SUB_LOC_MAPPING.items():
            if sub in text_lower:
                # Extra check: ensure we don't match substrings incorrectly if needed
                # e.g. "Nam" in "Nam Từ Liêm" is fine.
                print(f"[AI Engine] Direct District Match: '{sub}' -> '{city}'")
                return {"final_city": city}

        # 1. Try TF-IDF
        tfidf_res = self.match_city_tfidf(text)
        
        if tfidf_res and len(tfidf_res.get("candidates", [])) == 1:
             # High confidence
             return {"final_city": tfidf_res["best_city"]}
             
        candidates = tfidf_res["candidates"] if tfidf_res else None
        
        # 2. Semantic Re-ranking
        sem_res = self.match_city_semantic(text, city_candidates=candidates)
        
        if sem_res:
            return {"final_city": sem_res["best_city"]}
            
        return {"final_city": None}

    # ==========================================
    # MAIN SEARCH ALGORITHM
    # ==========================================
    def search_hotels_city_tfidf_semantic(
        self,
        user_query,
        top_k=50,
        w_semantic=0.3,
        w_price=0.5,
        w_score=0.2, # Static score (rating, view)
        price_margin=200000
    ):
        df_hotels = self.artifacts['df_hotels']
        embeddings = self.artifacts['embeddings_bkai']

        # 1. DETECT PRICE
        price_info = self.classify_price(user_query)
        price_target = price_info.get("price")
        
        # 2. DETECT CITY
        city_res = self.predict_city(user_query)
        city_name = city_res["final_city"]
        
        print(f"[AI Search] Query='{user_query}' -> City='{city_name}' | Price='{price_target}'")
        
        if not city_name:
            # If no city found, maybe search all? Or return empty.
            # For this app, let's assume we need a city. Or we can take 'Hồ Chí Minh' request default.
            # Let's try to return empty so FE shows "Please specify city"
            return None, price_info

        # 3. FILTER BY CITY
        df_city = df_hotels[df_hotels["city"] == city_name].copy()
        if df_city.empty:
             return df_city, price_info

        # 4. PRICE FILTER (Hard constraint with margin)
        # If user gave a specific price, filter loosely around it
        if price_target is not None:
            # Logic: If query says "under 500k", price_target=500k, label='low_than'
            # If query says "around 500k", price_target=500k, label='medium'
            
            label = price_info['label']
            print(f"[AI Search] Price Label detected: {label}")
            if label in ['low_than', 'low']:
                # Filter hotels <= price + margin
                df_city = df_city[df_city["price_filled"] <= (price_target + price_margin)]
            elif label in ['high_than', 'high']:
                # Filter hotels >= price - margin
                df_city = df_city[df_city["price_filled"] >= (price_target - price_margin)]
            else:
                 # Around
                 df_city = df_city[
                    (df_city["price_filled"] >= price_target - price_margin) &
                    (df_city["price_filled"] <= price_target + price_margin)
                 ]

        if df_city.empty:
             return df_city, price_info

        # 5. LOCATION & FACILITY KEYWORD MATCHING (BOOSTING)
        # Goal: If user says "Quận Tân Bình", boost hotels having "Tân Bình" in address.
        
        # Get all NER locations again
        _, loc_entities = self.rebuild_location_sentence(user_query)
        
        # Filter out the main city from these entities to find "Districts/Streets"
        sub_location_keywords = []
        if city_name:
            city_lower = city_name.lower().replace("tp", "").strip()
            for entity in loc_entities:
                word = entity['word'].lower()
                # If this word is NOT substantially similar to the city name
                if word not in city_lower and city_lower not in word:
                    # Clean prefixes like "quận", "huyện"
                    clean_word = re.sub(r"^(quận|huyện|thị xã|phường|đường)\s+", "", word).strip()
                    if len(clean_word) > 2: # Ignore short noise
                        sub_location_keywords.append(clean_word)
        
        # Calculate Sub-Location Boost Score
        # 1.0 if address contains the keyword, 0.0 otherwise
        sub_loc_score = np.zeros(len(df_city))
        if sub_location_keywords:
            print(f"[AI Search] Detected Sub-Locations: {sub_location_keywords}")
            # Vectorized check is hard since keywords vary. Use apply.
            # Pre-calc lowercase addresses
            addrs = df_city["address"].fillna("").str.lower().values
            
            for i, addr in enumerate(addrs):
                for kw in sub_location_keywords:
                    if kw in addr:
                        sub_loc_score[i] = 1.0 # Strong boost
                        break
        
        # ==========================================
        # 5b. FACILITY KEYWORD BOOSTING (NEW)
        # ==========================================
        FACILITY_KEYWORDS = {
            "hồ bơi": ["hồ bơi", "bể bơi", "pool", "swimming"],
            "bãi biển": ["bãi biển", "sát biển", "view biển", "beach", "ocean"],
            "bồn tắm": ["bồn tắm", "bể sục", "bathtub"],
            "ban công": ["ban công", "balcony"],
            "ăn sáng": ["ăn sáng", "buffet", "breakfast"],
            "gym": ["gym", "thể hình", "fitness"],
            "spa": ["spa", "massage", "xông hơi"],
            "đưa đón": ["đưa đón", "xe buýt", "shuttle"],
            "wifi": ["wifi", "internet", "mạng"],
        }
        
        detected_facilities = []
        query_lower = user_query.lower()
        for fac_key, synonyms in FACILITY_KEYWORDS.items():
            if any(syn in query_lower for syn in synonyms):
                detected_facilities.append(fac_key)
                
        fac_boost_score = np.zeros(len(df_city))
        if detected_facilities:
            print(f"[AI Search] Detected Facilities: {detected_facilities}")
            # Assuming 'facilities' column exists and is a string or list.
            # Convert to string and lower
            
            # Check if 'facilities' column exists, if not try 'facility'
            fac_col = "facilities" if "facilities" in df_city.columns else "facility"
            
            if fac_col in df_city.columns:
                hotel_facs = df_city[fac_col].fillna("").astype(str).str.lower().values
                for i, h_fac in enumerate(hotel_facs):
                    # Check how many requested facilities are present
                    match_count = 0
                    for req_fac in detected_facilities:
                        # Check against synonyms again for the hotel text
                        syns = FACILITY_KEYWORDS[req_fac]
                        if any(s in h_fac for s in syns):
                            match_count += 1
                    
                    if match_count > 0:
                        # Score = percentage of matched facilities (0.0 to 1.0)
                        fac_boost_score[i] = match_count / len(detected_facilities)

        # 6. RETRIEVE EMBEDDINGS
        idx = df_city.index.tolist()
        # Note: 'embeddings_bkai' is a dict of large arrays. We need to slice them.
        # However, slicing requires corresponding indices. 
        # The 'artifacts["df_hotels"]' should be 1-to-1 with embeddings.
        
        # Ensure indices match the original DF
        emb_fac  = embeddings["facility"][idx]
        emb_near = embeddings["nearby"][idx]
        emb_sum  = embeddings["summary"][idx]
        emb_addr = embeddings["address"][idx]

        # 7. ENCODE USER QUERY
        q_vec = self.model_sbert.encode([user_query], normalize_embeddings=True)

        # 8. COSINE SIMILARITY
        fac_sim  = cosine_similarity(q_vec, emb_fac).flatten()
        near_sim = cosine_similarity(q_vec, emb_near).flatten()
        sum_sim  = cosine_similarity(q_vec, emb_sum).flatten()
        addr_sim = cosine_similarity(q_vec, emb_addr).flatten()

        # Min-Max Scale
        def minmax_scale(x):
            if x.max() == x.min(): return np.zeros_like(x)
            return (x - x.min()) / (x.max() - x.min())

        fac_sim = minmax_scale(fac_sim)
        near_sim = minmax_scale(near_sim)
        sum_sim = minmax_scale(sum_sim)
        addr_sim = minmax_scale(addr_sim)

        # 9. PRICE SCORE (0-1)
        prices = df_city["price_filled"].values.astype(float)
        if price_target:
            price_diff = np.abs(prices - price_target)
            price_score = np.exp(-price_diff / 500000)
        else:
            price_score = np.ones(len(df_city))

        # 10. STATIC SCORES
        rating_score = df_city["overall_rating"].fillna(0).values / 5.0
        fac_score_scaled = df_city["facility_score_scaled"].values if "facility_score_scaled" in df_city else np.zeros(len(df_city))
        loc_score_scaled = df_city["location_rating_scaled"].values if "location_rating_scaled" in df_city else np.zeros(len(df_city))

        # 11. FINAL WEIGHTED SCORE
        # Aggregation of semantic vectors
        semantic_agg = (0.25 * fac_sim + 0.2 * near_sim + 0.25 * sum_sim + 0.3 * addr_sim)
        
        # New Scoring Formula with Sub-Location Boost
        # We give sub_loc_score a very high weight (e.g. 0.5) effectively pushing them to top
        w_sub_loc = 0.6
        w_fac_boost = 0.5 # New Boost weight for facilities
        
        final_score = (
            w_semantic * semantic_agg +
            w_price * price_score +
            w_score * (0.4 * rating_score + 0.3 * fac_score_scaled + 0.3 * loc_score_scaled) +
            w_sub_loc * sub_loc_score + 
            w_fac_boost * fac_boost_score
        )

        df_city["final_score"] = final_score
        
        # Sort
        df_result = df_city.sort_values("final_score", ascending=False).head(top_k)
        
        return df_result, price_info

 
