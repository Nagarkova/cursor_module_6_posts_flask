from flask import Blueprint, request, jsonify, send_file
from flask_jwt_extended import jwt_required, get_jwt_identity
from marshmallow import ValidationError
from sqlalchemy import or_, func, case
from extensions import db
from models import Ticket, TicketComment, TicketAttachment, TicketHistory, User
from schemas import (
    ticket_schema, tickets_schema, ticket_create_schema, ticket_update_schema,
    ticket_status_update_schema, ticket_priority_update_schema, ticket_assign_schema,
    ticket_comment_schema, ticket_comments_schema, ticket_comment_create_schema,
    ticket_attachment_schema, ticket_histories_schema
)
from utils.security import sanitize_user_input, sanitize_html, sanitize_filename
from datetime import datetime
import os
import uuid
from werkzeug.utils import secure_filename

tickets_bp = Blueprint('tickets', __name__)

# Configuration
UPLOAD_FOLDER = 'uploads/tickets'
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB
ALLOWED_EXTENSIONS = {'jpg', 'jpeg', 'png', 'gif', 'pdf', 'doc', 'docx', 'txt'}
MAX_ATTACHMENTS_PER_TICKET = 5

# Ensure upload directory exists
os.makedirs(UPLOAD_FOLDER, exist_ok=True)


def allowed_file(filename):
    """Check if file extension is allowed"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def generate_ticket_number():
    """Generate unique ticket number"""
    timestamp = datetime.now().strftime('%Y%m%d')
    random_part = str(uuid.uuid4().hex[:6]).upper()
    return f'TKT-{timestamp}-{random_part}'


def can_access_ticket(user, ticket):
    """Check if user can access ticket"""
    if user.is_admin():
        return True
    if user.is_agent():
        return True
    return ticket.creator_id == user.id


def add_ticket_history(ticket_id, user_id, action, old_value=None, new_value=None, notes=None):
    """Add entry to ticket history"""
    history = TicketHistory(
        ticket_id=ticket_id,
        changed_by_id=user_id,
        action=action,
        old_value=str(old_value) if old_value else None,
        new_value=str(new_value) if new_value else None,
        notes=notes
    )
    db.session.add(history)


# FR-001: Create Support Ticket
@tickets_bp.route('', methods=['POST'])
@jwt_required()
def create_ticket():
    """
    Create a new support ticket
    ---
    tags:
      - Tickets
    security:
      - Bearer: []
    parameters:
      - in: body
        name: body
        schema:
          type: object
          required:
            - subject
            - description
          properties:
            subject:
              type: string
            description:
              type: string
            priority:
              type: string
              enum: [Low, Medium, High, Critical]
            category:
              type: string
              enum: [Technical, Billing, Account, Feature Request, Bug Report, Other]
    responses:
      201:
        description: Ticket created successfully
      400:
        description: Validation error
    """
    try:
        # Sanitize user input to prevent XSS
        raw_data = request.json or {}
        sanitized_data = sanitize_user_input(raw_data, fields=['subject', 'description'])
        # Sanitize HTML content
        if 'description' in sanitized_data:
            sanitized_data['description'] = sanitize_html(sanitized_data['description'])
        
        data = ticket_create_schema.load(sanitized_data)
    except ValidationError as err:
        return jsonify({'error': 'Validation error', 'messages': err.messages}), 400
    
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    ticket = Ticket(
        ticket_number=generate_ticket_number(),
        subject=data['subject'],
        description=data['description'],
        priority=data.get('priority', 'Medium'),
        category=data.get('category'),
        creator_id=user_id,
        status='Open'
    )
    
    try:
        db.session.add(ticket)
        db.session.flush()  # Get ticket ID
        
        # Add creation history
        add_ticket_history(ticket.id, user_id, 'ticket_created', notes='Ticket created')
        
        db.session.commit()
        return jsonify({
            'message': 'Ticket created successfully',
            'ticket': ticket_schema.dump(ticket)
        }), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': 'Failed to create ticket', 'message': str(e)}), 400


# FR-002: View Tickets
@tickets_bp.route('', methods=['GET'])
@jwt_required()
def get_tickets():
    """
    Get all tickets with filtering and pagination
    ---
    tags:
      - Tickets
    security:
      - Bearer: []
    parameters:
      - in: query
        name: status
        type: string
      - in: query
        name: priority
        type: string
      - in: query
        name: category
        type: string
      - in: query
        name: assigned_agent_id
        type: integer
      - in: query
        name: page
        type: integer
        default: 1
      - in: query
        name: per_page
        type: integer
        default: 20
    responses:
      200:
        description: List of tickets
    """
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    status = request.args.get('status')
    priority = request.args.get('priority')
    category = request.args.get('category')
    assigned_agent_id = request.args.get('assigned_agent_id', type=int)
    
    # Build query
    if user.is_agent() or user.is_admin():
        # Agents and admins can see all tickets
        query = Ticket.query
    else:
        # Regular users can only see their own tickets
        query = Ticket.query.filter_by(creator_id=user_id)
    
    # Apply filters
    if status:
        query = query.filter_by(status=status)
    if priority:
        query = query.filter_by(priority=priority)
    if category:
        query = query.filter_by(category=category)
    if assigned_agent_id:
        query = query.filter_by(assigned_agent_id=assigned_agent_id)
    
    # Order by priority and created_at
    priority_order = case(
        (Ticket.priority == 'Critical', 4),
        (Ticket.priority == 'High', 3),
        (Ticket.priority == 'Medium', 2),
        (Ticket.priority == 'Low', 1),
        else_=0
    )
    query = query.order_by(priority_order.desc(), Ticket.created_at.desc())
    
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    
    return jsonify({
        'tickets': tickets_schema.dump(pagination.items),
        'pagination': {
            'page': page,
            'per_page': per_page,
            'total': pagination.total,
            'pages': pagination.pages
        }
    }), 200


@tickets_bp.route('/<int:ticket_id>', methods=['GET'])
@jwt_required()
def get_ticket(ticket_id):
    """
    Get a single ticket by ID
    ---
    tags:
      - Tickets
    security:
      - Bearer: []
    parameters:
      - in: path
        name: ticket_id
        type: integer
        required: true
    responses:
      200:
        description: Ticket details
      403:
        description: Not authorized
      404:
        description: Ticket not found
    """
    ticket = Ticket.query.get_or_404(ticket_id)
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    # Check authorization
    if not can_access_ticket(user, ticket):
        return jsonify({'error': 'Not authorized to view this ticket'}), 403
    
    return jsonify(ticket_schema.dump(ticket)), 200


@tickets_bp.route('/<int:ticket_id>', methods=['PUT'])
@jwt_required()
def update_ticket(ticket_id):
    """
    Update ticket details
    ---
    tags:
      - Tickets
    security:
      - Bearer: []
    """
    ticket = Ticket.query.get_or_404(ticket_id)
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    # Check authorization
    if not can_access_ticket(user, ticket):
        return jsonify({'error': 'Not authorized to update this ticket'}), 403
    
    try:
        data = ticket_update_schema.load(request.json, partial=True)
    except ValidationError as err:
        return jsonify({'error': 'Validation error', 'messages': err.messages}), 400
    
    # Update fields
    for key, value in data.items():
        if value is not None:
            old_value = getattr(ticket, key)
            setattr(ticket, key, value)
            if old_value != value:
                add_ticket_history(ticket.id, user_id, f'{key}_updated', old_value, value)
    
    ticket.updated_at = datetime.utcnow()
    
    try:
        db.session.commit()
        return jsonify({
            'message': 'Ticket updated successfully',
            'ticket': ticket_schema.dump(ticket)
        }), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': 'Failed to update ticket', 'message': str(e)}), 400


# FR-003: Update Ticket Status
@tickets_bp.route('/<int:ticket_id>/status', methods=['PATCH'])
@jwt_required()
def update_ticket_status(ticket_id):
    """
    Update ticket status
    ---
    tags:
      - Tickets
    security:
      - Bearer: []
    """
    ticket = Ticket.query.get_or_404(ticket_id)
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    # Check authorization - only creator or agent can update status
    if not (ticket.creator_id == user_id or user.is_agent()):
        return jsonify({'error': 'Not authorized to update ticket status'}), 403
    
    try:
        data = ticket_status_update_schema.load(request.json)
    except ValidationError as err:
        return jsonify({'error': 'Validation error', 'messages': err.messages}), 400
    
    # Validate status transition
    valid_transitions = {
        'Open': ['In Progress', 'Cancelled'],
        'In Progress': ['Resolved', 'Open'],
        'Resolved': ['Closed'],
        'Closed': [],
        'Cancelled': []
    }
    
    if ticket.status != data['status']:
        if data['status'] not in valid_transitions.get(ticket.status, []):
            return jsonify({
                'error': 'Invalid status transition',
                'message': f'Cannot change status from {ticket.status} to {data["status"]}'
            }), 400
        
        old_status = ticket.status
        ticket.status = data['status']
        
        # Set resolved_at if status is Resolved or Closed
        if data['status'] in ['Resolved', 'Closed'] and not ticket.resolved_at:
            ticket.resolved_at = datetime.utcnow()
        
        # Add history
        add_ticket_history(ticket.id, user_id, 'status_changed', old_status, data['status'], data.get('notes'))
        
        ticket.updated_at = datetime.utcnow()
    
    try:
        db.session.commit()
        return jsonify({
            'message': 'Ticket status updated successfully',
            'ticket': ticket_schema.dump(ticket)
        }), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': 'Failed to update ticket status', 'message': str(e)}), 400


# FR-006: Set Ticket Priority
@tickets_bp.route('/<int:ticket_id>/priority', methods=['PATCH'])
@jwt_required()
def update_ticket_priority(ticket_id):
    """
    Update ticket priority (agents only)
    ---
    tags:
      - Tickets
    security:
      - Bearer: []
    """
    ticket = Ticket.query.get_or_404(ticket_id)
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    # Only agents can change priority
    if not user.is_agent():
        return jsonify({'error': 'Only agents can change ticket priority'}), 403
    
    try:
        data = ticket_priority_update_schema.load(request.json)
    except ValidationError as err:
        return jsonify({'error': 'Validation error', 'messages': err.messages}), 400
    
    if ticket.priority != data['priority']:
        old_priority = ticket.priority
        ticket.priority = data['priority']
        add_ticket_history(ticket.id, user_id, 'priority_changed', old_priority, data['priority'], data.get('notes'))
        ticket.updated_at = datetime.utcnow()
    
    try:
        db.session.commit()
        return jsonify({
            'message': 'Ticket priority updated successfully',
            'ticket': ticket_schema.dump(ticket)
        }), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': 'Failed to update ticket priority', 'message': str(e)}), 400


# FR-004: Assign Tickets
@tickets_bp.route('/<int:ticket_id>/assign', methods=['PATCH'])
@jwt_required()
def assign_ticket(ticket_id):
    """
    Assign ticket to an agent
    ---
    tags:
      - Tickets
    security:
      - Bearer: []
    """
    ticket = Ticket.query.get_or_404(ticket_id)
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    # Only agents can assign tickets
    if not user.is_agent():
        return jsonify({'error': 'Only agents can assign tickets'}), 403
    
    try:
        data = ticket_assign_schema.load(request.json)
    except ValidationError as err:
        return jsonify({'error': 'Validation error', 'messages': err.messages}), 400
    
    # Verify assigned user is an agent
    assigned_user = User.query.get(data['assigned_agent_id'])
    if not assigned_user or not assigned_user.is_agent():
        return jsonify({'error': 'Can only assign tickets to agents'}), 400
    
    old_agent_id = ticket.assigned_agent_id
    ticket.assigned_agent_id = data['assigned_agent_id']
    
    # Set first_response_at if this is the first assignment
    if not ticket.first_response_at:
        ticket.first_response_at = datetime.utcnow()
    
    # Add history
    old_agent_name = assigned_user.username if old_agent_id else 'Unassigned'
    new_agent_name = assigned_user.username
    add_ticket_history(ticket.id, user_id, 'ticket_assigned', old_agent_name, new_agent_name, data.get('notes'))
    
    ticket.updated_at = datetime.utcnow()
    
    try:
        db.session.commit()
        return jsonify({
            'message': 'Ticket assigned successfully',
            'ticket': ticket_schema.dump(ticket)
        }), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': 'Failed to assign ticket', 'message': str(e)}), 400


# FR-005: Add Comments
@tickets_bp.route('/<int:ticket_id>/comments', methods=['POST'])
@jwt_required()
def add_comment(ticket_id):
    """
    Add a comment to a ticket
    ---
    tags:
      - Tickets
    security:
      - Bearer: []
    """
    ticket = Ticket.query.get_or_404(ticket_id)
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    # Check authorization
    if not can_access_ticket(user, ticket):
        return jsonify({'error': 'Not authorized to comment on this ticket'}), 403
    
    try:
        # Sanitize user input
        raw_data = request.json or {}
        sanitized_data = sanitize_user_input(raw_data, fields=['content'])
        # Sanitize HTML content
        if 'content' in sanitized_data:
            sanitized_data['content'] = sanitize_html(sanitized_data['content'])
        
        data = ticket_comment_create_schema.load(sanitized_data)
    except ValidationError as err:
        return jsonify({'error': 'Validation error', 'messages': err.messages}), 400
    
    # Only agents can create internal comments
    if data.get('is_internal') and not user.is_agent():
        return jsonify({'error': 'Only agents can create internal comments'}), 403
    
    comment = TicketComment(
        ticket_id=ticket_id,
        author_id=user_id,
        content=data['content'],
        is_internal=data.get('is_internal', False)
    )
    
    # Set first_response_at if this is the first agent comment
    if user.is_agent() and not ticket.first_response_at:
        ticket.first_response_at = datetime.utcnow()
    
    ticket.updated_at = datetime.utcnow()
    
    try:
        db.session.add(comment)
        add_ticket_history(ticket.id, user_id, 'comment_added', notes=f'Comment added: {data["content"][:50]}...')
        db.session.commit()
        return jsonify({
            'message': 'Comment added successfully',
            'comment': ticket_comment_schema.dump(comment)
        }), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': 'Failed to add comment', 'message': str(e)}), 400


@tickets_bp.route('/<int:ticket_id>/comments', methods=['GET'])
@jwt_required()
def get_ticket_comments(ticket_id):
    """
    Get all comments for a ticket
    ---
    tags:
      - Tickets
    security:
      - Bearer: []
    """
    ticket = Ticket.query.get_or_404(ticket_id)
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    # Check authorization
    if not can_access_ticket(user, ticket):
        return jsonify({'error': 'Not authorized to view this ticket'}), 403
    
    # Filter out internal comments for non-agents
    if user.is_agent():
        comments = TicketComment.query.filter_by(ticket_id=ticket_id).all()
    else:
        comments = TicketComment.query.filter_by(ticket_id=ticket_id, is_internal=False).all()
    
    return jsonify(ticket_comments_schema.dump(comments)), 200


# FR-009: Ticket History
@tickets_bp.route('/<int:ticket_id>/history', methods=['GET'])
@jwt_required()
def get_ticket_history(ticket_id):
    """
    Get ticket history
    ---
    tags:
      - Tickets
    security:
      - Bearer: []
    """
    ticket = Ticket.query.get_or_404(ticket_id)
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    # Check authorization
    if not can_access_ticket(user, ticket):
        return jsonify({'error': 'Not authorized to view this ticket'}), 403
    
    history = TicketHistory.query.filter_by(ticket_id=ticket_id).all()
    return jsonify(ticket_histories_schema.dump(history)), 200


# FR-010: File Attachments
@tickets_bp.route('/<int:ticket_id>/attachments', methods=['POST'])
@jwt_required()
def upload_attachment(ticket_id):
    """
    Upload file attachment to ticket
    ---
    tags:
      - Tickets
    security:
      - Bearer: []
    """
    ticket = Ticket.query.get_or_404(ticket_id)
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    # Check authorization
    if not can_access_ticket(user, ticket):
        return jsonify({'error': 'Not authorized to upload attachments to this ticket'}), 403
    
    # Check attachment limit
    attachment_count = TicketAttachment.query.filter_by(ticket_id=ticket_id).count()
    if attachment_count >= MAX_ATTACHMENTS_PER_TICKET:
        return jsonify({
            'error': 'Attachment limit reached',
            'message': f'Maximum {MAX_ATTACHMENTS_PER_TICKET} attachments per ticket'
        }), 400
    
    if 'file' not in request.files:
        return jsonify({'error': 'No file provided'}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    
    if not allowed_file(file.filename):
        return jsonify({
            'error': 'Invalid file type',
            'message': f'Allowed types: {", ".join(ALLOWED_EXTENSIONS)}'
        }), 400
    
    # Check file size
    file.seek(0, os.SEEK_END)
    file_size = file.tell()
    file.seek(0)
    
    if file_size > MAX_FILE_SIZE:
        return jsonify({
            'error': 'File too large',
            'message': f'Maximum file size is {MAX_FILE_SIZE / (1024*1024)}MB'
        }), 400
    
    # Sanitize and save file
    filename = secure_filename(file.filename)
    filename = sanitize_filename(filename)  # Additional sanitization
    unique_filename = f"{uuid.uuid4()}_{filename}"
    file_path = os.path.join(UPLOAD_FOLDER, unique_filename)
    file.save(file_path)
    
    attachment = TicketAttachment(
        ticket_id=ticket_id,
        uploaded_by_id=user_id,
        filename=filename,
        file_path=file_path,
        file_size=file_size,
        file_type=filename.rsplit('.', 1)[1].lower()
    )
    
    try:
        db.session.add(attachment)
        add_ticket_history(ticket.id, user_id, 'attachment_uploaded', notes=f'File: {filename}')
        db.session.commit()
        return jsonify({
            'message': 'Attachment uploaded successfully',
            'attachment': ticket_attachment_schema.dump(attachment)
        }), 201
    except Exception as e:
        db.session.rollback()
        # Delete file if database save fails
        if os.path.exists(file_path):
            os.remove(file_path)
        return jsonify({'error': 'Failed to upload attachment', 'message': str(e)}), 400


@tickets_bp.route('/<int:ticket_id>/attachments', methods=['GET'])
@jwt_required()
def get_ticket_attachments(ticket_id):
    """
    Get all attachments for a ticket
    ---
    tags:
      - Tickets
    security:
      - Bearer: []
    """
    ticket = Ticket.query.get_or_404(ticket_id)
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    # Check authorization
    if not can_access_ticket(user, ticket):
        return jsonify({'error': 'Not authorized to view this ticket'}), 403
    
    attachments = TicketAttachment.query.filter_by(ticket_id=ticket_id).all()
    return jsonify(ticket_attachments_schema.dump(attachments)), 200


@tickets_bp.route('/<int:ticket_id>/attachments/<int:attachment_id>', methods=['GET'])
@jwt_required()
def download_attachment(ticket_id, attachment_id):
    """
    Download ticket attachment
    ---
    tags:
      - Tickets
    security:
      - Bearer: []
    """
    ticket = Ticket.query.get_or_404(ticket_id)
    attachment = TicketAttachment.query.get_or_404(attachment_id)
    
    # Verify attachment belongs to ticket
    if attachment.ticket_id != ticket_id:
        return jsonify({'error': 'Attachment not found'}), 404
    
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    # Check authorization
    if not can_access_ticket(user, ticket):
        return jsonify({'error': 'Not authorized to download this attachment'}), 403
    
    if not os.path.exists(attachment.file_path):
        return jsonify({'error': 'File not found'}), 404
    
    return send_file(attachment.file_path, as_attachment=True, download_name=attachment.filename)


# FR-008: Search Tickets
@tickets_bp.route('/search', methods=['GET'])
@jwt_required()
def search_tickets():
    """
    Search tickets by keyword
    ---
    tags:
      - Tickets
    security:
      - Bearer: []
    """
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    query_keyword = request.args.get('q', '').strip()
    status = request.args.get('status')
    priority = request.args.get('priority')
    category = request.args.get('category')
    assigned_agent_id = request.args.get('assigned_agent_id', type=int)
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    
    # Build base query
    if user.is_agent() or user.is_admin():
        query = Ticket.query
    else:
        query = Ticket.query.filter_by(creator_id=user_id)
    
    # Search by keyword
    if query_keyword:
        search_pattern = f'%{query_keyword}%'
        query = query.filter(
            or_(
                Ticket.subject.ilike(search_pattern),
                Ticket.description.ilike(search_pattern),
                Ticket.ticket_number.ilike(search_pattern)
            )
        )
    
    # Apply filters
    if status:
        query = query.filter_by(status=status)
    if priority:
        query = query.filter_by(priority=priority)
    if category:
        query = query.filter_by(category=category)
    if assigned_agent_id:
        query = query.filter_by(assigned_agent_id=assigned_agent_id)
    
    # Order by priority and created_at
    priority_order = case(
        (Ticket.priority == 'Critical', 4),
        (Ticket.priority == 'High', 3),
        (Ticket.priority == 'Medium', 2),
        (Ticket.priority == 'Low', 1),
        else_=0
    )
    query = query.order_by(priority_order.desc(), Ticket.created_at.desc())
    
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    
    return jsonify({
        'tickets': tickets_schema.dump(pagination.items),
        'pagination': {
            'page': page,
            'per_page': per_page,
            'total': pagination.total,
            'pages': pagination.pages
        },
        'search_params': {
            'q': query_keyword,
            'status': status,
            'priority': priority,
            'category': category
        }
    }), 200


# FR-012: Ticket Statistics
@tickets_bp.route('/stats', methods=['GET'])
@jwt_required()
def get_ticket_stats():
    """
    Get ticket statistics (agents only)
    ---
    tags:
      - Tickets
    security:
      - Bearer: []
    """
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    # Only agents can view statistics
    if not user.is_agent():
        return jsonify({'error': 'Only agents can view statistics'}), 403
    
    # Count by status
    status_counts = db.session.query(
        Ticket.status,
        func.count(Ticket.id).label('count')
    ).group_by(Ticket.status).all()
    
    # Count by priority
    priority_counts = db.session.query(
        Ticket.priority,
        func.count(Ticket.id).label('count')
    ).group_by(Ticket.priority).all()
    
    # Count by category
    category_counts = db.session.query(
        Ticket.category,
        func.count(Ticket.id).label('count')
    ).filter(Ticket.category.isnot(None)).group_by(Ticket.category).all()
    
    # Average resolution time
    resolved_tickets = Ticket.query.filter(
        Ticket.resolved_at.isnot(None),
        Ticket.created_at.isnot(None)
    ).all()
    
    avg_resolution_time = None
    if resolved_tickets:
        total_seconds = sum([
            (ticket.resolved_at - ticket.created_at).total_seconds()
            for ticket in resolved_tickets
        ])
        avg_seconds = total_seconds / len(resolved_tickets)
        avg_resolution_time = avg_seconds / 3600  # Convert to hours
    
    return jsonify({
        'status_counts': {status: count for status, count in status_counts},
        'priority_counts': {priority: count for priority, count in priority_counts},
        'category_counts': {category: count for category, count in category_counts},
        'total_tickets': Ticket.query.count(),
        'average_resolution_time_hours': avg_resolution_time
    }), 200
