# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

**Kifekwa?** is a collaborative event management application with intelligent notifications. The project is a monorepo containing:

- **PrivateAPI/**: FastForge backend (Python 3.13+, FastAPI, MongoDB, Redis)
- **kifekwaapp/**: Flutter client (mobile, desktop, web)

The app allows users to create events and periods, share with groups, and configure fine-grained notification preferences. Authentication is username/password-based (no email required).

## Architecture

```
Kifekwa/
├── PrivateAPI/          # FastForge Backend
│   ├── app/
│   │   ├── api/         # Route definitions
│   │   ├── config/      # Pydantic settings, DB connection
│   │   ├── core/        # Framework (decorators, middleware, auth)
│   │   ├── models/      # Beanie ODM documents
│   │   ├── schemas/     # Pydantic DTOs
│   │   ├── services/    # Business logic
│   │   └── main.py      # Application factory
│   ├── tests/           # pytest suite
│   ├── scripts/         # docker-dev.sh and utilities
│   └── pyproject.toml   # All Python tooling config
├── kifekwaapp/          # Flutter Client
│   ├── lib/
│   │   ├── core/        # Theme, widgets, network, storage
│   │   ├── features/    # Feature modules (auth, calendar, groups, notifications, profile)
│   │   └── router.dart  # go_router configuration
│   └── pubspec.yaml     # Flutter dependencies
├── CDC.md               # Detailed specification (Cahier des Charges)
└── ROADMAP.md           # 20-sprint implementation plan
```

## Backend Commands (PrivateAPI/)

### Docker Development (Recommended)
```bash
cd PrivateAPI/scripts
./docker-dev.sh up              # Start services (API:8000, MongoDB Express:8081, Redis Commander:8082)
./docker-dev.sh logs [service]  # View logs (default: api)
./docker-dev.sh shell           # Shell into API container
./docker-dev.sh rebuild         # Rebuild containers (keep volumes)
./docker-dev.sh rebuild-all     # Full rebuild (wipes data)
./docker-dev.sh down            # Stop services
./docker-dev.sh clean           # Stop and remove volumes
```

### Local Development
```bash
cd PrivateAPI
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env
uvicorn app.main:app --reload
```

### Testing (run locally, not in containers)
```bash
cd PrivateAPI
pytest                        # All tests with 80% coverage requirement
pytest -m unit                # Unit tests only
pytest -m integration         # Integration tests
pytest tests/unit/test_*.py   # Single file
pytest --cov-report=html      # HTML coverage report
```

### Code Quality
```bash
cd PrivateAPI
ruff format app tests         # Format code
ruff check app tests --fix    # Lint + auto-fix
mypy app                      # Type check (strict mode)
bandit -r app                 # Security audit
```

## Flutter Commands (kifekwaapp/)

```bash
cd kifekwaapp
flutter pub get               # Install dependencies
flutter run -d chrome         # Run web
flutter run -d android        # Run Android
flutter build apk             # Build Android APK
flutter build web             # Build web release
flutter analyze               # Analyze code
flutter test                  # Run tests
dart format lib test          # Format code
```

## Key Backend Patterns

### Authentication Flow
1. AuthenticationMiddleware extracts JWT from `Authorization: Bearer <token>`
2. Validates token (claims, expiration, Redis blacklist)
3. Creates UserContext via contextvars
4. Endpoints access current user through dependency injection

### Models
Extend `BaseFastForgeDocument` which provides:
- Dual IDs (MongoDB ObjectId + public UUID)
- Auto timestamps (created_at, updated_at)
- Ownership tracking (owner_id, created_by, updated_by)
- Soft delete (is_active, deleted_at, deleted_by)
- Lifecycle hooks (@before_event, @after_event)

### CRUD Generation
Use `@crud_model` decorator for automatic endpoint generation with configurable auth levels (PUBLIC, AUTHENTICATED, OWNER, ADMIN).

## Design System (Flutter)

The app uses a **neo-brutalism pastel** design:
- Thick black borders (2-4px)
- Offset shadows (4px 4px 0px)
- Pastel color palette (cream, lavender, pink, hotPink, skyBlue, mint, peach, etc.)
- Typography: Syne (headings), Space Mono (body)

Core widgets: NeoCard, NeoButton, NeoInput, NeoChip, NeoToggle, NeoFAB, BottomSheet, NeoDialog

## Data Models

### Event
- title, description, start_datetime, end_datetime
- all_day, location, color
- recurrence (RecurrenceRule)
- invited_users, invited_groups
- notification_rules

### Period
- title, description, start_date, end_date
- color, category (SCHOOL_HOLIDAYS, WORK_SPRINT, EXAMS, etc.)
- visibility (private/shared), shared_with_groups

### RecurrenceRule
- frequency (daily, weekly, monthly, yearly)
- interval, days_of_week, monthly_mode
- end_date, max_occurrences, excluded_dates

## API Endpoints

All endpoints prefixed with `/api/`:
- `/api/auth/*` - Authentication (register, login, logout, refresh, recover)
- `/api/events/*` - Events CRUD + invitations + responses
- `/api/periods/*` - Periods CRUD
- `/api/groups/*` - Groups CRUD + member management + invitations
- `/api/notifications/*` - User notifications
- `/api/users/me/notification-preferences` - Notification preferences

## Configuration

### Backend (.env)
- `MONGODB_URL`, `MONGODB_DB_NAME`
- `REDIS_URL`
- `JWT_SECRET_KEY`, `JWT_ALGORITHM` (HS256/RS256)
- `ENVIRONMENT` (development/production)
- `CORS_ORIGINS`

### Type Safety
- Backend: MyPy strict mode (all functions need type annotations)
- Use `from __future__ import annotations` for forward refs

## Commit Guidelines

Write feature-oriented commit messages describing what the change accomplishes, not implementation details.

## Important Files

- `PrivateAPI/app/main.py` - Application factory, lifespan, health endpoints
- `PrivateAPI/app/config/settings.py` - Comprehensive configuration
- `PrivateAPI/app/models/base.py` - BaseFastForgeDocument
- `PrivateAPI/app/core/decorators/` - CRUD generation decorators
- `CDC.md` - Full application specification
- `ROADMAP.md` - Implementation plan with 156 tasks across 20 sprints
