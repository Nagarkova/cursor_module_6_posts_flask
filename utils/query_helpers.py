"""
Query helpers to prevent N+1 queries using eager loading
"""
from sqlalchemy.orm import joinedload, selectinload
from extensions import db


def get_posts_with_author_and_category(query=None):
    """
    Get posts with author and category eagerly loaded to prevent N+1 queries
    
    Args:
        query: Optional base query (defaults to Post.query)
    
    Returns:
        Query with eager loading configured
    """
    from models import Post
    
    if query is None:
        query = Post.query
    
    return query.options(
        joinedload(Post.author),
        joinedload(Post.category)
    )


def get_posts_with_comments(query=None):
    """
    Get posts with comments eagerly loaded
    
    Args:
        query: Optional base query
    
    Returns:
        Query with eager loading configured
    """
    from models import Post
    
    if query is None:
        query = Post.query
    
    return query.options(
        joinedload(Post.author),
        joinedload(Post.category),
        selectinload(Post.comments).joinedload('author')
    )


def get_tickets_with_relations(query=None):
    """
    Get tickets with creator, assigned agent, comments, and attachments eagerly loaded
    
    Args:
        query: Optional base query (defaults to Ticket.query)
    
    Returns:
        Query with eager loading configured
    """
    from models import Ticket
    
    if query is None:
        query = Ticket.query
    
    return query.options(
        joinedload(Ticket.creator),
        joinedload(Ticket.assigned_agent),
        selectinload(Ticket.comments).joinedload('author'),
        selectinload(Ticket.attachments).joinedload('uploaded_by')
    )


def get_ticket_with_full_details(ticket_id):
    """
    Get a single ticket with all relations eagerly loaded
    
    Args:
        ticket_id: Ticket ID
    
    Returns:
        Ticket object with all relations loaded
    """
    from models import Ticket
    
    return Ticket.query.options(
        joinedload(Ticket.creator),
        joinedload(Ticket.assigned_agent),
        selectinload(Ticket.comments).joinedload('author'),
        selectinload(Ticket.attachments).joinedload('uploaded_by'),
        selectinload(Ticket.history).joinedload('changed_by')
    ).get(ticket_id)


def get_comments_with_author(query=None):
    """
    Get comments with author eagerly loaded
    
    Args:
        query: Optional base query
    
    Returns:
        Query with eager loading configured
    """
    from models import Comment
    
    if query is None:
        query = Comment.query
    
    return query.options(
        joinedload(Comment.author),
        joinedload(Comment.post)
    )


def get_ticket_comments_with_author(ticket_id, include_internal=False):
    """
    Get ticket comments with author eagerly loaded
    
    Args:
        ticket_id: Ticket ID
        include_internal: Whether to include internal comments
    
    Returns:
        List of comments with authors loaded
    """
    from models import TicketComment
    
    query = TicketComment.query.filter_by(ticket_id=ticket_id)
    
    if not include_internal:
        query = query.filter_by(is_internal=False)
    
    return query.options(
        joinedload(TicketComment.author)
    ).all()
