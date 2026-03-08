# API Reference

Complete documentation of all API endpoints, request/response formats, and authentication requirements.

## Contents

### [API Endpoints](endpoints.md)
Comprehensive reference for all auto-generated and manual endpoints.

**What you'll find:**
- Complete endpoint listing
- HTTP methods and paths
- Request body schemas
- Response schemas
- Authentication requirements
- Permission levels
- Query parameters
- Pagination, filtering, sorting
- Error responses
- Rate limits

---

## Endpoint Categories

### Authentication Endpoints
- `POST /auth/register` - Register new user
- `POST /auth/login` - Login and receive JWT tokens
- `POST /auth/refresh` - Refresh access token
- `POST /auth/logout` - Logout and blacklist token
- `GET /auth/me` - Get current user profile

### User Management
- `POST /api/users` - Create user (admin only)
- `GET /api/users/{id}` - Get user by ID
- `PUT /api/users/{id}` - Update user (owner/admin)
- `DELETE /api/users/{id}` - Delete user (admin only)
- `GET /api/users` - List users with pagination/filtering

### Group Management
- `POST /api/groups` - Create group
- `GET /api/groups/{id}` - Get group details
- `PUT /api/groups/{id}` - Update group (admin/owner)
- `DELETE /api/groups/{id}` - Delete group (owner only)
- `GET /api/groups` - List accessible groups
- `POST /api/groups/{id}/members` - Add member
- `DELETE /api/groups/{id}/members/{user_id}` - Remove member
- `PUT /api/groups/{id}/members/{user_id}` - Update member role

### File Management
- `POST /api/files` - Upload file
- `GET /api/files/{id}` - Get file metadata
- `GET /api/files/{id}/download` - Download file
- `DELETE /api/files/{id}` - Delete file
- `GET /api/files` - List files with filtering

### Health & Status
- `GET /health` - Application health check
- `GET /ready` - Readiness probe
- `GET /metrics` - Application metrics (admin only)

---

## Request/Response Format

### Standard Request Format

All API requests follow RESTful conventions:

```http
POST /api/users HTTP/1.1
Host: api.example.com
Content-Type: application/json
Authorization: Bearer <access_token>

{
  "username": "johndoe",
  "email": "john@example.com",
  "password": "SecurePass123!"
}
```

### Standard Response Format

Success responses:

```json
{
  "public_id": "550e8400-e29b-41d4-a716-446655440000",
  "username": "johndoe",
  "email": "john@example.com",
  "created_at": "2025-12-30T10:00:00Z",
  "updated_at": "2025-12-30T10:00:00Z"
}
```

Error responses:

```json
{
  "detail": "User not found",
  "error_code": "RESOURCE_NOT_FOUND",
  "status_code": 404
}
```

### Pagination Format

List endpoints return paginated results:

```json
{
  "items": [
    { "id": "...", "name": "..." },
    { "id": "...", "name": "..." }
  ],
  "pagination": {
    "page": 2,
    "limit": 10,
    "total": 45,
    "pages": 5,
    "has_next": true,
    "has_prev": true
  }
}
```

---

## Authentication

### JWT Token Structure

Access tokens are JWT tokens with the following claims:

```json
{
  "sub": "507f1f77bcf86cd799439011",
  "email": "user@example.com",
  "role": "USER",
  "username": "johndoe",
  "exp": 1704067200,
  "iat": 1704065400
}
```

### Token Usage

Include the access token in the Authorization header:

```http
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
```

### Token Lifecycle

1. **Login**: Receive access token (30min TTL) and refresh token (7d TTL)
2. **Use Access Token**: Include in every request
3. **Token Expires**: Use refresh token to get new access token
4. **Logout**: Tokens added to Redis blacklist

---

## Query Parameters

### Pagination

```
GET /api/users?page=2&limit=20
```

- `page` (integer, default: 1) - Page number
- `limit` (integer, default: 10, max: 100) - Items per page

### Filtering

```
GET /api/users?role=admin&is_active=true
```

Filters must be defined in model's `filterable_fields`:

```python
@crud_model(
    filterable_fields=["role", "is_active", "created_at"]
)
```

### Sorting

```
GET /api/users?sort_by=created_at&sort_order=desc
```

- `sort_by` (string) - Field to sort by (must be in `sortable_fields`)
- `sort_order` (enum) - `asc` or `desc`

### Searching

```
GET /api/users?search=john
```

Searches across all fields defined in model's `searchable_fields`:

```python
@crud_model(
    searchable_fields=["username", "email", "full_name"]
)
```

---

## HTTP Status Codes

| Code | Meaning | When Used |
|------|---------|-----------|
| 200 | OK | Successful GET, PUT, PATCH |
| 201 | Created | Successful POST |
| 204 | No Content | Successful DELETE |
| 400 | Bad Request | Validation error, malformed request |
| 401 | Unauthorized | Missing or invalid authentication |
| 403 | Forbidden | Insufficient permissions |
| 404 | Not Found | Resource doesn't exist |
| 409 | Conflict | Duplicate resource (e.g., email exists) |
| 422 | Unprocessable Entity | Validation error (Pydantic) |
| 429 | Too Many Requests | Rate limit exceeded |
| 500 | Internal Server Error | Unexpected server error |

---

## Rate Limiting

Rate limits are enforced per user (authenticated) or IP (unauthenticated):

| Endpoint Category | Limit |
|-------------------|-------|
| Auth endpoints | 5 requests / minute |
| General CRUD | 100 requests / hour |
| File uploads | 10 requests / hour |
| Admin endpoints | 200 requests / hour |

Rate limit headers are included in responses:

```http
X-RateLimit-Limit: 100
X-RateLimit-Remaining: 87
X-RateLimit-Reset: 1704067200
```

When limit is exceeded:

```http
HTTP/1.1 429 Too Many Requests
Retry-After: 3600

{
  "detail": "Rate limit exceeded. Try again in 3600 seconds.",
  "error_code": "RATE_LIMIT_EXCEEDED"
}
```

---

## Field Visibility

Responses include different fields based on access level:

### Public (unauthenticated)
```json
{
  "public_id": "...",
  "username": "johndoe"
}
```

### Authenticated Users
```json
{
  "public_id": "...",
  "username": "johndoe",
  "email": "john@example.com",
  "created_at": "2025-12-30T10:00:00Z"
}
```

### Owner
```json
{
  "public_id": "...",
  "username": "johndoe",
  "email": "john@example.com",
  "created_at": "2025-12-30T10:00:00Z",
  "last_login": "2025-12-30T09:45:00Z",
  "role": "USER"
}
```

### Admin
```json
{
  "public_id": "...",
  "username": "johndoe",
  "email": "john@example.com",
  "created_at": "2025-12-30T10:00:00Z",
  "last_login": "2025-12-30T09:45:00Z",
  "role": "USER",
  "is_active": true,
  "deleted_at": null,
  "internal_notes": "..."
}
```

---

## Error Handling

### Validation Errors

```json
{
  "detail": [
    {
      "loc": ["body", "email"],
      "msg": "value is not a valid email address",
      "type": "value_error.email"
    },
    {
      "loc": ["body", "password"],
      "msg": "ensure this value has at least 8 characters",
      "type": "value_error.any_str.min_length"
    }
  ]
}
```

### Permission Errors

```json
{
  "detail": "You don't have permission to access this resource",
  "error_code": "PERMISSION_DENIED",
  "status_code": 403
}
```

### Not Found Errors

```json
{
  "detail": "User with id 550e8400-... not found",
  "error_code": "RESOURCE_NOT_FOUND",
  "status_code": 404
}
```

---

## OpenAPI / Swagger Docs

FastForgeV2 provides interactive API documentation:

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
- **OpenAPI JSON**: http://localhost:8000/openapi.json

These interfaces allow you to:
- Browse all endpoints
- View request/response schemas
- Try out API calls directly
- See authentication requirements
- View validation constraints

---

## API Versioning

Currently, FastForgeV2 uses a single version (v1) with the `/api` prefix. Future versions will use:

- `/api/v1/...` - Version 1 (current)
- `/api/v2/...` - Version 2 (future)

Breaking changes will increment the major version.

---

## Next Steps

- **[Permissions Guide](../03-features/permissions.md)** - Understand access control
- **[Blog Tutorial](../05-tutorials/blog-example.md)** - See API in action
- **[Testing Guide](../07-development/testing.md)** - Test your API endpoints

---

[Back to Documentation Index](../README.md)
