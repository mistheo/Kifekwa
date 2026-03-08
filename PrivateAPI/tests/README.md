# Tests Directory Structure

This directory contains all tests for the kifekwa framework, organized to mirror the `app/` directory structure for easy navigation.

## Directory Organization

```
tests/
├── conftest.py              # Pytest configuration and event loop setup
├── fixtures/                # Reusable test fixtures
│   ├── database.py         # MongoDB and Beanie fixtures
│   └── users.py            # User-related fixtures (mock IDs)
│
├── unit/                    # Unit tests (isolated component testing)
│   ├── models/             # Model tests
│   │   ├── test_base_document.py      # BaseFastForgeDocument tests
│   │   ├── test_user_model.py         # User model tests
│   │   ├── test_model_exceptions.py   # Model exception tests
│   │   └── mixins/                    # Mixin tests
│   │       ├── test_ownership_mixin.py
│   │       └── test_timestamp_mixin.py
│   │
│   ├── core/               # Framework core tests
│   │   ├── context/        # Context management tests
│   │   │   └── test_user_context.py
│   │   ├── middleware/     # Middleware tests (future)
│   │   ├── decorators/     # Decorator tests (future)
│   │   └── exceptions/     # Exception tests (future)
│   │
│   ├── services/           # Service layer tests
│   │   └── test_jwt_service.py     # JWT service tests
│   ├── api/                # API route tests (future)
│   └── schemas/            # Schema tests (future)
│
├── integration/            # Integration tests (multi-component)
│   ├── auth/              # Authentication flow tests
│   │   └── test_auth_flow.py
│   └── api/               # API integration tests (future)
│
└── e2e/                   # End-to-end tests (full workflows)
    └── test_workflows.py
```

## Test Types

### Unit Tests (`tests/unit/`)
- Test individual components in isolation
- Mock external dependencies
- Fast execution
- Run with: `pytest -m unit`

### Integration Tests (`tests/integration/`)
- Test interaction between components
- May use test database
- Moderate execution time
- Run with: `pytest -m integration`

### End-to-End Tests (`tests/e2e/`)
- Test complete user workflows
- Use full application stack
- Slower execution
- Run with: `pytest -m e2e`

## Running Tests

```bash
# Run all tests
pytest

# Run specific test type
pytest -m unit
pytest -m integration
pytest -m e2e

# Run specific test file
pytest tests/unit/models/test_user_model.py

# Run with coverage
pytest --cov=app --cov-report=html

# Run in Docker
./scripts/docker-dev.sh shell -c "pytest"
```

## Finding Tests

The directory structure mirrors `app/`, making it easy to find tests:

| Application Code | Test Location |
|-----------------|---------------|
| `app/models/user.py` | `tests/unit/models/test_user_model.py` |
| `app/models/base.py` | `tests/unit/models/test_base_document.py` |
| `app/core/context/user_context.py` | `tests/unit/core/context/test_user_context.py` |
| `app/services/jwt.py` | `tests/unit/services/test_jwt_service.py` |
| `app/core/middleware/auth_middleware.py` | `tests/unit/core/middleware/test_auth_middleware.py` |

## Fixtures

Fixtures are organized in `tests/fixtures/`:

- **database.py**: `mock_db`, `init_test_db`
- **users.py**: `mock_user_id`, `mock_owner_id`, `mock_deleter_id`

Fixtures are automatically loaded via `conftest.py` using `pytest_plugins`.

## Best Practices

1. **Mirror app structure**: Place tests in directories that mirror the source code
2. **Use descriptive names**: `test_user_creation_with_valid_data()`
3. **Follow AAA pattern**: Arrange, Act, Assert (Given, When, Then)
4. **Use fixtures**: Reuse common setup via fixtures
5. **Mark tests**: Use `@pytest.mark.unit`, `@pytest.mark.integration`, etc.
6. **Document tests**: Add docstrings explaining what is being tested

## Coverage Requirements

- Minimum coverage: **80%**
- Run coverage check: `pytest --cov=app --cov-fail-under=80`
