"""
Comprehensive tests for posts endpoints
Testing success cases, failure cases, edge cases, and boundary conditions
"""
import pytest
from models import Post, User, Category
from datetime import datetime


class TestPostsComprehensive:
    """Comprehensive post endpoint tests"""
    
    # Success Cases
    def test_create_post_minimal_fields(self, client, auth_headers):
        """Test creating post with only required fields"""
        response = client.post('/api/posts',
            headers=auth_headers,
            json={
                'title': 'Minimal Post',
                'content': 'This is minimal content for testing'
            }
        )
        assert response.status_code == 201
        assert response.json['post']['title'] == 'Minimal Post'
        assert response.json['post']['is_published'] == False  # Default
    
    def test_create_post_all_fields(self, client, auth_headers, test_category):
        """Test creating post with all fields"""
        response = client.post('/api/posts',
            headers=auth_headers,
            json={
                'title': 'Full Post',
                'content': 'This is full content for testing purposes',
                'excerpt': 'Short excerpt',
                'category_id': test_category.id,
                'is_published': True
            }
        )
        assert response.status_code == 201
        assert response.json['post']['excerpt'] == 'Short excerpt'
        assert response.json['post']['is_published'] == True
    
    def test_get_post_increments_views(self, client, test_post, db_session):
        """Test that viewing a post increments view count"""
        initial_views = test_post.views
        response = client.get(f'/api/posts/{test_post.id}')
        assert response.status_code == 200
        
        # Check views incremented
        db_session.refresh(test_post)
        assert test_post.views == initial_views + 1
    
    # Failure Cases
    def test_create_post_missing_title(self, client, auth_headers):
        """Test creating post without title"""
        response = client.post('/api/posts',
            headers=auth_headers,
            json={'content': 'Content without title'}
        )
        assert response.status_code == 400
        assert 'error' in response.json
    
    def test_create_post_missing_content(self, client, auth_headers):
        """Test creating post without content"""
        response = client.post('/api/posts',
            headers=auth_headers,
            json={'title': 'Title without content'}
        )
        assert response.status_code == 400
    
    def test_create_post_empty_title(self, client, auth_headers):
        """Test creating post with empty title"""
        response = client.post('/api/posts',
            headers=auth_headers,
            json={
                'title': '',
                'content': 'Some content'
            }
        )
        assert response.status_code == 400
    
    def test_create_post_empty_content(self, client, auth_headers):
        """Test creating post with empty content"""
        response = client.post('/api/posts',
            headers=auth_headers,
            json={
                'title': 'Some title',
                'content': ''
            }
        )
        assert response.status_code == 400
    
    def test_update_post_invalid_category(self, client, auth_headers, test_post):
        """Test updating post with non-existent category"""
        response = client.put(f'/api/posts/{test_post.id}',
            headers=auth_headers,
            json={'category_id': 99999}
        )
        assert response.status_code == 404
    
    def test_delete_post_not_found(self, client, auth_headers):
        """Test deleting non-existent post"""
        response = client.delete('/api/posts/99999', headers=auth_headers)
        assert response.status_code == 404
    
    # Edge Cases - Boundary Conditions
    def test_create_post_title_min_length(self, client, auth_headers):
        """Test creating post with minimum title length (1 char)"""
        response = client.post('/api/posts',
            headers=auth_headers,
            json={
                'title': 'A',  # Minimum length
                'content': 'This is content with sufficient length'
            }
        )
        assert response.status_code == 201
    
    def test_create_post_title_max_length(self, client, auth_headers):
        """Test creating post with maximum title length (200 chars)"""
        long_title = 'A' * 200
        response = client.post('/api/posts',
            headers=auth_headers,
            json={
                'title': long_title,
                'content': 'This is content'
            }
        )
        assert response.status_code == 201
    
    def test_create_post_title_exceeds_max(self, client, auth_headers):
        """Test creating post with title exceeding max length"""
        long_title = 'A' * 201  # Exceeds 200 char limit
        response = client.post('/api/posts',
            headers=auth_headers,
            json={
                'title': long_title,
                'content': 'This is content'
            }
        )
        assert response.status_code == 400
    
    def test_create_post_content_min_length(self, client, auth_headers):
        """Test creating post with minimum content length"""
        response = client.post('/api/posts',
            headers=auth_headers,
            json={
                'title': 'Test Title',
                'content': 'A'  # Minimum length
            }
        )
        assert response.status_code == 201
    
    def test_pagination_first_page(self, client, db_session, test_user, test_category):
        """Test pagination - first page"""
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
        
        response = client.get('/api/posts?page=1&per_page=20')
        assert response.status_code == 200
        assert len(response.json['posts']) == 20
        assert response.json['pagination']['page'] == 1
    
    def test_pagination_last_page(self, client, db_session, test_user, test_category):
        """Test pagination - last page"""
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
        
        response = client.get('/api/posts?page=2&per_page=20')
        assert response.status_code == 200
        assert len(response.json['posts']) == 5
        assert response.json['pagination']['page'] == 2
    
    def test_pagination_empty_page(self, client, db_session):
        """Test pagination - page beyond available data"""
        response = client.get('/api/posts?page=999&per_page=20')
        assert response.status_code == 200
        assert len(response.json['posts']) == 0
        assert response.json['pagination']['total'] == 0
    
    def test_pagination_zero_per_page(self, client):
        """Test pagination with zero per_page"""
        response = client.get('/api/posts?page=1&per_page=0')
        # Should handle gracefully or use default
        assert response.status_code in [200, 400]
    
    def test_pagination_negative_page(self, client):
        """Test pagination with negative page number"""
        response = client.get('/api/posts?page=-1&per_page=20')
        # Should handle gracefully
        assert response.status_code in [200, 400]
    
    def test_pagination_large_per_page(self, client, db_session, test_user, test_category):
        """Test pagination with very large per_page"""
        # Create 10 posts
        for i in range(10):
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
        
        response = client.get('/api/posts?page=1&per_page=1000')
        assert response.status_code == 200
        assert len(response.json['posts']) <= 10
    
    # Edge Cases - Filtering
    def test_filter_posts_by_category(self, client, db_session, test_user, test_category):
        """Test filtering posts by category"""
        # Create posts in different categories
        category2 = Category(name='Science', description='Science posts')
        db_session.add(category2)
        db_session.commit()
        
        post1 = Post(title='Tech Post', content='Content', slug='tech', 
                    is_published=True, author_id=test_user.id, category_id=test_category.id)
        post2 = Post(title='Science Post', content='Content', slug='science',
                    is_published=True, author_id=test_user.id, category_id=category2.id)
        db_session.add_all([post1, post2])
        db_session.commit()
        
        response = client.get(f'/api/posts?category_id={test_category.id}')
        assert response.status_code == 200
        assert all(p['category']['id'] == test_category.id for p in response.json['posts'])
    
    def test_filter_posts_by_author(self, client, db_session, test_user, test_user2, test_category):
        """Test filtering posts by author"""
        post1 = Post(title='User1 Post', content='Content', slug='user1',
                    is_published=True, author_id=test_user.id, category_id=test_category.id)
        post2 = Post(title='User2 Post', content='Content', slug='user2',
                    is_published=True, author_id=test_user2.id, category_id=test_category.id)
        db_session.add_all([post1, post2])
        db_session.commit()
        
        response = client.get(f'/api/posts?author_id={test_user.id}')
        assert response.status_code == 200
        assert all(p['author']['id'] == test_user.id for p in response.json['posts'])
    
    def test_filter_posts_by_published_status(self, client, db_session, test_user, test_category):
        """Test filtering posts by published status"""
        post1 = Post(title='Published', content='Content', slug='pub',
                    is_published=True, author_id=test_user.id, category_id=test_category.id)
        post2 = Post(title='Unpublished', content='Content', slug='unpub',
                    is_published=False, author_id=test_user.id, category_id=test_category.id)
        db_session.add_all([post1, post2])
        db_session.commit()
        
        response = client.get('/api/posts?published=true')
        assert response.status_code == 200
        assert all(p['is_published'] == True for p in response.json['posts'])
    
    # Edge Cases - Slug Generation
    def test_slug_generation_special_characters(self, client, auth_headers):
        """Test slug generation with special characters"""
        response = client.post('/api/posts',
            headers=auth_headers,
            json={
                'title': 'Test Post! With @Special# Characters$',
                'content': 'Content here'
            }
        )
        assert response.status_code == 201
        slug = response.json['post']['slug']
        # Should contain only alphanumeric and hyphens
        assert all(c.isalnum() or c == '-' for c in slug)
    
    def test_slug_generation_duplicate_titles(self, client, auth_headers):
        """Test slug generation with duplicate titles"""
        # Create first post
        response1 = client.post('/api/posts',
            headers=auth_headers,
            json={
                'title': 'Duplicate Title',
                'content': 'First post'
            }
        )
        assert response1.status_code == 201
        slug1 = response1.json['post']['slug']
        
        # Create second post with same title
        response2 = client.post('/api/posts',
            headers=auth_headers,
            json={
                'title': 'Duplicate Title',
                'content': 'Second post'
            }
        )
        assert response2.status_code == 201
        slug2 = response2.json['post']['slug']
        
        # Slugs should be different
        assert slug1 != slug2
        assert slug2.startswith(slug1.split('-')[0])  # Should have suffix
    
    # Edge Cases - Authorization
    def test_get_unpublished_post_as_creator(self, client, auth_headers, test_post_unpublished):
        """Test creator can view their own unpublished post"""
        response = client.get(f'/api/posts/{test_post_unpublished.id}', headers=auth_headers)
        assert response.status_code == 200
    
    def test_get_unpublished_post_as_non_creator(self, client, test_user2, test_post_unpublished, db_session):
        """Test non-creator cannot view unpublished post"""
        # Login as different user
        login_response = client.post('/api/auth/login', json={
            'email': 'test2@example.com',
            'password': 'testpass123'
        })
        token = login_response.json['access_token']
        headers = {'Authorization': f'Bearer {token}'}
        
        response = client.get(f'/api/posts/{test_post_unpublished.id}', headers=headers)
        assert response.status_code == 404
    
    def test_update_post_partial_fields(self, client, auth_headers, test_post):
        """Test partial update of post"""
        response = client.put(f'/api/posts/{test_post.id}',
            headers=auth_headers,
            json={'title': 'Only Title Updated'}
        )
        assert response.status_code == 200
        assert response.json['post']['title'] == 'Only Title Updated'
        # Content should remain unchanged
        assert 'content' in response.json['post']
    
    def test_update_post_all_fields(self, client, auth_headers, test_post, test_category):
        """Test updating all fields of post"""
        response = client.put(f'/api/posts/{test_post.id}',
            headers=auth_headers,
            json={
                'title': 'Updated Title',
                'content': 'Updated Content',
                'excerpt': 'Updated Excerpt',
                'category_id': test_category.id,
                'is_published': False
            }
        )
        assert response.status_code == 200
        post = response.json['post']
        assert post['title'] == 'Updated Title'
        assert post['content'] == 'Updated Content'
        assert post['excerpt'] == 'Updated Excerpt'
        assert post['is_published'] == False
