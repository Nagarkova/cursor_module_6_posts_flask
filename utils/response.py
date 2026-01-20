"""
Standardized API response utilities
"""
from flask import jsonify
from typing import Any, Optional, Dict


def success_response(data: Any = None, message: str = None, status_code: int = 200) -> tuple:
    """
    Create a standardized success response
    
    Args:
        data: Response data
        message: Optional success message
        status_code: HTTP status code (default: 200)
    
    Returns:
        Tuple of (response, status_code)
    """
    response = {
        'success': True,
        'status_code': status_code
    }
    
    if message:
        response['message'] = message
    
    if data is not None:
        if isinstance(data, (list, dict)):
            response['data'] = data
        else:
            response['data'] = data
    
    return jsonify(response), status_code


def created_response(data: Any = None, message: str = "Resource created successfully") -> tuple:
    """
    Create a standardized 201 Created response
    
    Args:
        data: Created resource data
        message: Success message
    
    Returns:
        Tuple of (response, 201)
    """
    return success_response(data=data, message=message, status_code=201)


def error_response(
    error: str,
    message: str = None,
    status_code: int = 400,
    errors: Dict = None
) -> tuple:
    """
    Create a standardized error response
    
    Args:
        error: Error type/name
        message: Error message
        status_code: HTTP status code (default: 400)
        errors: Additional error details (e.g., validation errors)
    
    Returns:
        Tuple of (response, status_code)
    """
    response = {
        'success': False,
        'error': error,
        'status_code': status_code
    }
    
    if message:
        response['message'] = message
    
    if errors:
        response['errors'] = errors
    
    return jsonify(response), status_code


def paginated_response(
    items: list,
    page: int,
    per_page: int,
    total: int,
    message: str = None
) -> tuple:
    """
    Create a standardized paginated response
    
    Args:
        items: List of items for current page
        page: Current page number
        per_page: Items per page
        total: Total number of items
        message: Optional message
    
    Returns:
        Tuple of (response, 200)
    """
    pages = (total + per_page - 1) // per_page if total > 0 else 0
    
    response = {
        'success': True,
        'status_code': 200,
        'data': items,
        'pagination': {
            'page': page,
            'per_page': per_page,
            'total': total,
            'pages': pages,
            'has_next': page < pages,
            'has_prev': page > 1
        }
    }
    
    if message:
        response['message'] = message
    
    return jsonify(response), 200
