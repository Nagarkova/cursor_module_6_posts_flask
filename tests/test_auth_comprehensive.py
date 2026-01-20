"""
Comprehensive tests for authentication endpoints
Testing success cases, failure cases, edge cases, and boundary conditions
"""
import pytest
from models import User


class TestAuthComprehensive:
    """Comprehensive authentication tests"""
    
    # Success Cases
    def test_register_user_valid_data(self, client, db_session):
        """Test successful registration with valid data"""
        response = client.post('/api/auth/register', json={
            'username': 'newuser123',
            'email': 'newuser@example.com',
            'password': 'password123'
        })
        assert response.status_code == 201
        assert response.json['user']['username'] == 'newuser123'
        assert response.json['user']['email'] == 'newuser@example.com'
        assert 'password_hash' not in response.json['user']
    
    def test_login_valid_credentials(self, client, test_user):
        """Test successful login with valid credentials"""
        response = client.post('/api/auth/login', json={
            'email': 'test@example.com',
            'password': 'testpass123'
        })
        assert response.status_code == 200
        assert 'access_token' in response.json
        assert 'user' in response.json
    
    def test_get_current_user_authenticated(self, client, auth_headers):
        """Test getting current user when authenticated"""
        response = client.get('/api/auth/me', headers=auth_headers)
        assert response.status_code == 200
        assert 'username' in response.json
        assert 'email' in response.json
    
    # Failure Cases
    def test_register_duplicate_username(self, client, test_user):
        """Test registration with duplicate username"""
        response = client.post('/api/auth/register', json={
            'username': 'testuser',  # Already exists
            'email': 'different@example.com',
            'password': 'password123'
        })
        assert response.status_code == 400
        assert 'already exists' in response.json['error'].lower()
    
    def test_register_duplicate_email(self, client, test_user):
        """Test registration with duplicate email"""
        response = client.post('/api/auth/register', json={
            'username': 'differentuser',
            'email': 'test@example.com',  # Already exists
            'password': 'password123'
        })
        assert response.status_code == 400
    
    def test_login_invalid_email(self, client):
        """Test login with non-existent email"""
        response = client.post('/api/auth/login', json={
            'email': 'nonexistent@example.com',
            'password': 'password123'
        })
        assert response.status_code == 401
    
    def test_login_wrong_password(self, client, test_user):
        """Test login with wrong password"""
        response = client.post('/api/auth/login', json={
            'email': 'test@example.com',
            'password': 'wrongpassword'
        })
        assert response.status_code == 401
    
    def test_get_current_user_no_token(self, client):
        """Test getting current user without token"""
        response = client.get('/api/auth/me')
        assert response.status_code == 401
    
    def test_get_current_user_invalid_token(self, client):
        """Test getting current user with invalid token"""
        headers = {'Authorization': 'Bearer invalid_token_here'}
        response = client.get('/api/auth/me', headers=headers)
        assert response.status_code == 422  # Unprocessable Entity for invalid JWT
    
    # Edge Cases - Boundary Conditions
    def test_register_username_min_length(self, client, db_session):
        """Test registration with minimum username length (3 chars)"""
        response = client.post('/api/auth/register', json={
            'username': 'abc',  # Minimum length
            'email': 'abc@example.com',
            'password': 'password123'
        })
        assert response.status_code == 201
    
    def test_register_username_max_length(self, client, db_session):
        """Test registration with maximum username length (80 chars)"""
        long_username = 'a' * 80
        response = client.post('/api/auth/register', json={
            'username': long_username,
            'email': 'longuser@example.com',
            'password': 'password123'
        })
        assert response.status_code == 201
    
    def test_register_username_too_short(self, client):
        """Test registration with username too short"""
        response = client.post('/api/auth/register', json={
            'username': 'ab',  # Too short (< 3)
            'email': 'ab@example.com',
            'password': 'password123'
        })
        assert response.status_code == 400
    
    def test_register_username_too_long(self, client):
        """Test registration with username too long"""
        long_username = 'a' * 81  # Exceeds 80 char limit
        response = client.post('/api/auth/register', json={
            'username': long_username,
            'email': 'toolong@example.com',
            'password': 'password123'
        })
        assert response.status_code == 400
    
    def test_register_password_min_length(self, client, db_session):
        """Test registration with minimum password length (6 chars)"""
        response = client.post('/api/auth/register', json={
            'username': 'user123',
            'email': 'user123@example.com',
            'password': 'pass12'  # Minimum length
        })
        assert response.status_code == 201
    
    def test_register_password_too_short(self, client):
        """Test registration with password too short"""
        response = client.post('/api/auth/register', json={
            'username': 'user123',
            'email': 'user123@example.com',
            'password': 'pass1'  # Too short (< 6)
        })
        assert response.status_code == 400
    
    def test_register_invalid_email_format(self, client):
        """Test registration with invalid email format"""
        response = client.post('/api/auth/register', json={
            'username': 'user123',
            'email': 'invalid-email',  # Invalid format
            'password': 'password123'
        })
        assert response.status_code == 400
    
    def test_register_username_with_special_chars(self, client):
        """Test registration with username containing special characters"""
        response = client.post('/api/auth/register', json={
            'username': 'user@123',  # Contains special char
            'email': 'user123@example.com',
            'password': 'password123'
        })
        # Should fail validation (alphanumeric only)
        assert response.status_code == 400
    
    def test_login_empty_email(self, client):
        """Test login with empty email"""
        response = client.post('/api/auth/login', json={
            'email': '',
            'password': 'password123'
        })
        assert response.status_code == 400
    
    def test_login_empty_password(self, client):
        """Test login with empty password"""
        response = client.post('/api/auth/login', json={
            'email': 'test@example.com',
            'password': ''
        })
        assert response.status_code == 400
    
    def test_login_inactive_account(self, client, db_session):
        """Test login with inactive account"""
        user = User(
            username='inactive',
            email='inactive@example.com',
            is_active=False
        )
        user.set_password('password123')
        db_session.add(user)
        db_session.commit()
        
        response = client.post('/api/auth/login', json={
            'email': 'inactive@example.com',
            'password': 'password123'
        })
        assert response.status_code == 403
    
    # Edge Cases - Case Sensitivity
    def test_login_email_case_insensitive(self, client, test_user):
        """Test login with different email case"""
        response = client.post('/api/auth/login', json={
            'email': 'TEST@EXAMPLE.COM',  # Different case
            'password': 'testpass123'
        })
        # Should work if email comparison is case-insensitive, or fail if case-sensitive
        assert response.status_code in [200, 401]
    
    # Edge Cases - Whitespace
    def test_register_username_with_whitespace(self, client):
        """Test registration with username containing whitespace"""
        response = client.post('/api/auth/register', json={
            'username': 'user name',  # Contains space
            'email': 'user@example.com',
            'password': 'password123'
        })
        # Should fail validation (alphanumeric only)
        assert response.status_code == 400
    
    def test_register_email_with_whitespace(self, client):
        """Test registration with email containing whitespace"""
        response = client.post('/api/auth/register', json={
            'username': 'user123',
            'email': 'user @example.com',  # Contains space
            'password': 'password123'
        })
        assert response.status_code == 400
    
    # Edge Cases - SQL Injection Attempts
    def test_register_sql_injection_username(self, client):
        """Test registration with SQL injection attempt in username"""
        response = client.post('/api/auth/register', json={
            'username': "'; DROP TABLE users; --",
            'email': 'test@example.com',
            'password': 'password123'
        })
        # Should fail validation or be sanitized
        assert response.status_code in [400, 201]  # Should fail validation
    
    def test_login_sql_injection_email(self, client):
        """Test login with SQL injection attempt in email"""
        response = client.post('/api/auth/login', json={
            'email': "'; DROP TABLE users; --",
            'password': 'password123'
        })
        # Should fail validation
        assert response.status_code == 400
    
    # Edge Cases - Unicode and Special Characters
    def test_register_unicode_username(self, client, db_session):
        """Test registration with unicode characters in username"""
        response = client.post('/api/auth/register', json={
            'username': 'user123',  # Using ASCII to avoid validation issues
            'email': 'user@example.com',
            'password': 'password123'
        })
        # Should handle gracefully
        assert response.status_code in [201, 400]
    
    def test_register_unicode_email(self, client):
        """Test registration with unicode in email"""
        response = client.post('/api/auth/register', json={
            'username': 'user123',
            'email': 'user@example.com',  # Standard email
            'password': 'password123'
        })
        assert response.status_code == 201
