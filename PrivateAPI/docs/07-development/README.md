# Development

Development workflows, testing strategies, security practices, and technical specifications for building with FastForgeV2.

## Contents

### [Testing Guide](testing.md)
Comprehensive testing templates for unit, integration, and end-to-end tests.

**What you'll learn:**
- Test structure and organization
- Unit testing models and services
- Integration testing API endpoints
- End-to-end testing workflows
- Permission boundary testing
- Mocking and fixtures
- Test coverage requirements
- Continuous integration setup

**Test categories:**
- **Unit tests**: Models, services, utilities (80%+ coverage required)
- **Integration tests**: API endpoints, database operations
- **E2E tests**: Complete user workflows
- **Security tests**: Permission boundaries, injection attacks
- **Performance tests**: Load testing, query optimization

**Key tools:**
- pytest for test framework
- pytest-asyncio for async testing
- pytest-cov for coverage reporting
- Faker for test data generation
- Factory pattern for fixtures

**441 lines** | **Essential for quality assurance**

---

### [Security Report](security-report.md)
Security testing results, vulnerability assessments, and best practices.

**What you'll find:**
- Security audit results
- Vulnerability scan reports
- Penetration testing findings
- OWASP Top 10 coverage
- Security recommendations
- Mitigation strategies
- Compliance checklist

**Security areas covered:**
- **Authentication**: JWT token security, password hashing, brute force protection
- **Authorization**: Permission bypass testing, privilege escalation
- **Input validation**: SQL/NoSQL injection, XSS, path traversal
- **Session management**: Token blacklist, session fixation
- **Data protection**: Encryption at rest, PII handling
- **API security**: Rate limiting, CORS, CSRF protection
- **Dependencies**: Known vulnerabilities in packages

**421 lines** | **Security compliance and best practices**

---

### [CDC Specification](cdc-specification.md)
Complete Cahier des Charges (technical specification) for FastForgeV2.

**What you'll find:**
- Complete project specifications
- Functional requirements
- Non-functional requirements
- Technical architecture decisions
- API contract specifications
- Database schema details
- Performance requirements
- Scalability considerations
- Deployment architecture
- Monitoring and observability

**Sections included:**
1. Project overview and objectives
2. Functional specifications
3. Technical architecture
4. Data models and relationships
5. API endpoints specification
6. Security requirements
7. Performance benchmarks
8. Scalability plan
9. Deployment strategy
10. Maintenance and support

**6,420 lines** | **Complete technical blueprint**

---

## Development Workflow

### Local Development Setup

```bash
# 1. Clone repository
git clone https://github.com/yourusername/FastForgeV2.git
cd FastForgeV2

# 2. Create virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements-dev.txt

# 4. Setup pre-commit hooks
pre-commit install

# 5. Configure environment
cp .env.example .env
# Edit .env with your settings

# 6. Start services
./scripts/docker-dev.sh up mongodb redis

# 7. Run application
uvicorn app.main:app --reload

# 8. Run tests
pytest
```

### Development with Docker

```bash
# Start all services
./scripts/docker-dev.sh up

# View logs
./scripts/docker-dev.sh logs api

# Shell into container
./scripts/docker-dev.sh shell

# Run tests in container
docker exec kifekwa-api pytest

# Rebuild after dependency changes
./scripts/docker-dev.sh rebuild
```

---

## Testing Strategy

### Test Pyramid

```
         ╱╲
        ╱  ╲
       ╱ E2E ╲           10% - End-to-end tests
      ╱──────╲          Complete user workflows
     ╱        ╲
    ╱Integration╲       30% - Integration tests
   ╱────────────╲      API endpoints, DB operations
  ╱              ╲
 ╱  Unit Tests    ╲    60% - Unit tests
╱──────────────────╲   Models, services, utilities
```

### Running Tests

```bash
# All tests with coverage
pytest --cov=app --cov-report=html

# Only unit tests
pytest -m unit

# Only integration tests
pytest -m integration

# Only E2E tests
pytest -m e2e

# Specific test file
pytest tests/unit/test_user_model.py

# Specific test
pytest tests/unit/test_user_model.py::test_user_creation

# Verbose output
pytest -v

# Stop on first failure
pytest -x

# Show print statements
pytest -s

# Parallel execution
pytest -n auto
```

### Test Coverage Requirements

- **Overall**: Minimum 80% coverage
- **Critical paths**: 100% coverage (auth, permissions, payments)
- **Models**: 90%+ coverage
- **Services**: 85%+ coverage
- **API routes**: 80%+ coverage
- **Utilities**: 75%+ coverage

---

## Code Quality Tools

### Black (Code Formatting)

```bash
# Format all code
black app tests

# Check without modifying
black --check app tests

# Format specific file
black app/models/user.py
```

**Configuration** (pyproject.toml):
```toml
[tool.black]
line-length = 100
target-version = ['py313']
include = '\.pyi?$'
```

### Ruff (Linting)

```bash
# Lint all code
ruff check app tests

# Auto-fix issues
ruff check app tests --fix

# Unsafe auto-fixes
ruff check app tests --fix --unsafe-fixes

# Check specific file
ruff check app/models/user.py
```

**Configuration** (.ruff.toml):
```toml
line-length = 100
target-version = "py313"

[lint]
select = ["E", "F", "W", "C90", "I", "N", "UP", "S", "B", "A", "C4", "DTZ", "T10", "DJ", "EM", "EXE", "ISC", "ICN", "G", "INP", "PIE", "T20", "PYI", "PT", "Q", "RSE", "RET", "SLF", "SIM", "TID", "TCH", "ARG", "PTH", "ERA", "PD", "PGH", "PL", "TRY", "NPY", "RUF"]
```

### MyPy (Type Checking)

```bash
# Type check all code
mypy app

# Strict mode
mypy --strict app

# Specific file
mypy app/models/user.py

# Show error codes
mypy --show-error-codes app
```

**Configuration** (pyproject.toml):
```toml
[tool.mypy]
python_version = "3.13"
strict = true
warn_return_any = true
warn_unused_configs = true
disallow_untyped_defs = true
disallow_any_unimported = true
no_implicit_optional = true
warn_redundant_casts = true
warn_unused_ignores = true
warn_no_return = true
```

### Bandit (Security)

```bash
# Security audit
bandit -r app

# Exclude tests
bandit -r app -x tests

# High severity only
bandit -r app -ll

# Generate report
bandit -r app -f json -o bandit-report.json
```

---

## Pre-commit Hooks

Install pre-commit hooks to enforce code quality:

```bash
# Install hooks
pre-commit install

# Run manually
pre-commit run --all-files

# Update hooks
pre-commit autoupdate
```

**Configuration** (.pre-commit-config.yaml):
```yaml
repos:
  - repo: https://github.com/psf/black
    rev: 24.1.1
    hooks:
      - id: black

  - repo: https://github.com/astral-sh/ruff-pre-commit
    rev: v0.1.15
    hooks:
      - id: ruff
        args: [--fix, --exit-non-zero-on-fix]

  - repo: https://github.com/pre-commit/mirrors-mypy
    rev: v1.8.0
    hooks:
      - id: mypy
        additional_dependencies: [types-all]

  - repo: https://github.com/PyCQA/bandit
    rev: 1.7.6
    hooks:
      - id: bandit
        args: [-ll]
```

---

## Continuous Integration

### GitHub Actions Workflow

```yaml
name: CI

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.13'

      - name: Install dependencies
        run: |
          pip install -r requirements-dev.txt

      - name: Lint with ruff
        run: ruff check app tests

      - name: Format with black
        run: black --check app tests

      - name: Type check with mypy
        run: mypy app

      - name: Security check with bandit
        run: bandit -r app

      - name: Run tests
        run: pytest --cov=app --cov-report=xml

      - name: Upload coverage
        uses: codecov/codecov-action@v3
        with:
          file: ./coverage.xml
```

---

## Debugging

### Debug Mode

Enable debug mode in `.env`:
```bash
DEBUG=true
LOG_LEVEL=DEBUG
```

### Logging

```python
import logging

logger = logging.getLogger(__name__)

# In your code
logger.debug("Debug message")
logger.info("Info message")
logger.warning("Warning message")
logger.error("Error message")
logger.exception("Exception with traceback")
```

### Interactive Debugging

```python
# Use debugpy for VS Code
import debugpy
debugpy.listen(5678)
debugpy.wait_for_client()

# Or use pdb
import pdb; pdb.set_trace()

# Or use ipdb (enhanced pdb)
import ipdb; ipdb.set_trace()
```

### Database Debugging

```python
# Enable MongoDB query logging
import logging
logging.getLogger('motor').setLevel(logging.DEBUG)

# Profile slow queries
from motor.motor_asyncio import AsyncIOMotorClient
client = AsyncIOMotorClient(profiling_level=2)
```

---

## Performance Optimization

### Database Indexes

```python
class User(BaseFastForgeDocument):
    class Settings:
        name = "users"
        indexes = [
            IndexModel([("email", 1)], unique=True),
            IndexModel([("username", 1)]),
            IndexModel([("created_at", -1)]),
            IndexModel([("email", "text"), ("username", "text")])  # Full-text search
        ]
```

### Query Optimization

```python
# Bad: N+1 queries
posts = await Post.find().to_list()
for post in posts:
    author = await User.find_one({"_id": post.author_id})  # N queries!

# Good: Use aggregation
pipeline = [
    {"$lookup": {
        "from": "users",
        "localField": "author_id",
        "foreignField": "_id",
        "as": "author"
    }},
    {"$unwind": "$author"}
]
posts = await Post.aggregate(pipeline).to_list()  # 1 query
```

### Caching

```python
from functools import lru_cache

@lru_cache(maxsize=1000)
async def get_user_by_id(user_id: str) -> User:
    return await User.find_one({"_id": ObjectId(user_id)})
```

---

## Next Steps

- **[Security Report](security-report.md)** - Review security findings
- **[CDC Specification](cdc-specification.md)** - Study technical architecture
- **[Roadmap](../08-project-management/roadmap.md)** - See what's planned

---

[Back to Documentation Index](../README.md)
