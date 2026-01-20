import pytest
from datetime import datetime, timedelta
from models import Post


class TestSearch:
    """Test search endpoints"""
    
    def test_search_by_keyword(self, client, test_post):
        """Test searching posts by keyword"""
        response = client.get('/api/search?q=test')
        assert response.status_code == 200
        assert len(response.json['posts']) >= 1
        assert 'pagination' in response.json
    
    def test_search_no_results(self, client):
        """Test search with no matching results"""
        response = client.get('/api/search?q=nonexistentkeyword12345')
        assert response.status_code == 200
        assert len(response.json['posts']) == 0
    
    def test_search_by_category(self, client, test_post, test_category):
        """Test searching by category"""
        response = client.get(f'/api/search?category={test_category.name}')
        assert response.status_code == 200
        assert len(response.json['posts']) >= 1
    
    def test_search_pagination(self, client, db_session, test_user, test_category):
        """Test search pagination"""
        # Create multiple posts
        for i in range(25):
            post = Post(
                title=f'Search Post {i}',
                content=f'Content {i}',
                slug=f'search-post-{i}',
                is_published=True,
                author_id=test_user.id,
                category_id=test_category.id
            )
            db_session.add(post)
        db_session.commit()
        
        response = client.get('/api/search?q=Search&page=1&per_page=20')
        assert response.status_code == 200
        assert len(response.json['posts']) == 20
        assert response.json['pagination']['pages'] == 2
