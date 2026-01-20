import pytest
from models import Category


class TestCategories:
    """Test category endpoints"""
    
    def test_get_categories_empty(self, client):
        """Test getting categories when none exist"""
        response = client.get('/api/categories')
        assert response.status_code == 200
        assert response.json == []
    
    def test_get_categories(self, client, test_category):
        """Test getting all categories"""
        response = client.get('/api/categories')
        assert response.status_code == 200
        assert len(response.json) == 1
        assert response.json[0]['name'] == 'Technology'
    
    def test_get_category_by_id(self, client, test_category):
        """Test getting a single category"""
        response = client.get(f'/api/categories/{test_category.id}')
        assert response.status_code == 200
        assert response.json['name'] == 'Technology'
    
    def test_create_category(self, client, auth_headers):
        """Test creating a category"""
        response = client.post('/api/categories',
            headers=auth_headers,
            json={
                'name': 'Science',
                'description': 'Science related posts'
            }
        )
        assert response.status_code == 201
        assert response.json['category']['name'] == 'Science'
    
    def test_create_duplicate_category(self, client, auth_headers, test_category):
        """Test creating duplicate category"""
        response = client.post('/api/categories',
            headers=auth_headers,
            json={
                'name': 'Technology',
                'description': 'Duplicate'
            }
        )
        assert response.status_code == 400
