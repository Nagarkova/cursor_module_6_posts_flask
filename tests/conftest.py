import pytest
from app import create_app
from config import Config
from extensions import db
from models import User, Post, Category, Comment, Ticket, TicketComment, TicketAttachment, TicketHistory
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


@pytest.fixture
def test_agent(db_session):
    """Create a test agent user"""
    agent = User(
        username='agent1',
        email='agent@example.com',
        role='agent'
    )
    agent.set_password('agentpass123')
    db_session.add(agent)
    db_session.commit()
    return agent


@pytest.fixture
def test_admin(db_session):
    """Create a test admin user"""
    admin = User(
        username='admin1',
        email='admin@example.com',
        role='admin'
    )
    admin.set_password('adminpass123')
    db_session.add(admin)
    db_session.commit()
    return admin


@pytest.fixture
def agent_headers(client, test_agent):
    """Get authentication headers for agent"""
    response = client.post('/api/auth/login', json={
        'email': 'agent@example.com',
        'password': 'agentpass123'
    })
    token = response.json['access_token']
    return {'Authorization': f'Bearer {token}'}


@pytest.fixture
def admin_headers(client, test_admin):
    """Get authentication headers for admin"""
    response = client.post('/api/auth/login', json={
        'email': 'admin@example.com',
        'password': 'adminpass123'
    })
    token = response.json['access_token']
    return {'Authorization': f'Bearer {token}'}


@pytest.fixture
def test_ticket(db_session, test_user):
    """Create a test ticket"""
    ticket = Ticket(
        ticket_number='TKT-20240101-ABC123',
        subject='Test Ticket',
        description='This is a test ticket description',
        priority='Medium',
        category='Technical',
        status='Open',
        creator_id=test_user.id
    )
    db_session.add(ticket)
    db_session.commit()
    return ticket


@pytest.fixture
def test_ticket_assigned(db_session, test_user, test_agent):
    """Create a test ticket assigned to agent"""
    ticket = Ticket(
        ticket_number='TKT-20240101-ABC124',
        subject='Assigned Ticket',
        description='This ticket is assigned',
        priority='High',
        category='Billing',
        status='In Progress',
        creator_id=test_user.id,
        assigned_agent_id=test_agent.id
    )
    db_session.add(ticket)
    db_session.commit()
    return ticket


@pytest.fixture
def test_ticket_comment(db_session, test_user, test_ticket):
    """Create a test ticket comment"""
    comment = TicketComment(
        content='This is a test ticket comment',
        ticket_id=test_ticket.id,
        author_id=test_user.id,
        is_internal=False
    )
    db_session.add(comment)
    db_session.commit()
    return comment
