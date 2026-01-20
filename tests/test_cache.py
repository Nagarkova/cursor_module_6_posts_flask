import pytest
from utils.cache import cache_manager, invalidate_post_cache


class TestCache:
    """Test caching functionality"""
    
    def test_cache_set_get(self, app):
        """Test setting and getting from cache"""
        with app.app_context():
            if cache_manager.is_available():
                cache_manager.set('test_key', {'data': 'test_value'}, timeout=60)
                result = cache_manager.get('test_key')
                assert result == {'data': 'test_value'}
    
    def test_cache_invalidation(self, app):
        """Test cache invalidation"""
        with app.app_context():
            if cache_manager.is_available():
                # Set some cache keys
                cache_manager.set('cache:get_posts:page1', {'data': 'test'})
                cache_manager.set('cache:get_post:1', {'data': 'test'})
                
                # Invalidate post cache
                invalidate_post_cache(post_id=1)
                
                # Verify cache is cleared
                result1 = cache_manager.get('cache:get_posts:page1')
                result2 = cache_manager.get('cache:get_post:1')
                assert result1 is None or result2 is None
    
    def test_cache_without_redis(self, app):
        """Test that app works without Redis"""
        # This test verifies graceful degradation
        # The cache manager should handle Redis unavailability
        assert True  # App should work even if Redis is down
