# Test Coverage Guide

## Test Suite Overview

The test suite is designed to achieve **80%+ code coverage** by testing:

1. ✅ **Success Cases** - Normal operation flows
2. ✅ **Failure Cases** - Error handling and validation
3. ✅ **Edge Cases** - Boundary conditions and limits
4. ✅ **Authorization** - Access control and permissions

## Test Files

### Core Tests
- `test_auth.py` - Basic authentication tests
- `test_auth_comprehensive.py` - Comprehensive auth tests (edge cases, boundaries)
- `test_posts.py` - Basic post tests
- `test_posts_comprehensive.py` - Comprehensive post tests (edge cases, boundaries)
- `test_comments.py` - Comment tests
- `test_categories.py` - Category tests
- `test_search.py` - Search tests
- `test_cache.py` - Cache tests
- `test_tickets_comprehensive.py` - Comprehensive ticket tests

## Test Categories

### 1. Success Cases
Tests that verify normal operation:
- Valid data input
- Successful creation/update/deletion
- Proper response format
- Correct status codes (200, 201)

### 2. Failure Cases
Tests that verify error handling:
- Missing required fields
- Invalid data formats
- Unauthorized access (401, 403)
- Not found errors (404)
- Validation errors (400)

### 3. Edge Cases & Boundary Conditions
Tests for limits and boundaries:
- Minimum length values
- Maximum length values
- Values exceeding limits
- Empty values
- Null/None values
- Special characters
- Unicode characters

### 4. Authorization Tests
Tests for access control:
- User can access own resources
- User cannot access others' resources
- Agent can access all resources
- Admin has full access
- Unauthenticated access blocked

## Running Tests

### Run All Tests
```bash
pytest
```

### Run with Coverage
```bash
pytest --cov=. --cov-report=html
```

### View Coverage Report
```bash
open htmlcov/index.html
```

### Run Specific Test File
```bash
pytest tests/test_posts_comprehensive.py
```

### Run Specific Test
```bash
pytest tests/test_posts_comprehensive.py::TestPostsComprehensive::test_create_post_minimal_fields
```

## Coverage Goals

- **Overall Coverage**: 80%+
- **Critical Paths**: 100% (authentication, authorization)
- **Business Logic**: 90%+ (ticket management, post CRUD)
- **Utilities**: 80%+ (helpers, validators)

## Test Fixtures

All common setup is handled via fixtures in `conftest.py`:
- `app` - Flask application
- `client` - Test client
- `db_session` - Database session
- `test_user`, `test_user2` - Test users
- `test_agent`, `test_admin` - Agent and admin users
- `auth_headers`, `agent_headers`, `admin_headers` - Auth headers
- `test_category` - Test category
- `test_post`, `test_post_unpublished` - Test posts
- `test_comment` - Test comment
- `test_ticket`, `test_ticket_assigned` - Test tickets
- `test_ticket_comment` - Test ticket comment

## Adding New Tests

When adding new tests:

1. **Test Success Case**: Verify normal operation
2. **Test Failure Case**: Verify error handling
3. **Test Edge Cases**: Test boundaries and limits
4. **Test Authorization**: Verify access control

### Example Test Structure
```python
def test_feature_success(self, client, auth_headers):
    """Test successful feature operation"""
    response = client.post('/api/endpoint',
        headers=auth_headers,
        json={'field': 'value'}
    )
    assert response.status_code == 201
    assert 'data' in response.json

def test_feature_failure(self, client, auth_headers):
    """Test feature failure case"""
    response = client.post('/api/endpoint',
        headers=auth_headers,
        json={}  # Missing required field
    )
    assert response.status_code == 400

def test_feature_edge_case(self, client, auth_headers):
    """Test feature edge case"""
    response = client.post('/api/endpoint',
        headers=auth_headers,
        json={'field': 'A' * 1000}  # Very long value
    )
    assert response.status_code in [201, 400]  # Should handle gracefully
```

## Coverage Reports

After running tests with coverage, check:
- `htmlcov/index.html` - HTML coverage report
- `coverage.xml` - XML coverage report (for CI/CD)
- Terminal output - Summary coverage report

## Continuous Improvement

- Add tests for new features
- Improve edge case coverage
- Test error scenarios
- Verify authorization rules
- Test performance boundaries
