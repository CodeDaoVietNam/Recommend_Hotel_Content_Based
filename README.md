# HotelFinder

> **Smart Hotel Recommendation System tailored for Vietnamese Travelers.**  
> Powered by Hybrid AI (Semantic Search + NER) and Modern Web Technologies.

![License](https://img.shields.io/badge/license-MIT-blue.svg)
![Python](https://img.shields.io/badge/python-3.8%2B-blue)
![Flask](https://img.shields.io/badge/framework-Flask-green)
![SBERT](https://img.shields.io/badge/AI-SBERT-orange)

---

## 📖 Introduction

**HotelFinder** is an advanced travel booking platform designed to simplify the hotel search experience. Unlike traditional booking sites that rely heavily on rigid filters, HotelFinder understands **natural language**.

Whether you type *"Resort Phú Quốc có hồ bơi riêng"* or *"Khách sạn Hà Nội dưới 1 triệu cho sinh viên"*, our AI engine analyzes your intent—extracting location, price constraints, and amenities—to deliver the most relevant results instantly.

## 📸 Screenshots

<p align="center">
  <img src="docs/images/demo_home.png" alt="Home Page" width="45%">
  &nbsp; &nbsp;
  <img src="docs/images/demo_search.png" alt="Search Results" width="45%">
</p>
<p align="center">
  <i>Giao diện chính và kết quả tìm kiếm thông minh</i>
</p>


## Key Features

-   **Natural Language Search**: Type as if you are asking a friend. The system understands Vietnamese context, synonyms, and intent.
-   **Smart Location Detection**: Automatically identifies cities, districts, and famous landmarks using NER (Named Entity Recognition).
-   **Intelligent Price Parsing**: Recognizes price ranges (e.g., "dưới 500k", "khoảng 2 triệu", "sang trọng") and filters accordingly.
-   **Hybrid Ranking Engine**: Combines **TF-IDF** (keyword matching) and **SBERT** (semantic similarity) for high-precision recommendations.
-   **Modern Dashboard**: A clean, responsive UI built with Bootstrap 5, featuring dynamic animations and real-time interaction.
-   **High Performance**: Caching mechanisms and optimized artifact loading ensure sub-second response times.

## Tech Stack

-   **Backend**: Flask (Python), SQLAlchemy, SQLite
-   **Frontend**: Bootstrap 5, Jinja2, Vanilla JS, CSS3
-   **AI Core**: 
    -   `sentence-transformers` (SBERT) for Semantic Embedding
    -   `transformers` (HuggingFace) for NER
    -   `scikit-learn` for TF-IDF & Cosine Similarity
    -   `pandas` & `numpy` for Data Processing
-   **Tools**: Git, Conda, Mermaid.js

## Overall Architecture

The system follows a modular Monolithic architecture, separating the generic Web Server from the specialized AI Engine.

```mermaid
graph TD
    User[User] -->|HTTP Request| Web[Flask Web Server]
    
    subgraph "Application Core"
        Web -->|Query| Controller[Search Controller]
        Controller -->|Get Recommendations| AI[AI Engine]
        Controller -->|Get Details| DB[(SQLite Database)]
    end
    
    subgraph "AI Logic"
        AI -->|Encode| SBERT[SBERT Model]
        AI -->|Extract| NER[NER Model]
        AI -->|Rank| Hybrid[Hybrid Ranker]
        Hybrid -.->|Load| Artifacts[Pre-computed Artifacts]
    end

    Artifacts -->|Read| Data[Processed Data]
```

## Dataset

The system uses a curated dataset of over **10,000+** hotels across Vietnam.
-   **Features**: Hotel Name, Address, Facilities, Price, Rating, Text Description.
-   **Preprocessing**: Data is cleaned, vectorized, and stored in `data/processed_data/` for high-speed access.

## Installation

Follow these steps to set up the project locally.

### Prerequisites

-   **Python 3.10+**
-   **Anaconda** or **Miniconda** (Recommended)
-   **Git**

### Step-by-Step Setup

1.  **Clone the repository**
    ```bash
    git clone https://github.com/Hoang-Sang/recommend_hotel.git
    cd recommend_hotel
    ```

2.  **Create a Virtual Environment**
    ```bash
    conda create -n hotel_env python=3.11
    conda activate hotel_env
    ```

3.  **Install Dependencies**
    ```bash
    pip install -r requirements.txt
    ```

    > **Note:** The project relies on `sentence-transformers`, `torch`, and `transformers`. Ensure you have a stable internet connection for the initial download of models.

4.  **Prepare Data & Models**
    Before running the app, you need to generate the AI artifacts (embeddings, TF-IDF matrices).
    ```bash
    python scripts/generate_artifacts.py
    ```

5.  **Initialize Database**
    Populate the SQLite database with the processed data.
    ```bash
    python scripts/setup_database.py
    ```

## Running the Project

Once installed, start the development server:

```bash
python run.py
```

-   The application will be accessible at: `http://127.0.0.1:5000`
-   **Admin Account**: `admin@hotel.com` / `123456`

## Troubleshooting

**1. "ModuleNotFoundError"**
-   Ensure you activated the conda environment: `conda activate hotel_env`.
-   Run `pip install -r requirements.txt` again.

**2. Models downloading too slowly?**
-   The first run of `generate_artifacts.py` downloads ~1GB of models. This is normal.
-   Check your internet connection or use a VPN if HuggingFace is slow.

**3. "Port 5000 is in use"**
-   Kill the process using the port or change the port in `run.py`: `app.run(port=5001)`.

## Environment Configuration

The project is designed to run out-of-the-box with sensible defaults. However, you can configure the following in `app/utils/ai_engine.py` or by adding a `.env` file (future support):

-   `MODEL_NAME`: The HuggingFace model used for embeddings (Default: `bkai-foundation-models/vietnamese-bi-encoder`).
-   `DEVICE`: Set to `cpu` or `cuda` depending on hardware availability.

## 📂 Folder Structure

```
recommend_hotel/
├── app/
│   ├── models/          # Database Models (User, Hotel)
│   ├── routes/          # Flask Blueprints (Search, Auth, Dashboard)
│   ├── static/          # CSS, JS, Images
│   ├── templates/       # HTML Templates (Jinja2)
│   └── utils/           # Helper functions & AI Engine
├── data/
│   ├── raw/             # Original datasets
│   ├── processed_data/  # Cleaned CSVs
│   └── models/          # Saved Artifacts (.pkl)
├── notebooks/           # Jupyter Notebooks for EDA & Experiments
├── scripts/             # Utility scripts (Data Gen, DB Setup)
├── requirements.txt     # Python dependencies
├── run.py               # Application Entry Point
└── README.md            # Project Documentation
```

## Contribution Guidelines

We welcome contributions! Please follow these steps:

1.  **Fork** the repository.
2.  Create a feature branch: `git checkout -b feature/amazing-feature`.
3.  Commit your changes: `git commit -m 'Add amazing feature'`.
4.  Push to the branch: `git push origin feature/amazing-feature`.
5.  Open a **Pull Request**.

## LICENSE

This project is licensed under the **MIT License** - see the [LICENSE](LICENSE) file for details.

## Roadmap

-   [x] **Phase 1**: Core Search & AI Integration (Completed)
-   [x] **Phase 2**: UI/UX Overhaul & Real-time Filters (Completed)
-   [ ] **Phase 3**: User Personalization & History
-   [ ] **Phase 4**: Integration with Real Booking APIs
-   [ ] **Phase 5**: Mobile App Development (React Native)

## Acknowledge 

We would like to express our sincere gratitude to the following projects and organizations for making their open-source resources publicly available, which greatly supported this work:

NLPHUST for providing the Vietnamese NER model
ner-vietnamese-electra-base
https://huggingface.co/NlpHUST/ner-vietnamese-electra-base

Hugging Face & UKPLab for developing and maintaining the Sentence-Transformers framework, which forms the foundation for sentence embedding and semantic similarity tasks
https://github.com/huggingface/sentence-transformers

BKAI (Bach Khoa AI) for releasing the high-quality Vietnamese sentence embedding model
vietnamese-bi-encoder
https://huggingface.co/bkai-foundation-models/vietnamese-bi-encoder

---
## Contact

Created by **Group 17** - aspiring Data Scientist.

- **GitHub**: [github.com/Hoang-Sang](https://github.com/Hoang-Sang)

## Video Demo
**Link Youtube**: https://youtu.be/-_HkDB86IwQ?si=5hJr9hICumRJqYOL

---

