# API Endpoints

## Authentication
- `POST /api/auth/register` - Register a new user
- `POST /api/auth/login` - Login and get JWT token

## Posts
- `GET /api/posts` - List posts (paginated, 20 per page)
- `POST /api/posts` - Create post (requires authentication)
- `GET /api/posts/<id>` - Get single post
- `PUT /api/posts/<id>` - Update post (requires authentication, author only)
- `DELETE /api/posts/<id>` - Delete post (requires authentication, author only)

## Comments (nested under posts)
- `POST /api/posts/<id>/comments` - Create comment on a post (requires authentication)
- `GET /api/posts/<id>/comments` - Get all comments for a post

## Categories
- `GET /api/categories` - Get all categories

## Search
- `GET /api/search?q=keyword` - Search posts by keyword

## Additional Endpoints (Bonus)
- `GET /api/auth/me` - Get current authenticated user
- `POST /api/categories` - Create category (requires authentication)
- `PUT /api/categories/<id>` - Update category (requires authentication)
- `DELETE /api/categories/<id>` - Delete category (requires authentication)
- `GET /api/comments/<id>` - Get single comment
- `PUT /api/comments/<id>` - Update comment (requires authentication)
- `DELETE /api/comments/<id>` - Delete comment (requires authentication)

## Query Parameters

### Posts List (`GET /api/posts`)
- `page` - Page number (default: 1)
- `per_page` - Items per page (default: 20)
- `published` - Filter by published status (boolean)
- `category_id` - Filter by category ID
- `author_id` - Filter by author ID

### Search (`GET /api/search`)
- `q` - Search keyword (searches in title, content, excerpt)
- `category` - Filter by category name
- `author` - Filter by author username
- `start_date` - Start date (YYYY-MM-DD)
- `end_date` - End date (YYYY-MM-DD)
- `page` - Page number (default: 1)
- `per_page` - Items per page (default: 20)

### Comments (`GET /api/posts/<id>/comments`)
- `approved_only` - Return only approved comments (default: true)
