import pytest
import json
from models import User


class TestAuth:
    """Test authentication endpoints"""
    
    def test_register_user_success(self, client, db_session):
        """Test successful user registration"""
        response = client.post('/api/auth/register', json={
            'username': 'newuser',
            'email': 'newuser@example.com',
            'password': 'password123'
        })
        assert response.status_code == 201
        assert 'user' in response.json
        assert response.json['user']['username'] == 'newuser'
        assert response.json['user']['email'] == 'newuser@example.com'
        assert 'password_hash' not in response.json['user']
    
    def test_register_duplicate_email(self, client, test_user):
        """Test registration with duplicate email"""
        response = client.post('/api/auth/register', json={
            'username': 'differentuser',
            'email': 'test@example.com',
            'password': 'password123'
        })
        assert response.status_code == 400
        assert 'already exists' in response.json['error'].lower()
    
    def test_register_invalid_data(self, client):
        """Test registration with invalid data"""
        response = client.post('/api/auth/register', json={
            'username': 'ab',  # Too short
            'email': 'invalid-email',
            'password': '123'  # Too short
        })
        assert response.status_code == 400
    
    def test_login_success(self, client, test_user):
        """Test successful login"""
        response = client.post('/api/auth/login', json={
            'email': 'test@example.com',
            'password': 'testpass123'
        })
        assert response.status_code == 200
        assert 'access_token' in response.json
        assert 'user' in response.json
    
    def test_login_invalid_credentials(self, client, test_user):
        """Test login with invalid credentials"""
        response = client.post('/api/auth/login', json={
            'email': 'test@example.com',
            'password': 'wrongpassword'
        })
        assert response.status_code == 401
    
    def test_get_current_user(self, client, auth_headers):
        """Test getting current authenticated user"""
        response = client.get('/api/auth/me', headers=auth_headers)
        assert response.status_code == 200
        assert 'username' in response.json
        assert 'email' in response.json
    
    def test_get_current_user_unauthorized(self, client):
        """Test getting current user without authentication"""
        response = client.get('/api/auth/me')
        assert response.status_code == 401
