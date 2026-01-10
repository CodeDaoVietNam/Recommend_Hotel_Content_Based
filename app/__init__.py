from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from config.development import Config

db = SQLAlchemy()
login_manager = LoginManager()

def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    db.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'

    # Import models để SQLAlchemy nhận diện
    from app.models.user import User
    from app.models.hotel import Hotel

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    # Register Blueprints
    from app.routes.auth import auth_bp
    from app.routes.dashboard import dashboard_bp
    from app.routes.search import search_bp
    from app.routes.prompt import prompt_bp

    app.register_blueprint(auth_bp, url_prefix='/auth')
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(search_bp, url_prefix='/search')
    app.register_blueprint(prompt_bp, url_prefix='/api/v1/prompt') # URL khớp với assistant.js

    # --- [MỚI] KHỞI TẠO MODEL 1 LẦN KHI APP CHẠY ---
    with app.app_context():
        from app.utils.ai_engine import HotelRecommender
        HotelRecommender.get_instance()

    return app