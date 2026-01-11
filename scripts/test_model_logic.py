import sys
import os

# Add project root to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app.utils.ai_engine import HotelRecommender
import pandas as pd

# Initialize
print("Loading AI Engine for Testing...")
recommender = HotelRecommender.get_instance()
df_hotels = recommender.artifacts['df_hotels']

test_queries = [
    "Khách sạn giá rẻ ở Vũng Tàu cho sinh viên",  # Test Price: Low, City: Vũng Tàu
    "Khách sạn gần Hồ Xuân Hương Đà Lạt",         # Test Location: Hồ Xuân Hương
    "Resort có bãi biển riêng và spa tại Phú Quốc", # Test Facilities: Beach/Spa
    "Khách sạn Hà Nội dưới 1 triệu",              # Test Specific Price: < 1m
    "Khách sạn 5 sao Hồ Chí Minh trên 3 triệu"    # Test Specific Price: > 3m
]

print("\n" + "="*50)
print("BAT DAU TEST LOGIC MODEL")
print("="*50)

for query in test_queries:
    print(f"\nQuery: {query}")
    
    # 1. Test Price Detection
    price_info = recommender.classify_price(query)
    print(f"   Price Intent: {price_info['label']} (Target: {price_info['price']})")
    
    # 2. Test City Detection
    city_res = recommender.predict_city(query)
    print(f"   City Detected: {city_res['final_city']}")
    
    # 3. Test Full Prediction (Top 3)
    results_df, _ = recommender.search_hotels_city_tfidf_semantic(query, top_k=3)
    
    if results_df is not None and not results_df.empty:
        print("   Top 3 Ket qua:")
        for i, row in results_df.iterrows():
            print(f"      {i+1}. {row['name_clean']} - {row['price_filled']} VND - Score: {row['final_score']:.4f}")
    else:
        print("   Khong tim thay ket qua.")
    print("-" * 30)
