from marshmallow import Schema, fields, validate, validates, ValidationError
from marshmallow_sqlalchemy import SQLAlchemyAutoSchema
from models import User, Post, Comment, Category, Ticket, TicketComment, TicketAttachment, TicketHistory
from extensions import ma
import re

class UserSchema(SQLAlchemyAutoSchema):
    class Meta:
        model = User
        load_instance = True
        exclude = ('password_hash',)
    
    username = fields.Str(required=True, validate=validate.Length(min=3, max=80))
    email = fields.Email(required=True)
    created_at = fields.DateTime(dump_only=True)
    updated_at = fields.DateTime(dump_only=True)
    posts = fields.Nested('PostSchema', many=True, dump_only=True, exclude=('author',))
    comments = fields.Nested('CommentSchema', many=True, dump_only=True, exclude=('author',))


class UserRegisterSchema(Schema):
    username = fields.Str(required=True, validate=validate.Length(min=3, max=80))
    email = fields.Email(required=True)
    password = fields.Str(required=True, validate=validate.Length(min=6), load_only=True)
    
    @validates('username')
    def validate_username(self, value):
        if not value.isalnum():
            raise ValidationError('Username must contain only alphanumeric characters.')


class UserLoginSchema(Schema):
    email = fields.Email(required=True)
    password = fields.Str(required=True, load_only=True)


class CategorySchema(SQLAlchemyAutoSchema):
    class Meta:
        model = Category
        load_instance = True
    
    name = fields.Str(required=True, validate=validate.Length(min=1, max=100))
    created_at = fields.DateTime(dump_only=True)
    posts = fields.Nested('PostSchema', many=True, dump_only=True, exclude=('category',))


class PostSchema(SQLAlchemyAutoSchema):
    class Meta:
        model = Post
        load_instance = True
        include_fk = True
    
    title = fields.Str(required=True, validate=validate.Length(min=1, max=200))
    content = fields.Str(required=True, validate=validate.Length(min=1))
    slug = fields.Str(dump_only=True)
    excerpt = fields.Str(allow_none=True)
    author = fields.Nested(UserSchema, dump_only=True, exclude=('posts', 'comments'))
    category = fields.Nested(CategorySchema, dump_only=True, exclude=('posts',))
    comments = fields.Nested('CommentSchema', many=True, dump_only=True, exclude=('post',))
    created_at = fields.DateTime(dump_only=True)
    updated_at = fields.DateTime(dump_only=True)
    views = fields.Int(dump_only=True)


class PostCreateSchema(Schema):
    title = fields.Str(required=True, validate=validate.Length(min=1, max=200))
    content = fields.Str(required=True, validate=validate.Length(min=1))
    excerpt = fields.Str(allow_none=True)
    category_id = fields.Int(allow_none=True)
    is_published = fields.Bool(missing=False)


class PostUpdateSchema(Schema):
    title = fields.Str(validate=validate.Length(min=1, max=200))
    content = fields.Str(validate=validate.Length(min=1))
    excerpt = fields.Str(allow_none=True)
    category_id = fields.Int(allow_none=True)
    is_published = fields.Bool()


class CommentSchema(SQLAlchemyAutoSchema):
    class Meta:
        model = Comment
        load_instance = True
        include_fk = True
    
    content = fields.Str(required=True, validate=validate.Length(min=1))
    author = fields.Nested(UserSchema, dump_only=True, exclude=('posts', 'comments'))
    post = fields.Nested(PostSchema, dump_only=True, exclude=('comments', 'author'))
    parent_id = fields.Int(allow_none=True)
    replies = fields.Nested('CommentSchema', many=True, dump_only=True, exclude=('replies', 'post'))
    created_at = fields.DateTime(dump_only=True)
    updated_at = fields.DateTime(dump_only=True)
    is_approved = fields.Bool(dump_only=True)


class CommentCreateSchema(Schema):
    content = fields.Str(required=True, validate=validate.Length(min=1))
    parent_id = fields.Int(allow_none=True)


class CommentUpdateSchema(Schema):
    content = fields.Str(validate=validate.Length(min=1))
    is_approved = fields.Bool()


# Initialize schemas
user_schema = UserSchema()
users_schema = UserSchema(many=True)
user_register_schema = UserRegisterSchema()
user_login_schema = UserLoginSchema()

category_schema = CategorySchema()
categories_schema = CategorySchema(many=True)

post_schema = PostSchema()
posts_schema = PostSchema(many=True)
post_create_schema = PostCreateSchema()
post_update_schema = PostUpdateSchema()

comment_schema = CommentSchema()
comments_schema = CommentSchema(many=True)
comment_create_schema = CommentCreateSchema()
comment_update_schema = CommentUpdateSchema()


# Ticket Schemas
class TicketSchema(SQLAlchemyAutoSchema):
    class Meta:
        model = Ticket
        load_instance = True
        include_fk = True
    
    creator = fields.Nested(UserSchema, dump_only=True, exclude=('posts', 'comments', 'created_tickets', 'assigned_tickets', 'ticket_comments'))
    assigned_agent = fields.Nested(UserSchema, dump_only=True, exclude=('posts', 'comments', 'created_tickets', 'assigned_tickets', 'ticket_comments'))
    comments = fields.Nested('TicketCommentSchema', many=True, dump_only=True, exclude=('ticket',))
    attachments = fields.Nested('TicketAttachmentSchema', many=True, dump_only=True, exclude=('ticket',))
    history = fields.Nested('TicketHistorySchema', many=True, dump_only=True, exclude=('ticket',))
    created_at = fields.DateTime(dump_only=True)
    updated_at = fields.DateTime(dump_only=True)
    resolved_at = fields.DateTime(dump_only=True)
    first_response_at = fields.DateTime(dump_only=True)


class TicketCreateSchema(Schema):
    subject = fields.Str(required=True, validate=validate.Length(min=3, max=200))
    description = fields.Str(required=True, validate=validate.Length(min=10, max=5000))
    priority = fields.Str(validate=validate.OneOf(['Low', 'Medium', 'High', 'Critical']), missing='Medium')
    category = fields.Str(validate=validate.OneOf(['Technical', 'Billing', 'Account', 'Feature Request', 'Bug Report', 'Other']), allow_none=True)
    
    @validates('subject')
    def validate_subject(self, value):
        # Allow only alphanumeric, spaces, and specific special characters
        if not re.match(r'^[a-zA-Z0-9\s\-_\.!?]+$', value):
            raise ValidationError('Subject contains invalid characters. Only letters, numbers, spaces, and - _ . ! ? are allowed.')


class TicketUpdateSchema(Schema):
    subject = fields.Str(validate=validate.Length(min=3, max=200))
    description = fields.Str(validate=validate.Length(min=10, max=5000))
    category = fields.Str(validate=validate.OneOf(['Technical', 'Billing', 'Account', 'Feature Request', 'Bug Report', 'Other']), allow_none=True)


class TicketStatusUpdateSchema(Schema):
    status = fields.Str(required=True, validate=validate.OneOf(['Open', 'In Progress', 'Resolved', 'Closed', 'Cancelled']))
    notes = fields.Str(allow_none=True)


class TicketPriorityUpdateSchema(Schema):
    priority = fields.Str(required=True, validate=validate.OneOf(['Low', 'Medium', 'High', 'Critical']))
    notes = fields.Str(allow_none=True)


class TicketAssignSchema(Schema):
    assigned_agent_id = fields.Int(required=True)
    notes = fields.Str(allow_none=True)


class TicketCommentSchema(SQLAlchemyAutoSchema):
    class Meta:
        model = TicketComment
        load_instance = True
        include_fk = True
    
    author = fields.Nested(UserSchema, dump_only=True, exclude=('posts', 'comments', 'created_tickets', 'assigned_tickets', 'ticket_comments'))
    ticket = fields.Nested(TicketSchema, dump_only=True, exclude=('comments', 'attachments', 'history'))
    created_at = fields.DateTime(dump_only=True)
    updated_at = fields.DateTime(dump_only=True)


class TicketCommentCreateSchema(Schema):
    content = fields.Str(required=True, validate=validate.Length(min=1, max=2000))
    is_internal = fields.Bool(missing=False)


class TicketAttachmentSchema(SQLAlchemyAutoSchema):
    class Meta:
        model = TicketAttachment
        load_instance = True
        include_fk = True
    
    uploaded_by = fields.Nested(UserSchema, dump_only=True, exclude=('posts', 'comments', 'created_tickets', 'assigned_tickets', 'ticket_comments'))
    ticket = fields.Nested(TicketSchema, dump_only=True, exclude=('comments', 'attachments', 'history'))
    uploaded_at = fields.DateTime(dump_only=True)


class TicketHistorySchema(SQLAlchemyAutoSchema):
    class Meta:
        model = TicketHistory
        load_instance = True
        include_fk = True
    
    changed_by = fields.Nested(UserSchema, dump_only=True, exclude=('posts', 'comments', 'created_tickets', 'assigned_tickets', 'ticket_comments'))
    ticket = fields.Nested(TicketSchema, dump_only=True, exclude=('comments', 'attachments', 'history'))
    created_at = fields.DateTime(dump_only=True)


# Initialize ticket schemas
ticket_schema = TicketSchema()
tickets_schema = TicketSchema(many=True)
ticket_create_schema = TicketCreateSchema()
ticket_update_schema = TicketUpdateSchema()
ticket_status_update_schema = TicketStatusUpdateSchema()
ticket_priority_update_schema = TicketPriorityUpdateSchema()
ticket_assign_schema = TicketAssignSchema()

ticket_comment_schema = TicketCommentSchema()
ticket_comments_schema = TicketCommentSchema(many=True)
ticket_comment_create_schema = TicketCommentCreateSchema()

ticket_attachment_schema = TicketAttachmentSchema()
ticket_attachments_schema = TicketAttachmentSchema(many=True)

ticket_history_schema = TicketHistorySchema()
ticket_histories_schema = TicketHistorySchema(many=True)
