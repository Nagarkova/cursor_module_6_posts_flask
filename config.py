import os
from datetime import timedelta
from dotenv import load_dotenv

load_dotenv()

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-secret-key-change-in-production'
    JWT_SECRET_KEY = os.environ.get('JWT_SECRET_KEY') or 'jwt-secret-key-change-in-production'
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or 'sqlite:///blog.db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # JWT Configuration with expiration
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(
        hours=int(os.environ.get('JWT_ACCESS_TOKEN_EXPIRES_HOURS', 24))
    )
    JWT_REFRESH_TOKEN_EXPIRES = timedelta(days=30)
    JWT_ALGORITHM = 'HS256'
    
    PROPAGATE_EXCEPTIONS = True
    
    # Rate Limiting Configuration
    RATELIMIT_ENABLED = os.environ.get('RATELIMIT_ENABLED', 'True').lower() == 'true'
    RATELIMIT_STORAGE_URL = os.environ.get('RATELIMIT_STORAGE_URL') or 'memory://'
    RATELIMIT_DEFAULT = os.environ.get('RATELIMIT_DEFAULT', '100 per hour')
    RATELIMIT_STRATEGY = 'fixed-window'
    
    # Rate limit per endpoint (requests per hour)
    RATELIMIT_AUTH_LOGIN = os.environ.get('RATELIMIT_AUTH_LOGIN', '5 per hour')
    RATELIMIT_AUTH_REGISTER = os.environ.get('RATELIMIT_AUTH_REGISTER', '3 per hour')
    RATELIMIT_POST_CREATE = os.environ.get('RATELIMIT_POST_CREATE', '10 per hour')
    RATELIMIT_TICKET_CREATE = os.environ.get('RATELIMIT_TICKET_CREATE', '20 per hour')
    
    # XSS Protection Configuration
    XSS_PROTECTION_ENABLED = os.environ.get('XSS_PROTECTION_ENABLED', 'True').lower() == 'true'
    
    # HTTPS Configuration
    PREFERRED_URL_SCHEME = os.environ.get('PREFERRED_URL_SCHEME', 'https')
    SESSION_COOKIE_SECURE = os.environ.get('SESSION_COOKIE_SECURE', 'True').lower() == 'true'
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'
    
    # Database connection pooling configuration
    SQLALCHEMY_ENGINE_OPTIONS = {
        'pool_size': int(os.environ.get('DB_POOL_SIZE', 10)),
        'max_overflow': int(os.environ.get('DB_MAX_OVERFLOW', 20)),
        'pool_pre_ping': True,  # Verify connections before using
        'pool_recycle': int(os.environ.get('DB_POOL_RECYCLE', 3600)),  # Recycle connections after 1 hour
        'echo': os.environ.get('SQLALCHEMY_ECHO', 'False').lower() == 'true'  # Log SQL queries
    }
    
    # Redis configuration
    REDIS_HOST = os.environ.get('REDIS_HOST') or 'localhost'
    REDIS_PORT = int(os.environ.get('REDIS_PORT') or 6379)
    REDIS_DB = int(os.environ.get('REDIS_DB') or 0)
    REDIS_URL = os.environ.get('REDIS_URL') or f'redis://{REDIS_HOST}:{REDIS_PORT}/{REDIS_DB}'
    CACHE_DEFAULT_TIMEOUT = int(os.environ.get('CACHE_DEFAULT_TIMEOUT') or 300)  # 5 minutes
    
    # Testing configuration
    TESTING = False
    TEST_DATABASE_URI = 'sqlite:///test_blog.db'
    
    # File upload configuration
    MAX_CONTENT_LENGTH = 10 * 1024 * 1024  # 10MB max file size
    UPLOAD_FOLDER = 'uploads/tickets'
