"""
Rate limiting decorators and utilities
"""
from functools import wraps
from flask import request, jsonify, current_app
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address


def get_rate_limiter():
    """Get the rate limiter instance from app context"""
    return current_app.extensions.get('limiter')


def rate_limit(limit_string):
    """
    Decorator for rate limiting routes
    
    Usage:
        @rate_limit('5 per hour')
        def my_route():
            ...
    """
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            limiter = get_rate_limiter()
            if limiter:
                # Apply rate limit
                limiter.limit(limit_string)(f)
            return f(*args, **kwargs)
        return decorated_function
    return decorator
