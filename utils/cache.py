import json
import hashlib
from functools import wraps
from flask import request, current_app
import redis
from extensions import db

class CacheManager:
    def __init__(self, app=None):
        self.redis_client = None
        self.app = None
        if app:
            self.init_app(app)
    
    def init_app(self, app):
        self.app = app
        try:
            self.redis_client = redis.Redis.from_url(
                app.config['REDIS_URL'],
                decode_responses=True,
                socket_connect_timeout=2,
                socket_timeout=2
            )
            # Test connection
            self.redis_client.ping()
            app.logger.info("Redis cache connected successfully")
        except (redis.ConnectionError, redis.TimeoutError) as e:
            app.logger.warning(f"Redis not available, caching disabled: {e}")
            self.redis_client = None
    
    def is_available(self):
        return self.redis_client is not None
    
    def get(self, key):
        """Get value from cache"""
        if not self.is_available():
            return None
        try:
            value = self.redis_client.get(key)
            if value:
                return json.loads(value)
            return None
        except Exception as e:
            current_app.logger.error(f"Cache get error: {e}")
            return None
    
    def set(self, key, value, timeout=None):
        """Set value in cache"""
        if not self.is_available():
            return False
        try:
            timeout = timeout or current_app.config.get('CACHE_DEFAULT_TIMEOUT', 300)
            self.redis_client.setex(
                key,
                timeout,
                json.dumps(value, default=str)
            )
            return True
        except Exception as e:
            current_app.logger.error(f"Cache set error: {e}")
            return False
    
    def delete(self, key):
        """Delete key from cache"""
        if not self.is_available():
            return False
        try:
            self.redis_client.delete(key)
            return True
        except Exception as e:
            current_app.logger.error(f"Cache delete error: {e}")
            return False
    
    def delete_pattern(self, pattern):
        """Delete all keys matching pattern"""
        if not self.is_available():
            return False
        try:
            keys = self.redis_client.keys(pattern)
            if keys:
                self.redis_client.delete(*keys)
            return True
        except Exception as e:
            current_app.logger.error(f"Cache delete_pattern error: {e}")
            return False
    
    def clear_all(self):
        """Clear all cache"""
        if not self.is_available():
            return False
        try:
            self.redis_client.flushdb()
            return True
        except Exception as e:
            current_app.logger.error(f"Cache clear_all error: {e}")
            return False


# Global cache manager instance
cache_manager = CacheManager()


def cache_key_generator(*args, **kwargs):
    """Generate cache key from function arguments and request parameters"""
    key_parts = []
    
    # Add function name
    if args:
        key_parts.append(str(args[0].__name__ if callable(args[0]) else args[0]))
    
    # Add request args
    if request.args:
        sorted_args = sorted(request.args.items())
        key_parts.append(hashlib.md5(str(sorted_args).encode()).hexdigest())
    
    # Add kwargs
    if kwargs:
        sorted_kwargs = sorted(kwargs.items())
        key_parts.append(hashlib.md5(str(sorted_kwargs).encode()).hexdigest())
    
    return ':'.join(key_parts) if key_parts else 'default'


def cached(timeout=None, key_prefix='cache'):
    """Decorator to cache function results"""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            # Generate cache key
            cache_key = f"{key_prefix}:{f.__name__}:{cache_key_generator(*args, **kwargs)}"
            
            # Try to get from cache
            cached_value = cache_manager.get(cache_key)
            if cached_value is not None:
                return cached_value
            
            # Execute function
            result = f(*args, **kwargs)
            
            # Store in cache
            cache_manager.set(cache_key, result, timeout)
            
            return result
        return decorated_function
    return decorator


def invalidate_cache(pattern):
    """Invalidate cache keys matching pattern"""
    cache_manager.delete_pattern(pattern)


def invalidate_post_cache(post_id=None):
    """Invalidate post-related cache"""
    if post_id:
        # Invalidate specific post cache (all user variations)
        cache_manager.delete_pattern(f"post:{post_id}:*")
    
    # Invalidate post listings
    cache_manager.delete_pattern("posts:*")
    cache_manager.delete_pattern("search:*")
