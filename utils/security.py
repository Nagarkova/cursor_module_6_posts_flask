"""
Security utilities for input sanitization and XSS protection
"""
import bleach
from markupsafe import Markup
from config import Config


def sanitize_html(text):
    """
    Sanitize HTML content to prevent XSS attacks
    
    Args:
        text: Input text that may contain HTML
    
    Returns:
        Sanitized text with dangerous HTML removed
    """
    if not text or not isinstance(text, str):
        return text
    
    if not Config.XSS_PROTECTION_ENABLED:
        return text
    
    # Allowed HTML tags (safe subset)
    allowed_tags = [
        'p', 'br', 'strong', 'em', 'u', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6',
        'ul', 'ol', 'li', 'blockquote', 'code', 'pre', 'a'
    ]
    
    # Allowed HTML attributes
    allowed_attributes = {
        'a': ['href', 'title'],
        'code': ['class'],
        'pre': ['class']
    }
    
    # Allowed URL schemes
    allowed_protocols = ['http', 'https', 'mailto']
    
    # Sanitize the HTML
    cleaned = bleach.clean(
        text,
        tags=allowed_tags,
        attributes=allowed_attributes,
        protocols=allowed_protocols,
        strip=True  # Remove disallowed tags instead of escaping
    )
    
    return cleaned


def sanitize_text(text):
    """
    Sanitize plain text by escaping HTML characters
    
    Args:
        text: Input text
    
    Returns:
        Escaped text safe for HTML display
    """
    if not text or not isinstance(text, str):
        return text
    
    return bleach.clean(text, tags=[], strip=True)


def sanitize_user_input(data, fields=None):
    """
    Sanitize user input data dictionary
    
    Args:
        data: Dictionary of user input
        fields: List of fields to sanitize (None = all text fields)
    
    Returns:
        Dictionary with sanitized values
    """
    if not isinstance(data, dict):
        return data
    
    sanitized = {}
    for key, value in data.items():
        if fields and key not in fields:
            sanitized[key] = value
            continue
        
        if isinstance(value, str):
            # For text fields, escape HTML
            sanitized[key] = sanitize_text(value)
        elif isinstance(value, dict):
            # Recursively sanitize nested dictionaries
            sanitized[key] = sanitize_user_input(value)
        elif isinstance(value, list):
            # Sanitize list items
            sanitized[key] = [
                sanitize_text(item) if isinstance(item, str) else item
                for item in value
            ]
        else:
            sanitized[key] = value
    
    return sanitized


def escape_html(text):
    """
    Escape HTML characters in text
    
    Args:
        text: Input text
    
    Returns:
        Escaped text
    """
    if not text:
        return text
    
    return Markup.escape(str(text))


def validate_file_extension(filename, allowed_extensions):
    """
    Validate file extension against allowed list
    
    Args:
        filename: File name
        allowed_extensions: Set of allowed extensions
    
    Returns:
        True if valid, False otherwise
    """
    if not filename:
        return False
    
    ext = filename.rsplit('.', 1)[1].lower() if '.' in filename else ''
    return ext in allowed_extensions


def sanitize_filename(filename):
    """
    Sanitize filename to prevent directory traversal and other attacks
    
    Args:
        filename: Original filename
    
    Returns:
        Sanitized filename
    """
    if not filename:
        return ''
    
    # Remove path components
    filename = filename.replace('/', '').replace('\\', '')
    filename = filename.replace('..', '')
    
    # Remove dangerous characters
    dangerous_chars = ['<', '>', ':', '"', '|', '?', '*']
    for char in dangerous_chars:
        filename = filename.replace(char, '')
    
    return filename
