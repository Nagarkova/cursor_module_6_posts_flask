# Flask Blogging Platform REST API

A comprehensive REST API for a blogging platform built with Flask, SQLAlchemy, Marshmallow, and JWT authentication.

## Features

- **User Authentication**: JWT-based authentication with registration and login
- **Blog Posts**: Full CRUD operations for blog posts
- **Comments**: Comment system with nested replies and approval workflow
- **Categories**: Category management for organizing posts
- **Search**: Advanced search functionality with filters
- **Swagger UI**: Interactive API documentation
- **Error Handling**: Comprehensive error handling and validation

## Installation

1. Clone the repository and navigate to the project directory:
```bash
cd cursor_module_6_posts
```

2. Create a virtual environment:
```bash
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Set up environment variables:
```bash
cp .env.example .env
# Edit .env and set your SECRET_KEY, JWT_SECRET_KEY, and Redis configuration
```

5. (Optional) Start Redis for caching:
```bash
# Using Docker
docker run -d -p 6379:6379 redis:alpine

# Or install Redis locally
# macOS: brew install redis
# Ubuntu: sudo apt-get install redis-server
```

6. Initialize the database:
```bash
flask db init
flask db migrate -m "Initial migration"
flask db upgrade
```

7. Run tests:
```bash
pytest --cov=. --cov-report=html
```

## Running the Application

```bash
python app.py
```

The API will be available at `http://localhost:5000`

## API Documentation

Once the server is running, visit:
- **Swagger UI**: http://localhost:5000/api/docs
- **API Spec**: http://localhost:5000/apispec.json

## API Endpoints

### Authentication
- `POST /api/auth/register` - Register a new user
- `POST /api/auth/login` - Login and get JWT token
- `GET /api/auth/me` - Get current user (requires authentication)

### Posts
- `GET /api/posts` - Get all posts (with pagination and filters)
- `GET /api/posts/<id>` - Get a single post
- `POST /api/posts` - Create a new post (requires authentication)
- `PUT /api/posts/<id>` - Update a post (requires authentication, author only)
- `DELETE /api/posts/<id>` - Delete a post (requires authentication, author only)

### Comments
- `GET /api/comments/post/<post_id>` - Get all comments for a post
- `GET /api/comments/<id>` - Get a single comment
- `POST /api/comments/post/<post_id>` - Create a comment (requires authentication)
- `PUT /api/comments/<id>` - Update a comment (requires authentication)
- `DELETE /api/comments/<id>` - Delete a comment (requires authentication)

### Categories
- `GET /api/categories` - Get all categories
- `GET /api/categories/<id>` - Get a single category
- `POST /api/categories` - Create a category (requires authentication)
- `PUT /api/categories/<id>` - Update a category (requires authentication)
- `DELETE /api/categories/<id>` - Delete a category (requires authentication)

### Search
- `GET /api/search` - Search posts with various filters

## Usage Examples

### Register a User
```bash
curl -X POST http://localhost:5000/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "username": "johndoe",
    "email": "john@example.com",
    "password": "password123"
  }'
```

### Login
```bash
curl -X POST http://localhost:5000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "john@example.com",
    "password": "password123"
  }'
```

### Create a Post (with JWT token)
```bash
curl -X POST http://localhost:5000/api/posts \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -d '{
    "title": "My First Post",
    "content": "This is the content of my first post.",
    "excerpt": "A brief excerpt",
    "is_published": true
  }'
```

### Search Posts
```bash
curl "http://localhost:5000/api/search?q=flask&category=Python&page=1&per_page=10"
```

## Project Structure

```
cursor_module_6_posts/
├── app.py                 # Application factory and main entry point
├── config.py              # Configuration settings
├── models.py              # SQLAlchemy database models
├── schemas.py             # Marshmallow schemas for serialization
├── extensions.py          # Flask extensions initialization
├── requirements.txt       # Python dependencies
├── routes/
│   ├── auth.py           # Authentication routes
│   ├── posts.py          # Post CRUD routes
│   ├── comments.py       # Comment routes
│   ├── categories.py    # Category routes
│   └── search.py        # Search routes
└── utils/
    └── error_handlers.py # Error handling utilities
```

## Technologies Used

- **Flask**: Web framework
- **SQLAlchemy**: ORM for database operations
- **Flask-Migrate**: Database migrations
- **Marshmallow**: Serialization and validation
- **Flask-JWT-Extended**: JWT authentication
- **Flasgger**: Swagger UI integration
- **bcrypt**: Password hashing
- **Flask-CORS**: Cross-origin resource sharing
- **Redis**: Caching layer for performance optimization
- **pytest**: Testing framework
- **pytest-cov**: Test coverage reporting

## Security Features

- Password hashing with bcrypt
- JWT token-based authentication
- Authorization checks for protected resources
- Input validation with Marshmallow
- SQL injection protection via SQLAlchemy ORM

## Error Handling

The API includes comprehensive error handling for:
- Validation errors (400)
- Authentication errors (401)
- Authorization errors (403)
- Not found errors (404)
- Database integrity errors (400)
- Internal server errors (500)

## License

This project is open source and available for educational purposes.
