import pytest
from app import create_app
from config import Config
from extensions import db
from models import User, Post, Category, Comment
from utils.cache import cache_manager
import os

class TestConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///test_blog.db'
    WTF_CSRF_ENABLED = False
    REDIS_URL = os.environ.get('REDIS_URL') or 'redis://localhost:6379/1'


@pytest.fixture(scope='function')
def app():
    """Create application for testing"""
    app = create_app(TestConfig)
    
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()
        # Clear cache
        if cache_manager.is_available():
            cache_manager.clear_all()


@pytest.fixture(scope='function')
def client(app):
    """Create test client"""
    return app.test_client()


@pytest.fixture(scope='function')
def db_session(app):
    """Create database session"""
    with app.app_context():
        yield db.session


@pytest.fixture
def test_user(db_session):
    """Create a test user"""
    user = User(
        username='testuser',
        email='test@example.com'
    )
    user.set_password('testpass123')
    db_session.add(user)
    db_session.commit()
    return user


@pytest.fixture
def test_user2(db_session):
    """Create a second test user"""
    user = User(
        username='testuser2',
        email='test2@example.com'
    )
    user.set_password('testpass123')
    db_session.add(user)
    db_session.commit()
    return user


@pytest.fixture
def auth_headers(client, test_user):
    """Get authentication headers for test user"""
    response = client.post('/api/auth/login', json={
        'email': 'test@example.com',
        'password': 'testpass123'
    })
    token = response.json['access_token']
    return {'Authorization': f'Bearer {token}'}


@pytest.fixture
def test_category(db_session):
    """Create a test category"""
    category = Category(
        name='Technology',
        description='Tech related posts'
    )
    db_session.add(category)
    db_session.commit()
    return category


@pytest.fixture
def test_post(db_session, test_user, test_category):
    """Create a test post"""
    post = Post(
        title='Test Post',
        content='This is a test post content',
        slug='test-post',
        excerpt='Test excerpt',
        is_published=True,
        author_id=test_user.id,
        category_id=test_category.id
    )
    db_session.add(post)
    db_session.commit()
    return post


@pytest.fixture
def test_post_unpublished(db_session, test_user):
    """Create an unpublished test post"""
    post = Post(
        title='Unpublished Post',
        content='This is an unpublished post',
        slug='unpublished-post',
        is_published=False,
        author_id=test_user.id
    )
    db_session.add(post)
    db_session.commit()
    return post


@pytest.fixture
def test_comment(db_session, test_user, test_post):
    """Create a test comment"""
    comment = Comment(
        content='This is a test comment',
        author_id=test_user.id,
        post_id=test_post.id,
        is_approved=True
    )
    db_session.add(comment)
    db_session.commit()
    return comment
