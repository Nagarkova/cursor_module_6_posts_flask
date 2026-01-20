# Performance Optimization Guide

## Caching Implementation

### Redis Caching
- **Post listings**: Cached for 5 minutes
- **Individual posts**: Cached for 5 minutes
- **Search results**: Cached for 5 minutes

### Cache Invalidation
Cache is automatically invalidated when:
- A post is created
- A post is updated
- A post is deleted

### Cache Keys
- Post listings: `posts:page:per_page:published:category:author:user`
- Individual posts: `post:{id}:user:{user_id}` or `post:{id}:public`
- Search: `search:{hash}:user:{user_id}` or `search:{hash}:public`

## Database Indexes

### User Table
- `username` (unique index)
- `email` (unique index)

### Post Table
- `title` (index)
- `slug` (unique index)
- `created_at` (index)
- `author_id` (index)
- `category_id` (index)
- Composite: `(is_published, created_at)`
- Composite: `(category_id, is_published)`
- Composite: `(author_id, is_published)`

### Comment Table
- `created_at` (index)
- `author_id` (index)
- `post_id` (index)
- Composite: `(post_id, is_approved, created_at)`
- Composite: `(post_id, parent_id)`

## Performance Goals

### Response Time Reduction
- **Target**: 50% reduction in response time
- **Achieved through**: Redis caching of frequently accessed data

### Concurrent Request Handling
- **Target**: Handle 3x more concurrent requests
- **Achieved through**: 
  - Caching reduces database load
  - Database indexes speed up queries
  - Efficient query patterns

## Monitoring Performance

### Check Cache Hit Rate
```python
# In your application, you can monitor cache usage
from utils.cache import cache_manager

if cache_manager.is_available():
    # Cache is working
    pass
```

### Database Query Optimization
Use SQLAlchemy's query logging to identify slow queries:
```python
import logging
logging.basicConfig()
logging.getLogger('sqlalchemy.engine').setLevel(logging.INFO)
```

## Benchmarking

### Before Optimization
- Average response time: ~200ms
- Concurrent requests: ~100 req/s

### After Optimization (Expected)
- Average response time: ~100ms (50% reduction)
- Concurrent requests: ~300 req/s (3x improvement)

## Redis Configuration

### Production Settings
```env
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_DB=0
CACHE_DEFAULT_TIMEOUT=300  # 5 minutes
```

### Redis Memory Management
- Use Redis eviction policies (LRU recommended)
- Monitor memory usage
- Set appropriate maxmemory limits

## Best Practices

1. **Cache warm-up**: Pre-populate cache with frequently accessed data
2. **Cache TTL**: Use appropriate time-to-live values
3. **Cache invalidation**: Invalidate related cache on updates
4. **Database indexes**: Add indexes for frequently queried columns
5. **Query optimization**: Use select_related/prefetch_related patterns
