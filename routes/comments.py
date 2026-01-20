from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from marshmallow import ValidationError
from extensions import db
from models import Comment, Post, User
from schemas import (
    comment_schema, comments_schema, comment_create_schema,
    comment_update_schema
)

comments_bp = Blueprint('comments', __name__)


@comments_bp.route('/post/<int:post_id>', methods=['GET'])
def get_post_comments(post_id):
    """
    Get all comments for a specific post
    ---
    tags:
      - Comments
    parameters:
      - in: path
        name: post_id
        type: integer
        required: true
      - in: query
        name: approved_only
        type: boolean
        default: true
        description: Return only approved comments
    responses:
      200:
        description: List of comments
      404:
        description: Post not found
    """
    post = Post.query.get_or_404(post_id)
    approved_only = request.args.get('approved_only', 'true').lower() == 'true'
    
    query = Comment.query.filter_by(post_id=post_id, parent_id=None)
    
    # Filter by approval status
    if approved_only:
        query = query.filter_by(is_approved=True)
    
    comments = query.order_by(Comment.created_at.desc()).all()
    
    return jsonify(comments_schema.dump(comments)), 200


@comments_bp.route('/<int:comment_id>', methods=['GET'])
def get_comment(comment_id):
    """
    Get a single comment by ID
    ---
    tags:
      - Comments
    parameters:
      - in: path
        name: comment_id
        type: integer
        required: true
    responses:
      200:
        description: Comment details
      404:
        description: Comment not found
    """
    comment = Comment.query.get_or_404(comment_id)
    return jsonify(comment_schema.dump(comment)), 200


@comments_bp.route('/post/<int:post_id>', methods=['POST'])
@jwt_required()
def create_comment(post_id):
    """
    Create a new comment on a post
    ---
    tags:
      - Comments
    security:
      - Bearer: []
    parameters:
      - in: path
        name: post_id
        type: integer
        required: true
      - in: body
        name: body
        schema:
          type: object
          required:
            - content
          properties:
            content:
              type: string
            parent_id:
              type: integer
              description: ID of parent comment for nested replies
    responses:
      201:
        description: Comment created successfully
      400:
        description: Validation error
      404:
        description: Post not found
    """
    post = Post.query.get_or_404(post_id)
    
    # Check if post is published (unless commenter is the author)
    user_id = get_jwt_identity()
    if not post.is_published and post.author_id != user_id:
        return jsonify({'error': 'Cannot comment on unpublished post'}), 403
    
    try:
        data = comment_create_schema.load(request.json)
    except ValidationError as err:
        return jsonify({'error': 'Validation error', 'messages': err.messages}), 400
    
    # Validate parent comment if provided
    parent_id = data.get('parent_id')
    if parent_id:
        parent_comment = Comment.query.get(parent_id)
        if not parent_comment:
            return jsonify({'error': 'Parent comment not found'}), 404
        if parent_comment.post_id != post_id:
            return jsonify({'error': 'Parent comment does not belong to this post'}), 400
    
    comment = Comment(
        content=data['content'],
        author_id=user_id,
        post_id=post_id,
        parent_id=parent_id,
        is_approved=False  # Comments require approval by default
    )
    
    try:
        db.session.add(comment)
        db.session.commit()
        return jsonify({
            'message': 'Comment created successfully. It will be visible after approval.',
            'comment': comment_schema.dump(comment)
        }), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': 'Failed to create comment', 'message': str(e)}), 400


@comments_bp.route('/<int:comment_id>', methods=['PUT'])
@jwt_required()
def update_comment(comment_id):
    """
    Update a comment
    ---
    tags:
      - Comments
    security:
      - Bearer: []
    parameters:
      - in: path
        name: comment_id
        type: integer
        required: true
      - in: body
        name: body
        schema:
          type: object
          properties:
            content:
              type: string
            is_approved:
              type: boolean
              description: Only post authors can approve comments
    responses:
      200:
        description: Comment updated successfully
      403:
        description: Not authorized to update this comment
      404:
        description: Comment not found
    """
    comment = Comment.query.get_or_404(comment_id)
    user_id = get_jwt_identity()
    
    try:
        data = comment_update_schema.load(request.json, partial=True)
    except ValidationError as err:
        return jsonify({'error': 'Validation error', 'messages': err.messages}), 400
    
    # Check authorization
    is_author = comment.author_id == user_id
    is_post_author = comment.post.author_id == user_id
    
    # Only comment author can update content
    if 'content' in data:
        if not is_author:
            return jsonify({'error': 'Not authorized to update this comment'}), 403
        comment.content = data['content']
    
    # Only post author can approve comments
    if 'is_approved' in data:
        if not is_post_author:
            return jsonify({'error': 'Only post author can approve comments'}), 403
        comment.is_approved = data['is_approved']
    
    try:
        db.session.commit()
        return jsonify({
            'message': 'Comment updated successfully',
            'comment': comment_schema.dump(comment)
        }), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': 'Failed to update comment', 'message': str(e)}), 400


@comments_bp.route('/<int:comment_id>', methods=['DELETE'])
@jwt_required()
def delete_comment(comment_id):
    """
    Delete a comment
    ---
    tags:
      - Comments
    security:
      - Bearer: []
    parameters:
      - in: path
        name: comment_id
        type: integer
        required: true
    responses:
      200:
        description: Comment deleted successfully
      403:
        description: Not authorized to delete this comment
      404:
        description: Comment not found
    """
    comment = Comment.query.get_or_404(comment_id)
    user_id = get_jwt_identity()
    
    # Check authorization (comment author or post author can delete)
    is_author = comment.author_id == user_id
    is_post_author = comment.post.author_id == user_id
    
    if not (is_author or is_post_author):
        return jsonify({'error': 'Not authorized to delete this comment'}), 403
    
    try:
        db.session.delete(comment)
        db.session.commit()
        return jsonify({'message': 'Comment deleted successfully'}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': 'Failed to delete comment', 'message': str(e)}), 400
