from flask import Flask
from flask_cors import CORS
from flask_migrate import Migrate
from flask_jwt_extended import JWTManager
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flasgger import Swagger
from dotenv import load_dotenv
import os

from config import Config
from extensions import db, ma
from models import User, Post, Comment, Category, Ticket, TicketComment, TicketAttachment, TicketHistory
from routes.auth import auth_bp
from routes.posts import posts_bp
from routes.comments import comments_bp
from routes.categories import categories_bp
from routes.search import search_bp
from routes.tickets import tickets_bp
from utils.error_handlers import register_error_handlers
from utils.cache import cache_manager

load_dotenv()

# Initialize rate limiter
limiter = Limiter(
    app=None,  # Will be initialized later
    key_func=get_remote_address,
    default_limits=[Config.RATELIMIT_DEFAULT],
    storage_uri=Config.RATELIMIT_STORAGE_URL,
    strategy=Config.RATELIMIT_STRATEGY,
    enabled=Config.RATELIMIT_ENABLED
)

def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)
    
    # Initialize extensions
    # Database connection pooling is configured via SQLALCHEMY_ENGINE_OPTIONS in config
    db.init_app(app)
    ma.init_app(app)
    CORS(app)
    JWTManager(app)
    Migrate(app, db)
    cache_manager.init_app(app)
    
    # Initialize rate limiter
    limiter.init_app(app)
    
    # Security headers
    @app.after_request
    def set_security_headers(response):
        """Set security headers for all responses"""
        # XSS Protection
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['X-Frame-Options'] = 'DENY'
        response.headers['X-XSS-Protection'] = '1; mode=block'
        
        # Content Security Policy
        response.headers['Content-Security-Policy'] = (
            "default-src 'self'; "
            "script-src 'self' 'unsafe-inline'; "
            "style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data: https:; "
            "font-src 'self' data:; "
            "connect-src 'self'; "
            "frame-ancestors 'none'"
        )
        
        # HTTPS enforcement in production
        if app.config.get('PREFERRED_URL_SCHEME') == 'https':
            response.headers['Strict-Transport-Security'] = 'max-age=31536000; includeSubDomains'
        
        return response
    
    # Initialize Swagger
    swagger_config = {
        "headers": [],
        "specs": [
            {
                "endpoint": "apispec",
                "route": "/apispec.json",
                "rule_filter": lambda rule: True,
                "model_filter": lambda tag: True,
            }
        ],
        "static_url_path": "/flasgger_static",
        "swagger_ui": True,
        "specs_route": "/api/docs"
    }
    
    swagger_template = {
        "swagger": "2.0",
        "info": {
            "title": "Blogging Platform API",
            "description": "A REST API for a blogging platform with JWT authentication",
            "version": "1.0.0"
        },
        "securityDefinitions": {
            "Bearer": {
                "type": "apiKey",
                "name": "Authorization",
                "in": "header",
                "description": "JWT Authorization header using the Bearer scheme. Example: \"Authorization: Bearer {token}\""
            }
        },
        "security": [
            {
                "Bearer": []
            }
        ]
    }
    
    Swagger(app, config=swagger_config, template=swagger_template)
    
    # Register error handlers
    register_error_handlers(app)
    
    # Register blueprints
    app.register_blueprint(auth_bp, url_prefix='/api/auth')
    app.register_blueprint(posts_bp, url_prefix='/api/posts')
    app.register_blueprint(comments_bp, url_prefix='/api/comments')
    app.register_blueprint(categories_bp, url_prefix='/api/categories')
    app.register_blueprint(search_bp, url_prefix='/api/search')
    app.register_blueprint(tickets_bp, url_prefix='/api/tickets')
    
    # Apply rate limiting to specific routes after blueprints are registered
    from config import Config
    # Rate limits are configured via Flask-Limiter decorators
    # The limiter instance is shared across the app
    
    # Create tables
    with app.app_context():
        db.create_all()
    
    return app

if __name__ == '__main__':
    app = create_app()
    app.run(debug=True, host='0.0.0.0', port=5000)
