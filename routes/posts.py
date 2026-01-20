from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from marshmallow import ValidationError
from sqlalchemy import or_
from extensions import db
from models import Post, User, Category, Comment
from schemas import (
    post_schema, posts_schema, post_create_schema, 
    post_update_schema, comment_schema, comments_schema,
    comment_create_schema
)
from utils.cache import cache_manager, invalidate_post_cache
from utils.security import sanitize_user_input, sanitize_html
import re
from datetime import datetime

posts_bp = Blueprint('posts', __name__)


def generate_slug(title):
    """Generate a URL-friendly slug from title"""
    slug = re.sub(r'[^\w\s-]', '', title.lower())
    slug = re.sub(r'[-\s]+', '-', slug)
    return slug


@posts_bp.route('', methods=['GET'])
def get_posts():
    """
    Get all posts with pagination and filtering
    ---
    tags:
      - Posts
    parameters:
      - in: query
        name: page
        type: integer
        default: 1
      - in: query
        name: per_page
        type: integer
        default: 20
      - in: query
        name: published
        type: boolean
        description: Filter by published status
      - in: query
        name: category_id
        type: integer
        description: Filter by category
      - in: query
        name: author_id
        type: integer
        description: Filter by author
    responses:
      200:
        description: List of posts
    """
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    published = request.args.get('published', type=bool)
    category_id = request.args.get('category_id', type=int)
    author_id = request.args.get('author_id', type=int)
    
    # Generate cache key based on query parameters
    cache_key_parts = ['posts', str(page), str(per_page)]
    if published is not None:
        cache_key_parts.append(f'published_{published}')
    if category_id:
        cache_key_parts.append(f'cat_{category_id}')
    if author_id:
        cache_key_parts.append(f'auth_{author_id}')
    
    # Check authentication for cache key
    current_user_id = None
    try:
        current_user_id = get_jwt_identity()
        cache_key_parts.append(f'user_{current_user_id}')
    except:
        cache_key_parts.append('public')
    
    cache_key = ':'.join(cache_key_parts)
    
    # Try to get from cache
    cached_result = cache_manager.get(cache_key)
    if cached_result is not None:
        return jsonify(cached_result), 200
    
    query = Post.query
    
    # Filter by published status (default to published only for non-authenticated users)
    if published is not None:
        query = query.filter(Post.is_published == published)
    elif not current_user_id:
        # Non-authenticated users only see published posts
        query = query.filter(Post.is_published == True)
    
    # Filter by category
    if category_id:
        query = query.filter(Post.category_id == category_id)
    
    # Filter by author
    if author_id:
        query = query.filter(Post.author_id == author_id)
    
    # Order by created_at descending
    query = query.order_by(Post.created_at.desc())
    
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    
    result = {
        'posts': posts_schema.dump(pagination.items),
        'pagination': {
            'page': page,
            'per_page': per_page,
            'total': pagination.total,
            'pages': pagination.pages
        }
    }
    
    # Cache the result (5 minutes)
    cache_manager.set(cache_key, result, timeout=300)
    
    return jsonify(result), 200


@posts_bp.route('/<int:post_id>', methods=['GET'])
def get_post(post_id):
    """
    Get a single post by ID
    ---
    tags:
      - Posts
    parameters:
      - in: path
        name: post_id
        type: integer
        required: true
    responses:
      200:
        description: Post details
      404:
        description: Post not found
    """
    # Check authentication for cache key
    current_user_id = None
    try:
        current_user_id = get_jwt_identity()
        cache_key = f'post:{post_id}:user:{current_user_id}'
    except:
        cache_key = f'post:{post_id}:public'
    
    # Try to get from cache
    cached_result = cache_manager.get(cache_key)
    if cached_result is not None:
        return jsonify(cached_result), 200
    
    post = Post.query.get_or_404(post_id)
    
    # Check if user can view unpublished posts
    if not post.is_published and post.author_id != current_user_id:
        return jsonify({'error': 'Post not found'}), 404
    
    # Increment views
    post.views += 1
    db.session.commit()
    
    result = post_schema.dump(post)
    
    # Cache the result (5 minutes)
    cache_manager.set(cache_key, result, timeout=300)
    
    return jsonify(result), 200


@posts_bp.route('', methods=['POST'])
@jwt_required()
def create_post():
    """
    Create a new post
    ---
    tags:
      - Posts
    security:
      - Bearer: []
    parameters:
      - in: body
        name: body
        schema:
          type: object
          required:
            - title
            - content
          properties:
            title:
              type: string
            content:
              type: string
            excerpt:
              type: string
            category_id:
              type: integer
            is_published:
              type: boolean
    responses:
      201:
        description: Post created successfully
      400:
        description: Validation error
    """
    try:
        # Sanitize user input to prevent XSS
        raw_data = request.json or {}
        sanitized_data = sanitize_user_input(raw_data, fields=['title', 'content', 'excerpt'])
        # Sanitize HTML content
        if 'content' in sanitized_data:
            sanitized_data['content'] = sanitize_html(sanitized_data['content'])
        if 'excerpt' in sanitized_data and sanitized_data['excerpt']:
            sanitized_data['excerpt'] = sanitize_html(sanitized_data['excerpt'])
        
        data = post_create_schema.load(sanitized_data)
    except ValidationError as err:
        return jsonify({'error': 'Validation error', 'messages': err.messages}), 400
    
    user_id = get_jwt_identity()
    
    # Generate slug
    slug = generate_slug(data['title'])
    base_slug = slug
    counter = 1
    while Post.query.filter_by(slug=slug).first():
        slug = f"{base_slug}-{counter}"
        counter += 1
    
    # Check category if provided
    if data.get('category_id'):
        category = Category.query.get(data['category_id'])
        if not category:
            return jsonify({'error': 'Category not found'}), 404
    
    post = Post(
        title=data['title'],
        content=data['content'],
        slug=slug,
        excerpt=data.get('excerpt'),
        category_id=data.get('category_id'),
        is_published=data.get('is_published', False),
        author_id=user_id
    )
    
    try:
        db.session.add(post)
        db.session.commit()
        
        # Invalidate cache
        invalidate_post_cache()
        
        return jsonify({
            'message': 'Post created successfully',
            'post': post_schema.dump(post)
        }), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': 'Failed to create post', 'message': str(e)}), 400


@posts_bp.route('/<int:post_id>', methods=['PUT'])
@jwt_required()
def update_post(post_id):
    """
    Update a post
    ---
    tags:
      - Posts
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
          properties:
            title:
              type: string
            content:
              type: string
            excerpt:
              type: string
            category_id:
              type: integer
            is_published:
              type: boolean
    responses:
      200:
        description: Post updated successfully
      403:
        description: Not authorized to update this post
      404:
        description: Post not found
    """
    post = Post.query.get_or_404(post_id)
    user_id = get_jwt_identity()
    
    # Check authorization
    if post.author_id != user_id:
        return jsonify({'error': 'Not authorized to update this post'}), 403
    
    try:
        data = post_update_schema.load(request.json, partial=True)
    except ValidationError as err:
        return jsonify({'error': 'Validation error', 'messages': err.messages}), 400
    
    # Update slug if title changed
    if 'title' in data and data['title'] != post.title:
        slug = generate_slug(data['title'])
        base_slug = slug
        counter = 1
        while Post.query.filter_by(slug=slug).first() and Post.query.filter_by(slug=slug).first().id != post_id:
            slug = f"{base_slug}-{counter}"
            counter += 1
        post.slug = slug
    
    # Check category if provided
    if 'category_id' in data and data['category_id']:
        category = Category.query.get(data['category_id'])
        if not category:
            return jsonify({'error': 'Category not found'}), 404
    
    # Update fields
    for key, value in data.items():
        if key != 'category_id' or value is not None:
            setattr(post, key, value)
    
    post.updated_at = datetime.utcnow()
    
    try:
        db.session.commit()
        
        # Invalidate cache for this post and listings
        invalidate_post_cache(post_id=post_id)
        
        return jsonify({
            'message': 'Post updated successfully',
            'post': post_schema.dump(post)
        }), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': 'Failed to update post', 'message': str(e)}), 400


@posts_bp.route('/<int:post_id>', methods=['DELETE'])
@jwt_required()
def delete_post(post_id):
    """
    Delete a post
    ---
    tags:
      - Posts
    security:
      - Bearer: []
    parameters:
      - in: path
        name: post_id
        type: integer
        required: true
    responses:
      200:
        description: Post deleted successfully
      403:
        description: Not authorized to delete this post
      404:
        description: Post not found
    """
    post = Post.query.get_or_404(post_id)
    user_id = get_jwt_identity()
    
    # Check authorization
    if post.author_id != user_id:
        return jsonify({'error': 'Not authorized to delete this post'}), 403
    
    try:
        post_id_for_cache = post.id
        db.session.delete(post)
        db.session.commit()
        
        # Invalidate cache
        invalidate_post_cache(post_id=post_id_for_cache)
        
        return jsonify({'message': 'Post deleted successfully'}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': 'Failed to delete post', 'message': str(e)}), 400


@posts_bp.route('/<int:post_id>/comments', methods=['GET'])
def get_post_comments(post_id):
    """
    Get all comments for a specific post
    ---
    tags:
      - Posts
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


@posts_bp.route('/<int:post_id>/comments', methods=['POST'])
@jwt_required()
def create_post_comment(post_id):
    """
    Create a new comment on a post
    ---
    tags:
      - Posts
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
