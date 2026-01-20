from flask import Blueprint, request, jsonify
from sqlalchemy import or_
from datetime import datetime, timedelta
from extensions import db
from models import Post, Category, User
from schemas import posts_schema
from utils.cache import cache_manager
import hashlib

search_bp = Blueprint('search', __name__)


@search_bp.route('', methods=['GET'])
def search():
    """
    Search posts by keyword, category, author, or date range
    ---
    tags:
      - Search
    parameters:
      - in: query
        name: q
        type: string
        description: Search keyword (searches in title and content)
      - in: query
        name: category
        type: string
        description: Filter by category name
      - in: query
        name: author
        type: string
        description: Filter by author username
      - in: query
        name: start_date
        type: string
        format: date
        description: Start date for date range filter (YYYY-MM-DD)
      - in: query
        name: end_date
        type: string
        format: date
        description: End date for date range filter (YYYY-MM-DD)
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
        description: Search results
    """
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    query_keyword = request.args.get('q', '').strip()
    category_name = request.args.get('category', '').strip()
    author_username = request.args.get('author', '').strip()
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    
    # Generate cache key
    cache_params = {
        'q': query_keyword,
        'category': category_name,
        'author': author_username,
        'start_date': start_date,
        'end_date': end_date,
        'page': page,
        'per_page': per_page
    }
    cache_key_str = str(sorted(cache_params.items()))
    cache_key_hash = hashlib.md5(cache_key_str.encode()).hexdigest()
    
    # Check authentication for cache key
    current_user_id = None
    try:
        from flask_jwt_extended import get_jwt_identity
        current_user_id = get_jwt_identity()
        cache_key = f'search:{cache_key_hash}:user:{current_user_id}'
    except:
        cache_key = f'search:{cache_key_hash}:public'
    
    # Try to get from cache
    cached_result = cache_manager.get(cache_key)
    if cached_result is not None:
        return jsonify(cached_result), 200
    
    # Build query
    query = Post.query
    
    # Filter by published status (non-authenticated users only see published posts)
    current_user_id = None
    try:
        from flask_jwt_extended import get_jwt_identity
        current_user_id = get_jwt_identity()
    except:
        pass
    
    if not current_user_id:
        query = query.filter(Post.is_published == True)
    
    # Search by keyword (title or content)
    if query_keyword:
        search_pattern = f'%{query_keyword}%'
        query = query.filter(
            or_(
                Post.title.ilike(search_pattern),
                Post.content.ilike(search_pattern),
                Post.excerpt.ilike(search_pattern)
            )
        )
    
    # Filter by category
    if category_name:
        category = Category.query.filter_by(name=category_name).first()
        if category:
            query = query.filter(Post.category_id == category.id)
        else:
            # Return empty results if category doesn't exist
            return jsonify({
                'posts': [],
                'pagination': {
                    'page': page,
                    'per_page': per_page,
                    'total': 0,
                    'pages': 0
                }
            }), 200
    
    # Filter by author
    if author_username:
        author = User.query.filter_by(username=author_username).first()
        if author:
            query = query.filter(Post.author_id == author.id)
        else:
            # Return empty results if author doesn't exist
            return jsonify({
                'posts': [],
                'pagination': {
                    'page': page,
                    'per_page': per_page,
                    'total': 0,
                    'pages': 0
                }
            }), 200
    
    # Filter by date range
    if start_date:
        try:
            start_dt = datetime.strptime(start_date, '%Y-%m-%d')
            query = query.filter(Post.created_at >= start_dt)
        except ValueError:
            return jsonify({'error': 'Invalid start_date format. Use YYYY-MM-DD'}), 400
    
    if end_date:
        try:
            end_dt = datetime.strptime(end_date, '%Y-%m-%d')
            # Add one day to include the entire end date
            end_dt = end_dt + timedelta(days=1)
            query = query.filter(Post.created_at < end_dt)
        except ValueError:
            return jsonify({'error': 'Invalid end_date format. Use YYYY-MM-DD'}), 400
    
    # Order by created_at descending
    query = query.order_by(Post.created_at.desc())
    
    # Paginate results
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    
    result = {
        'posts': posts_schema.dump(pagination.items),
        'pagination': {
            'page': page,
            'per_page': per_page,
            'total': pagination.total,
            'pages': pagination.pages
        },
        'search_params': {
            'q': query_keyword,
            'category': category_name,
            'author': author_username,
            'start_date': start_date,
            'end_date': end_date
        }
    }
    
    # Cache the result (5 minutes)
    cache_manager.set(cache_key, result, timeout=300)
    
    return jsonify(result), 200
