# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

FastForgeV2 is a modular FastAPI framework for automatic CRUD generation via decorators. Built with Python 3.13+, MongoDB, and Redis.

## Core Architecture

### Layered Design
- **app/core/**: Framework foundation (decorators, middleware, security, permissions, context management)
- **app/config/**: Pydantic-based settings, database connection manager
- **app/models/**: Beanie ODM document models
- **app/schemas/**: Pydantic request/response schemas
- **app/services/**: Business logic layer
- **app/api/**: Route definitions and dynamic CRUD generation

### Key Patterns
- **Singleton**: DatabaseManager and Settings use singleton pattern
- **Factory**: `create_application()` in app/main.py
- **Context Variables**: Thread-safe user context via `contextvars`
- **Middleware Auth**: JWT validation in AuthenticationMiddleware

### Authentication Flow
The authentication system uses JWT tokens with middleware-based validation:

1. AuthenticationMiddleware extracts `Authorization: Bearer <token>`
2. Validates token (claims, expiration, blacklist)
3. Creates `UserContext` dataclass (id, email, role, username)
4. Sets context via `set_current_user()` using contextvars
5. Endpoints access current user through dependency injection

Key files: `app/core/context/types.py`, `app/core/context/user_context.py`, `app/core/middleware/auth_middleware.py`

## Development Commands

### Docker (Recommended)
```bash
./scripts/docker-dev.sh up              # Start all services
./scripts/docker-dev.sh logs [service]  # View logs (default: api)
./scripts/docker-dev.sh shell           # Shell into API container
./scripts/docker-dev.sh rebuild         # Rebuild (keep volumes)
./scripts/docker-dev.sh rebuild-all     # Full rebuild (wipes data)
./scripts/docker-dev.sh down            # Stop services
./scripts/docker-dev.sh clean           # Stop and remove volumes
```

Services: API (8000), Docs (8000/docs), MongoDB Express (8081), Redis Commander (8082)

### Local Development
```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env
uvicorn app.main:app --reload
# OR: python app/main.py
```

### Testing
```bash
pytest                        # All tests with 80% coverage requirement
pytest -m unit                # Unit tests only
pytest -m integration         # Integration tests only
pytest -m e2e                 # End-to-end tests only
pytest tests/unit/test_*.py   # Single test file
pytest --cov-report=html      # Generate HTML coverage report
```

### Code Quality
```bash
black app tests                              # Format (100 char lines)
ruff check app tests                         # Lint (40+ rule sets)
ruff check app tests --fix                   # Auto-fix
mypy app                                     # Type check (strict mode)
bandit -r app                                # Security audit
black app tests && ruff check app tests && mypy app  # All checks
```

## Implementation Notes

### Adding Models
1. Extend `BaseFastForgeDocument` in `app/models/`
2. Add to `get_document_models()` in `app/main.py`

BaseFastForgeDocument provides:
- Dual IDs (ObjectId + UUID)
- Auto timestamps (created_at, updated_at)
- Ownership tracking (owner_id, created_by)
- Soft delete (is_active, deleted_at, deleted_by)
- Lifecycle hooks (@before_event, @after_event)

### User Model
- Email: unique, EmailStr validated
- Username: 3-50 chars, alphanumeric + underscore
- Passwords: Bcrypt hashed (configurable cost)
- Roles: USER < ADMIN < SUPER_ADMIN
- Self-ownership: `owner_id = self.id` after creation

### Configuration
- Settings in `app/config/settings.py` (Pydantic BaseSettings)
- Load from `.env` with defaults
- Access via `get_settings()` singleton
- Debug/reload auto-disabled in production

### Database
- MongoDB via Motor (async) + Beanie ODM
- DatabaseManager singleton handles connections
- Lifespan hooks in `app/main.py` (startup/shutdown)
- Health checks: `/health`, `/ready`

### Exceptions
Custom exceptions in `app/core/exceptions/`:
- Base: `FastForgeException`
- Examples: `ValidationException`, `PermissionDeniedException`, `MultipleValidationException`

### Type Safety
MyPy strict mode enabled:
- `disallow_untyped_defs = true`
- All functions need type annotations
- Use `from __future__ import annotations` for forward refs

### Security
- JWT: HS256/RS256, 30min access, 7d refresh tokens
- RBAC: UserRole enum, permission decorators
- Rate limiting: Redis-backed (100/hr default, 5/min auth)
- CORS: localhost:3000 and :8000 by default
- Never expose `hashed_password` in responses

## Tech Stack

- FastAPI 0.124.0, Pydantic v2, Python 3.13+
- MongoDB (Motor + Beanie ODM), Redis
- PyJWT, Bcrypt
- pytest (80% coverage min), Black, Ruff, MyPy, Bandit

## Key Files

- `app/main.py`: Application factory, lifespan, health endpoints
- `app/config/settings.py`: Comprehensive config (6800+ lines)
- `app/models/base.py`: BaseFastForgeDocument
- `app/core/decorators/`: CRUD generation decorators
- `app/core/registry.py`: Model registration system
- `setup/`: DB init, migrations, admin setup, sample data
- `docker/`: Dev and prod configurations


si tu veux faire des testes, ne lance pas le container mais faire directement.
donne une phrase de commit orienté fonctionnalité à chaque fois à chaque fin d'implementation pour chaque fichier
