import pytest
from models import Comment


class TestComments:
    """Test comment endpoints"""
    
    def test_get_post_comments_empty(self, client, test_post):
        """Test getting comments for a post with no comments"""
        response = client.get(f'/api/posts/{test_post.id}/comments')
        assert response.status_code == 200
        assert response.json == []
    
    def test_create_comment(self, client, auth_headers, test_post):
        """Test creating a comment"""
        response = client.post(f'/api/posts/{test_post.id}/comments',
            headers=auth_headers,
            json={
                'content': 'This is a test comment'
            }
        )
        assert response.status_code == 201
        assert 'comment' in response.json
        assert response.json['comment']['content'] == 'This is a test comment'
    
    def test_create_comment_unauthorized(self, client, test_post):
        """Test creating comment without authentication"""
        response = client.post(f'/api/posts/{test_post.id}/comments',
            json={'content': 'Test comment'}
        )
        assert response.status_code == 401
    
    def test_get_post_comments(self, client, test_post, test_comment):
        """Test getting comments for a post"""
        response = client.get(f'/api/posts/{test_post.id}/comments')
        assert response.status_code == 200
        assert len(response.json) == 1
        assert response.json[0]['content'] == 'This is a test comment'
    
    def test_create_nested_comment(self, client, auth_headers, test_post, test_comment):
        """Test creating a nested comment (reply)"""
        response = client.post(f'/api/posts/{test_post.id}/comments',
            headers=auth_headers,
            json={
                'content': 'This is a reply',
                'parent_id': test_comment.id
            }
        )
        assert response.status_code == 201
        assert response.json['comment']['parent_id'] == test_comment.id
