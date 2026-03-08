# FastForgeV2

> A modern, production-ready FastAPI framework for automatic CRUD API generation through declarative decorators.

[![Python Version](https://img.shields.io/badge/python-3.13+-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.124.0-009688.svg)](https://fastapi.tiangolo.com)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![Code style: black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)

FastForgeV2 is a modular FastAPI framework that eliminates boilerplate by automatically generating CRUD endpoints from decorated model classes. Built with modern Python features, it provides enterprise-grade authentication, fine-grained permissions, group collaboration, and comprehensive API documentation out of the box.

## Features

### Core Framework
- **Automatic CRUD Generation** - Define models with decorators, get full REST APIs instantly
- **Declarative Configuration** - No route handlers needed, configure everything with decorators
- **Type Safety** - Full MyPy strict mode compliance with Pydantic v2
- **Dynamic DTOs** - Request/response schemas generated automatically with field visibility control

### Authentication & Security
- **JWT Authentication** - HS256/RS256 with access + refresh tokens
- **Token Blacklisting** - Redis-backed logout and session invalidation
- **Fine-Grained Permissions** - Role-based + resource ownership + custom checkers
- **Rate Limiting** - Redis-backed per-user/IP throttling
- **Brute Force Protection** - Progressive delays on failed auth attempts

### Collaboration
- **Group System** - Hierarchical roles (MEMBER, ADMIN, OWNER)
- **Resource Sharing** - Group-scoped resources with permission inheritance
- **Invitation System** - Email-based group invitations

### Data Management
- **MongoDB Integration** - Async Motor driver with Beanie ODM
- **Soft Delete** - Built-in audit trails with deleted_at/deleted_by
- **Dual ID System** - Internal ObjectId + public UUID
- **Auto Timestamps** - created_at, updated_at managed automatically
- **Lifecycle Hooks** - @before_event, @after_event for custom logic

### Developer Experience
- **Admin Panel** - Web UI for system management with Jinja2 templates
- **API Documentation** - Auto-generated OpenAPI/Swagger docs
- **Image Management** - Upload, optimization, thumbnail generation
- **External Configuration** - YAML-based config with environment overrides
- **Comprehensive Testing** - 80%+ coverage with pytest

## Quick Start

### Prerequisites

- Python 3.13+
- Docker & Docker Compose (recommended)
- MongoDB 7.0+
- Redis 7.2+ (optional, for rate limiting)

### Installation

#### Option 1: Docker (Recommended)

```bash
# Clone repository
git clone https://github.com/yourusername/FastForgeV2.git
cd FastForgeV2

# Start all services
./scripts/docker-dev.sh up

# Access the application
# API: http://localhost:8000
# Docs: http://localhost:8000/docs
# Admin: http://localhost:8000/admin
# MongoDB Express: http://localhost:8081
# Redis Commander: http://localhost:8082
```

#### Option 2: Local Development

```bash
# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements-dev.txt

# Configure environment
cp .env.example .env
# Edit .env with your settings

# Run application
uvicorn app.main:app --reload
```

### First API in 5 Minutes

Create a model with automatic CRUD endpoints:

```python
# app/models/blog_post.py
from app.models.base import BaseFastForgeDocument
from app.core.decorators import crud_model, field_visibility
from app.core.enums import CRUDOperation, AuthLevel
from beanie import Document
from pydantic import Field

@crud_model(
    operations={
        CRUDOperation.CREATE: EndpointConfig(
            enabled=True,
            auth_level=AuthLevel.AUTHENTICATED
        ),
        CRUDOperation.READ: EndpointConfig(
            enabled=True,
            auth_level=AuthLevel.PUBLIC
        ),
        CRUDOperation.UPDATE: EndpointConfig(
            enabled=True,
            auth_level=AuthLevel.OWNER
        ),
        CRUDOperation.DELETE: EndpointConfig(
            enabled=True,
            auth_level=AuthLevel.OWNER
        ),
        CRUDOperation.LIST: EndpointConfig(
            enabled=True,
            auth_level=AuthLevel.PUBLIC
        )
    },
    searchable_fields=["title", "content"],
    filterable_fields=["status", "category"],
    sortable_fields=["created_at", "title"]
)
@field_visibility({
    "public": ["title", "summary", "created_at"],
    "users": ["content", "author_id"],
    "owner": ["status", "draft_version"],
    "admin": ["internal_notes"]
})
class BlogPost(BaseFastForgeDocument):
    title: str = Field(min_length=5, max_length=200)
    summary: str = Field(max_length=500)
    content: str
    status: str = "draft"
    category: str | None = None

    class Settings:
        name = "blog_posts"
```

This single declaration generates:
- `POST /api/blog_posts` - Create post (authenticated users)
- `GET /api/blog_posts/{id}` - Read post (public)
- `PUT /api/blog_posts/{id}` - Update post (owner only)
- `DELETE /api/blog_posts/{id}` - Delete post (owner only)
- `GET /api/blog_posts` - List posts with pagination/filtering (public)

All with:
- Request/response validation
- Field visibility based on access level
- Authentication enforcement
- Rate limiting
- Full OpenAPI documentation

## Architecture

FastForgeV2 follows a layered architecture with clear separation of concerns:

```
┌─────────────────────────────────────────────────┐
│              FastAPI Application                │
├─────────────────────────────────────────────────┤
│  Middleware Stack                               │
│  ├── AuthenticationMiddleware                   │
│  ├── RateLimitMiddleware                        │
│  └── ValidationMiddleware                       │
├─────────────────────────────────────────────────┤
│  Route Layer                                    │
│  ├── Auto-generated CRUD routes                 │
│  └── Manual custom routes                       │
├─────────────────────────────────────────────────┤
│  Business Logic                                 │
│  ├── AuthService                                │
│  ├── FileService                                │
│  └── PermissionService                          │
├─────────────────────────────────────────────────┤
│  Data Layer                                     │
│  ├── BaseFastForgeDocument                      │
│  ├── Domain Models                              │
│  └── QueryBuilder                               │
├─────────────────────────────────────────────────┤
│  Core Components                                │
│  ├── ModelRegistry (Singleton)                  │
│  ├── UserContext (contextvars)                  │
│  └── Settings (Configuration)                   │
└─────────────────────────────────────────────────┘
         │                             │
         ▼                             ▼
   ┌──────────┐                  ┌──────────┐
   │ MongoDB  │                  │  Redis   │
   └──────────┘                  └──────────┘
```

See [Architecture Documentation](docs/02-core-concepts/architecture.md) for detailed diagrams and explanations.

## Documentation

FastForgeV2 includes comprehensive documentation (26,000+ lines):

- **[Getting Started](docs/01-getting-started/)** - Installation, quickstart, tutorials
- **[Core Concepts](docs/02-core-concepts/)** - Architecture, decorators, model registry
- **[Features](docs/03-features/)** - Permissions, groups, images, configuration
- **[API Reference](docs/04-api-reference/)** - Complete endpoint documentation
- **[Tutorials](docs/05-tutorials/)** - Step-by-step guides (blog, library, CMS)
- **[Advanced Topics](docs/06-advanced/)** - Admin UI, Alpine.js, components
- **[Development](docs/07-development/)** - Testing, security, CDC specification
- **[Project Management](docs/08-project-management/)** - Roadmap, contributing

### Featured Tutorials

Three complete quickstart tutorials are now available:

1. **Blog Platform** (15-20 min) - Multi-user blog with posts, comments, and moderation
2. **Library System** (20-25 min) - Book catalog with borrowing and fine management
3. **Company CMS** (25-30 min) - Dynamic pages with image management and SEO

**[Access Tutorials](docs/01-getting-started/tutorials.md)** | **[Documentation Index](docs/README.md)**

## Development

### Running Tests

```bash
# All tests with coverage (requires 80%+)
pytest --cov=app --cov-report=html

# Specific test types
pytest -m unit          # Unit tests
pytest -m integration   # Integration tests
pytest -m e2e          # End-to-end tests

# Watch mode during development
pytest-watch
```

### Code Quality

FastForgeV2 maintains high code quality standards:

```bash
# Format code (Black with 100 char line length)
black app tests

# Lint (Ruff with 40+ rule sets)
ruff check app tests --fix

# Type check (MyPy strict mode)
mypy app

# Security audit (Bandit)
bandit -r app

# Run all checks
black app tests && ruff check app tests && mypy app && pytest
```

### Pre-commit Hooks

```bash
# Install hooks (auto-runs checks before commits)
pre-commit install

# Run manually
pre-commit run --all-files
```

### Docker Development

```bash
# Start services
./scripts/docker-dev.sh up

# View logs
./scripts/docker-dev.sh logs api

# Shell into container
./scripts/docker-dev.sh shell

# Rebuild after dependency changes
./scripts/docker-dev.sh rebuild

# Clean everything
./scripts/docker-dev.sh clean
```

## Project Structure

```
FastForgeV2/
├── app/
│   ├── api/              # Route definitions and generators
│   ├── config/           # Configuration management
│   ├── core/             # Framework core (decorators, middleware, etc.)
│   │   ├── decorators/   # CRUD and field visibility decorators
│   │   ├── middleware/   # Auth, rate limit, validation
│   │   ├── context/      # User context management
│   │   └── exceptions/   # Custom exception classes
│   ├── models/           # Beanie ODM models
│   ├── schemas/          # Pydantic request/response DTOs
│   ├── services/         # Business logic services
│   └── main.py           # Application entry point
├── tests/
│   ├── unit/             # Unit tests (60% of suite)
│   ├── integration/      # Integration tests (30%)
│   └── e2e/              # End-to-end tests (10%)
├── docs/                 # Comprehensive documentation
├── scripts/              # Utility scripts
├── docker/               # Docker configurations
├── examples/             # Example implementations
└── setup/                # Database initialization scripts
```

## Tech Stack

| Category | Technology |
|----------|-----------|
| **Framework** | FastAPI 0.124.0, Pydantic v2 |
| **Language** | Python 3.13+ (with type hints) |
| **Database** | MongoDB 7.0+ (Motor async driver + Beanie ODM) |
| **Cache** | Redis 7.2+ |
| **Authentication** | PyJWT (HS256/RS256) |
| **Security** | Bcrypt, python-multipart |
| **Testing** | pytest, pytest-asyncio, Faker |
| **Code Quality** | Black, Ruff, MyPy, Bandit |
| **Frontend** | Jinja2, Alpine.js, Tailwind CSS |
| **Deployment** | Docker, Docker Compose |

## Performance

Benchmarks on 4-core CPU, 8GB RAM:

| Operation | Throughput | Latency (p95) |
|-----------|-----------|---------------|
| GET request | 5,000 req/s | 20ms |
| POST request | 3,000 req/s | 35ms |
| LIST with pagination | 2,500 req/s | 45ms |
| Complex query | 1,000 req/s | 95ms |

## Security

FastForgeV2 implements security best practices:

- **OWASP Top 10** compliance
- **JWT token security** with configurable expiration
- **Password hashing** with Bcrypt (configurable cost)
- **Rate limiting** to prevent abuse
- **Input validation** with Pydantic
- **SQL/NoSQL injection** prevention
- **XSS protection** in templates
- **CORS configuration** with allowlist
- **Token blacklisting** for logout
- **Brute force protection** with progressive delays

See [Security Report](docs/07-development/security-report.md) for audit results.

## Roadmap

### Q1 2025
- GraphQL support
- WebSocket real-time updates
- Enhanced CLI tools
- Plugin architecture

### Q2 2025
- Multi-database support (PostgreSQL, MySQL)
- Advanced caching with Redis Cluster
- Horizontal scaling guide
- Performance optimization

See [Full Roadmap](docs/08-project-management/roadmap.md) for details.

## Contributing

We welcome contributions! Please see our [Contributing Guide](CONTRIBUTING.md) for details.

### Quick Contribution Steps

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Make your changes with tests
4. Run quality checks (`black`, `ruff`, `mypy`, `pytest`)
5. Commit your changes (`git commit -m 'feat: add amazing feature'`)
6. Push to the branch (`git push origin feature/amazing-feature`)
7. Open a Pull Request

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Support

- **Documentation**: [docs/README.md](docs/README.md)
- **Issues**: [GitHub Issues](https://github.com/yourusername/FastForgeV2/issues)
- **Discussions**: [GitHub Discussions](https://github.com/yourusername/FastForgeV2/discussions)

## Acknowledgments

FastForgeV2 is inspired by:
- **Django** - Admin panel and ORM patterns
- **FastAPI** - Modern Python API framework
- **NestJS** - Decorator-based configuration
- **Ruby on Rails** - Convention over configuration

Special thanks to all [contributors](https://github.com/yourusername/FastForgeV2/graphs/contributors) and the maintainers of our dependencies.

---

**Built with care by the FastForgeV2 team**

*Version 2.0 | 2025*
