# Getting Started with FastForgeV2

This section contains essential guides to help you get up and running with FastForgeV2 quickly.

## Contents

### [Quickstart Guide](quickstart.md)
The fastest way to get started with FastForgeV2. This guide will have you creating your first API in under 5 minutes.

**Topics covered:**
- Installation and setup
- Creating your first model
- Using the `@crud_model` decorator
- Running the application
- Testing your API endpoints

**Perfect for:** Developers who want to start immediately and learn by doing.

---

### [Docker Setup](docker.md)
Complete guide to running FastForgeV2 in Docker containers for development and production.

**Topics covered:**
- Docker Compose configuration
- Service architecture (API, MongoDB, Redis, MongoDB Express, Redis Commander)
- Development scripts
- Environment configuration
- Volume management
- Troubleshooting

**Perfect for:** Developers who prefer containerized development environments.

---

### [Comprehensive Tutorials](tutorials.md)
Three complete, real-world examples to learn FastForgeV2 from scratch.

**Tutorials included:**

1. **Blog Platform Tutorial**
   - Multi-user blog with posts and comments
   - Authentication and authorization
   - CRUD operations with relationships
   - Category and tag management

2. **Library Management System**
   - Book catalog with borrowing system
   - Member management
   - Due date tracking
   - Fine calculation

3. **Company Website with CMS**
   - Dynamic page management
   - Media library
   - SEO optimization
   - Multi-language support

**Perfect for:** Developers who learn best through complete, practical examples.

---

## Quick Start

For the absolute fastest start:

1. **Clone and install:**
   ```bash
   git clone https://github.com/yourusername/FastForgeV2.git
   cd FastForgeV2
   python -m venv .venv
   source .venv/bin/activate
   pip install -r requirements-dev.txt
   ```

2. **Configure environment:**
   ```bash
   cp .env.example .env
   # Edit .env with your settings
   ```

3. **Run with Docker (recommended):**
   ```bash
   ./scripts/docker-dev.sh up
   ```

   Or run locally:
   ```bash
   uvicorn app.main:app --reload
   ```

4. **Access the application:**
   - API: http://localhost:8000
   - API Docs: http://localhost:8000/docs
   - Admin Panel: http://localhost:8000/admin

---

## What to Read Next

After completing the getting started guides, we recommend:

- **[Architecture Overview](../02-core-concepts/architecture.md)** - Understand how FastForgeV2 works under the hood
- **[Decorators Guide](../02-core-concepts/decorators.md)** - Master the decorator-based configuration system
- **[Permissions System](../03-features/permissions.md)** - Implement fine-grained access control

---

## Common Issues

### Port Already in Use
If port 8000 is already in use:
```bash
# Find the process
lsof -i :8000
# Kill it or change the port in .env
```

### MongoDB Connection Failed
Ensure MongoDB is running:
```bash
# With Docker
./scripts/docker-dev.sh up mongodb

# Or check local MongoDB
systemctl status mongod
```

### Import Errors
Make sure you're in the virtual environment:
```bash
source .venv/bin/activate
pip install -r requirements-dev.txt
```

---

[Back to Documentation Index](../README.md)
