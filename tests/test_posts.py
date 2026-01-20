import pytest
from models import Post, User


class TestPosts:
    """Test post endpoints"""
    
    def test_get_posts_empty(self, client):
        """Test getting posts when none exist"""
        response = client.get('/api/posts')
        assert response.status_code == 200
        assert response.json['posts'] == []
        assert response.json['pagination']['total'] == 0
    
    def test_get_posts_published_only(self, client, test_post, test_post_unpublished):
        """Test that non-authenticated users only see published posts"""
        response = client.get('/api/posts')
        assert response.status_code == 200
        assert len(response.json['posts']) == 1
        assert response.json['posts'][0]['title'] == 'Test Post'
    
    def test_get_posts_with_auth(self, client, auth_headers, test_post, test_post_unpublished):
        """Test getting all posts when authenticated"""
        response = client.get('/api/posts', headers=auth_headers)
        assert response.status_code == 200
        assert len(response.json['posts']) >= 1
    
    def test_get_post_by_id(self, client, test_post):
        """Test getting a single post"""
        response = client.get(f'/api/posts/{test_post.id}')
        assert response.status_code == 200
        assert response.json['title'] == 'Test Post'
        assert response.json['content'] == 'This is a test post content'
    
    def test_get_post_not_found(self, client):
        """Test getting non-existent post"""
        response = client.get('/api/posts/99999')
        assert response.status_code == 404
    
    def test_create_post(self, client, auth_headers, test_category):
        """Test creating a new post"""
        response = client.post('/api/posts', 
            headers=auth_headers,
            json={
                'title': 'New Post',
                'content': 'Content of new post',
                'excerpt': 'Excerpt',
                'category_id': test_category.id,
                'is_published': True
            }
        )
        assert response.status_code == 201
        assert response.json['post']['title'] == 'New Post'
        assert 'slug' in response.json['post']
    
    def test_create_post_unauthorized(self, client, test_category):
        """Test creating post without authentication"""
        response = client.post('/api/posts', json={
            'title': 'New Post',
            'content': 'Content'
        })
        assert response.status_code == 401
    
    def test_update_post(self, client, auth_headers, test_post):
        """Test updating a post"""
        response = client.put(f'/api/posts/{test_post.id}',
            headers=auth_headers,
            json={
                'title': 'Updated Title',
                'content': 'Updated content'
            }
        )
        assert response.status_code == 200
        assert response.json['post']['title'] == 'Updated Title'
    
    def test_update_post_unauthorized(self, client, test_user2, test_post, db_session):
        """Test updating post by non-author"""
        # Login as different user
        login_response = client.post('/api/auth/login', json={
            'email': 'test2@example.com',
            'password': 'testpass123'
        })
        token = login_response.json['access_token']
        headers = {'Authorization': f'Bearer {token}'}
        
        response = client.put(f'/api/posts/{test_post.id}',
            headers=headers,
            json={'title': 'Hacked Title'}
        )
        assert response.status_code == 403
    
    def test_delete_post(self, client, auth_headers, test_post, db_session):
        """Test deleting a post"""
        post_id = test_post.id
        response = client.delete(f'/api/posts/{post_id}', headers=auth_headers)
        assert response.status_code == 200
        
        # Verify post is deleted
        get_response = client.get(f'/api/posts/{post_id}')
        assert get_response.status_code == 404
    
    def test_get_posts_pagination(self, client, db_session, test_user, test_category):
        """Test post pagination"""
        # Create 25 posts
        for i in range(25):
            post = Post(
                title=f'Post {i}',
                content=f'Content {i}',
                slug=f'post-{i}',
                is_published=True,
                author_id=test_user.id,
                category_id=test_category.id
            )
            db_session.add(post)
        db_session.commit()
        
        # Get first page
        response = client.get('/api/posts?page=1&per_page=20')
        assert response.status_code == 200
        assert len(response.json['posts']) == 20
        assert response.json['pagination']['total'] == 25
        assert response.json['pagination']['pages'] == 2
        
        # Get second page
        response = client.get('/api/posts?page=2&per_page=20')
        assert response.status_code == 200
        assert len(response.json['posts']) == 5
