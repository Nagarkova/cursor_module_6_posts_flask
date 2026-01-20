from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required
from marshmallow import ValidationError
from extensions import db
from models import Category
from schemas import category_schema, categories_schema

categories_bp = Blueprint('categories', __name__)


@categories_bp.route('', methods=['GET'])
def get_categories():
    """
    Get all categories
    ---
    tags:
      - Categories
    responses:
      200:
        description: List of categories
    """
    categories = Category.query.order_by(Category.name).all()
    return jsonify(categories_schema.dump(categories)), 200


@categories_bp.route('/<int:category_id>', methods=['GET'])
def get_category(category_id):
    """
    Get a single category by ID
    ---
    tags:
      - Categories
    parameters:
      - in: path
        name: category_id
        type: integer
        required: true
    responses:
      200:
        description: Category details
      404:
        description: Category not found
    """
    category = Category.query.get_or_404(category_id)
    return jsonify(category_schema.dump(category)), 200


@categories_bp.route('', methods=['POST'])
@jwt_required()
def create_category():
    """
    Create a new category
    ---
    tags:
      - Categories
    security:
      - Bearer: []
    parameters:
      - in: body
        name: body
        schema:
          type: object
          required:
            - name
          properties:
            name:
              type: string
            description:
              type: string
    responses:
      201:
        description: Category created successfully
      400:
        description: Validation error or category already exists
    """
    try:
        data = category_schema.load(request.json)
    except ValidationError as err:
        return jsonify({'error': 'Validation error', 'messages': err.messages}), 400
    
    # Check if category already exists
    if Category.query.filter_by(name=data['name']).first():
        return jsonify({'error': 'Category with this name already exists'}), 400
    
    category = Category(
        name=data['name'],
        description=data.get('description')
    )
    
    try:
        db.session.add(category)
        db.session.commit()
        return jsonify({
            'message': 'Category created successfully',
            'category': category_schema.dump(category)
        }), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': 'Failed to create category', 'message': str(e)}), 400


@categories_bp.route('/<int:category_id>', methods=['PUT'])
@jwt_required()
def update_category(category_id):
    """
    Update a category
    ---
    tags:
      - Categories
    security:
      - Bearer: []
    parameters:
      - in: path
        name: category_id
        type: integer
        required: true
      - in: body
        name: body
        schema:
          type: object
          properties:
            name:
              type: string
            description:
              type: string
    responses:
      200:
        description: Category updated successfully
      400:
        description: Validation error
      404:
        description: Category not found
    """
    category = Category.query.get_or_404(category_id)
    
    try:
        data = category_schema.load(request.json, partial=True)
    except ValidationError as err:
        return jsonify({'error': 'Validation error', 'messages': err.messages}), 400
    
    # Check if name already exists (if name is being updated)
    if 'name' in data and data['name'] != category.name:
        if Category.query.filter_by(name=data['name']).first():
            return jsonify({'error': 'Category with this name already exists'}), 400
    
    # Update fields
    for key, value in data.items():
        setattr(category, key, value)
    
    try:
        db.session.commit()
        return jsonify({
            'message': 'Category updated successfully',
            'category': category_schema.dump(category)
        }), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': 'Failed to update category', 'message': str(e)}), 400


@categories_bp.route('/<int:category_id>', methods=['DELETE'])
@jwt_required()
def delete_category(category_id):
    """
    Delete a category
    ---
    tags:
      - Categories
    security:
      - Bearer: []
    parameters:
      - in: path
        name: category_id
        type: integer
        required: true
    responses:
      200:
        description: Category deleted successfully
      400:
        description: Category has associated posts and cannot be deleted
      404:
        description: Category not found
    """
    category = Category.query.get_or_404(category_id)
    
    # Check if category has associated posts
    if category.posts:
        return jsonify({
            'error': 'Cannot delete category with associated posts',
            'message': f'There are {len(category.posts)} posts in this category'
        }), 400
    
    try:
        db.session.delete(category)
        db.session.commit()
        return jsonify({'message': 'Category deleted successfully'}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': 'Failed to delete category', 'message': str(e)}), 400
