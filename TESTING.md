# Testing Guide

## Running Tests

### Install Dependencies
```bash
pip install -r requirements.txt
```

### Run All Tests
```bash
pytest
```

### Run Tests with Coverage Report
```bash
pytest --cov=. --cov-report=html
```

This will generate an HTML coverage report in `htmlcov/index.html`.

### Run Specific Test File
```bash
pytest tests/test_auth.py
```

### Run Specific Test
```bash
pytest tests/test_auth.py::TestAuth::test_register_user_success
```

## Test Coverage

The test suite includes **35+ test cases** covering:

### Authentication Tests (7 tests)
- User registration (success, duplicate email, invalid data)
- User login (success, invalid credentials)
- Get current user (authenticated, unauthorized)

### Post Tests (11 tests)
- Get posts (empty, published only, with auth)
- Get single post
- Create post (authorized, unauthorized)
- Update post (authorized, unauthorized)
- Delete post
- Pagination

### Comment Tests (5 tests)
- Get comments (empty, with comments)
- Create comment (authorized, unauthorized)
- Nested comments

### Category Tests (5 tests)
- Get categories (empty, with categories)
- Get single category
- Create category (success, duplicate)

### Search Tests (4 tests)
- Search by keyword
- Search with no results
- Search by category
- Search pagination

### Cache Tests (3 tests)
- Cache set/get
- Cache invalidation
- Graceful degradation without Redis

## Test Coverage Goal

The project is configured to require **85%+ test coverage**. The coverage report shows:
- Which lines are covered
- Which lines are missing
- Branch coverage information

## Redis Setup for Testing

Redis is optional for testing. The cache manager gracefully degrades if Redis is unavailable:

```bash
# Start Redis (if available)
redis-server

# Or use Docker
docker run -d -p 6379:6379 redis:alpine
```

If Redis is not available, the application will still work, but caching will be disabled.

## Test Database

Tests use a separate SQLite database (`test_blog.db`) that is created and destroyed for each test run. This ensures test isolation.

## Fixtures

The test suite uses pytest fixtures defined in `conftest.py`:
- `app` - Flask application instance
- `client` - Test client
- `db_session` - Database session
- `test_user` - Sample user
- `test_category` - Sample category
- `test_post` - Sample post
- `auth_headers` - Authentication headers

## Performance Testing

To test performance improvements:
1. Run the application with Redis caching enabled
2. Use tools like `ab` (Apache Bench) or `wrk` to load test
3. Compare response times with and without caching

Expected improvements:
- **50% reduction** in response time for cached endpoints
- **3x more concurrent requests** handling capability
