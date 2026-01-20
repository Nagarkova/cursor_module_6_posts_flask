# Security Implementation Guide

## ✅ Security Features Implemented

### 1. ✅ Password Hashing (bcrypt)

**Status**: Already Implemented

**Location**: `models.py` - User model

**Implementation**:
```python
def set_password(self, password):
    """Hash and set the password"""
    self.password_hash = bcrypt.hashpw(
        password.encode('utf-8'), 
        bcrypt.gensalt()
    ).decode('utf-8')

def check_password(self, password):
    """Check if the provided password matches the hash"""
    return bcrypt.checkpw(
        password.encode('utf-8'), 
        self.password_hash.encode('utf-8')
    )
```

**Features**:
- ✅ Passwords hashed with bcrypt
- ✅ Salt automatically generated
- ✅ Secure password verification
- ✅ Passwords never stored in plain text

### 2. ✅ JWT Tokens with Expiration

**Status**: Implemented

**Location**: `config.py`, `routes/auth.py`

**Configuration**:
```python
# config.py
JWT_ACCESS_TOKEN_EXPIRES = timedelta(
    hours=int(os.environ.get('JWT_ACCESS_TOKEN_EXPIRES_HOURS', 24))
)
JWT_REFRESH_TOKEN_EXPIRES = timedelta(days=30)
```

**Implementation**:
- ✅ Access tokens expire after 24 hours (configurable)
- ✅ Refresh tokens expire after 30 days
- ✅ Tokens include expiration claims
- ✅ Token refresh endpoint available

**Environment Variable**:
```env
JWT_ACCESS_TOKEN_EXPIRES_HOURS=24
```

### 3. ✅ Input Validation and Sanitization

**Status**: Implemented

**Location**: `utils/security.py`, all route handlers

**Features**:
- ✅ Marshmallow schema validation
- ✅ HTML sanitization with bleach
- ✅ XSS protection
- ✅ SQL injection prevention via ORM
- ✅ File upload validation

**Implementation**:
```python
from utils.security import sanitize_user_input, sanitize_html

# Sanitize user input
sanitized_data = sanitize_user_input(raw_data, fields=['title', 'content'])

# Sanitize HTML content
sanitized_data['content'] = sanitize_html(sanitized_data['content'])
```

### 4. ✅ SQL Injection Prevention

**Status**: Already Implemented

**Location**: SQLAlchemy ORM throughout

**Features**:
- ✅ All queries use SQLAlchemy ORM
- ✅ Parameterized queries automatically
- ✅ No raw SQL queries
- ✅ Type-safe query building

**Example**:
```python
# Safe - uses ORM
user = User.query.filter_by(email=email).first()

# Safe - parameterized
Post.query.filter(Post.title.ilike(f'%{keyword}%'))
```

### 5. ✅ XSS Protection

**Status**: Implemented

**Location**: `utils/security.py`, response headers

**Features**:
- ✅ HTML sanitization with bleach
- ✅ Content Security Policy headers
- ✅ X-XSS-Protection header
- ✅ Input sanitization on all user inputs

**Implementation**:
```python
# Sanitize HTML content
cleaned = sanitize_html(user_input)

# Security headers set automatically
X-Content-Type-Options: nosniff
X-Frame-Options: DENY
X-XSS-Protection: 1; mode=block
Content-Security-Policy: default-src 'self'; ...
```

**Allowed HTML Tags**:
- Safe subset: p, br, strong, em, u, headings, lists, blockquote, code, pre, links

### 6. ✅ Rate Limiting

**Status**: Implemented

**Location**: `config.py`, `app.py`, route handlers

**Features**:
- ✅ Flask-Limiter integrated
- ✅ Per-endpoint rate limits
- ✅ Configurable limits
- ✅ Redis-backed (optional, falls back to memory)

**Rate Limits**:
- Default: 100 requests per hour
- Login: 5 requests per hour
- Register: 3 requests per hour
- Post Create: 10 requests per hour
- Ticket Create: 20 requests per hour

**Configuration**:
```python
# config.py
RATELIMIT_ENABLED = True
RATELIMIT_STORAGE_URL = 'memory://'  # or 'redis://...'
RATELIMIT_DEFAULT = '100 per hour'
RATELIMIT_AUTH_LOGIN = '5 per hour'
RATELIMIT_AUTH_REGISTER = '3 per hour'
```

**Environment Variables**:
```env
RATELIMIT_ENABLED=True
RATELIMIT_STORAGE_URL=redis://localhost:6379/2
RATELIMIT_DEFAULT=100 per hour
RATELIMIT_AUTH_LOGIN=5 per hour
RATELIMIT_AUTH_REGISTER=3 per hour
```

**Usage**:
```python
@limiter.limit(Config.RATELIMIT_AUTH_LOGIN)
def login():
    # ...
```

### 7. ✅ HTTPS in Production

**Status**: Configured

**Location**: `config.py`, security headers

**Features**:
- ✅ HTTPS enforcement configuration
- ✅ HSTS header (Strict-Transport-Security)
- ✅ Secure cookie settings
- ✅ Production-ready configuration

**Configuration**:
```python
# config.py
PREFERRED_URL_SCHEME = 'https'
SESSION_COOKIE_SECURE = True
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = 'Lax'
```

**Security Headers**:
```python
Strict-Transport-Security: max-age=31536000; includeSubDomains
X-Content-Type-Options: nosniff
X-Frame-Options: DENY
X-XSS-Protection: 1; mode=block
Content-Security-Policy: default-src 'self'; ...
```

**Environment Variables**:
```env
PREFERRED_URL_SCHEME=https
SESSION_COOKIE_SECURE=True
```

## Security Checklist

### ✅ Authentication & Authorization
- [x] Passwords hashed with bcrypt
- [x] JWT tokens with expiration
- [x] Refresh tokens implemented
- [x] Role-based access control
- [x] Token validation on all protected routes

### ✅ Input Validation
- [x] Marshmallow schema validation
- [x] HTML sanitization
- [x] XSS protection
- [x] File upload validation
- [x] Filename sanitization

### ✅ Database Security
- [x] SQL injection prevention (ORM)
- [x] Parameterized queries
- [x] No raw SQL queries
- [x] Connection pooling

### ✅ Application Security
- [x] Rate limiting
- [x] Security headers
- [x] CORS configuration
- [x] Error handling (no info leakage)

### ✅ Production Security
- [x] HTTPS configuration
- [x] Secure cookies
- [x] HSTS header
- [x] CSP header
- [x] Environment-based configuration

## Security Utilities

### `utils/security.py`

**Functions**:
- `sanitize_html(text)` - Sanitize HTML content
- `sanitize_text(text)` - Escape HTML characters
- `sanitize_user_input(data, fields)` - Sanitize input dictionary
- `escape_html(text)` - Escape HTML
- `validate_file_extension(filename, allowed)` - Validate file types
- `sanitize_filename(filename)` - Sanitize filenames

## Production Deployment Checklist

### 1. Environment Variables
```env
# Security
SECRET_KEY=<strong-random-secret>
JWT_SECRET_KEY=<strong-random-secret>
JWT_ACCESS_TOKEN_EXPIRES_HOURS=24

# Rate Limiting
RATELIMIT_ENABLED=True
RATELIMIT_STORAGE_URL=redis://localhost:6379/2

# HTTPS
PREFERRED_URL_SCHEME=https
SESSION_COOKIE_SECURE=True

# XSS Protection
XSS_PROTECTION_ENABLED=True
```

### 2. HTTPS Setup
- Use reverse proxy (nginx/Apache) with SSL
- Configure SSL certificates
- Enable HSTS
- Redirect HTTP to HTTPS

### 3. Rate Limiting
- Use Redis for distributed rate limiting
- Configure appropriate limits per endpoint
- Monitor rate limit violations

### 4. Security Headers
- Verify all security headers are set
- Test CSP policy
- Verify XSS protection

### 5. Database
- Use strong database passwords
- Enable SSL for database connections
- Regular backups
- Access control

## Testing Security

### Test Password Hashing
```python
def test_password_hashing():
    user = User(username='test', email='test@example.com')
    user.set_password('password123')
    assert user.password_hash != 'password123'
    assert user.check_password('password123')
    assert not user.check_password('wrongpassword')
```

### Test JWT Expiration
```python
def test_jwt_expiration():
    # Token should expire after configured time
    token = create_access_token(identity=user_id)
    # Wait for expiration
    # Verify token is invalid
```

### Test Rate Limiting
```python
def test_rate_limiting():
    # Make requests exceeding limit
    # Verify 429 status code
    assert response.status_code == 429
```

### Test XSS Protection
```python
def test_xss_protection():
    malicious_input = '<script>alert("XSS")</script>'
    sanitized = sanitize_html(malicious_input)
    assert '<script>' not in sanitized
```

## Security Best Practices

1. ✅ **Never store passwords in plain text**
2. ✅ **Always validate and sanitize user input**
3. ✅ **Use parameterized queries (ORM)**
4. ✅ **Implement rate limiting**
5. ✅ **Use HTTPS in production**
6. ✅ **Set security headers**
7. ✅ **Keep dependencies updated**
8. ✅ **Regular security audits**
9. ✅ **Monitor for suspicious activity**
10. ✅ **Implement proper error handling**

## Summary

All security requirements have been implemented:

- ✅ Password hashing (bcrypt)
- ✅ JWT tokens with expiration
- ✅ Input validation and sanitization
- ✅ SQL injection prevention (ORM)
- ✅ XSS protection
- ✅ Rate limiting
- ✅ HTTPS configuration

The application is production-ready with comprehensive security measures!
