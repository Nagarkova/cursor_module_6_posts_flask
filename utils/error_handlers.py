from flask import jsonify
from marshmallow import ValidationError
from sqlalchemy.exc import IntegrityError
from extensions import db

def register_error_handlers(app):
    @app.errorhandler(ValidationError)
    def handle_validation_error(e):
        return jsonify({
            'error': 'Validation error',
            'messages': e.messages
        }), 400
    
    @app.errorhandler(IntegrityError)
    def handle_integrity_error(e):
        db.session.rollback()
        return jsonify({
            'error': 'Database integrity error',
            'message': 'A record with this information already exists.'
        }), 400
    
    @app.errorhandler(404)
    def handle_not_found(e):
        return jsonify({
            'error': 'Not found',
            'message': 'The requested resource was not found.'
        }), 404
    
    @app.errorhandler(500)
    def handle_internal_error(e):
        db.session.rollback()
        return jsonify({
            'error': 'Internal server error',
            'message': 'An unexpected error occurred.'
        }), 500
    
    @app.errorhandler(401)
    def handle_unauthorized(e):
        return jsonify({
            'error': 'Unauthorized',
            'message': 'Authentication required.'
        }), 401
    
    @app.errorhandler(403)
    def handle_forbidden(e):
        return jsonify({
            'error': 'Forbidden',
            'message': 'You do not have permission to perform this action.'
        }), 403
    
    # Rate limit error handler
    @app.errorhandler(429)
    def handle_rate_limit(e):
        return jsonify({
            'error': 'Rate limit exceeded',
            'message': 'Too many requests. Please try again later.'
        }), 429
