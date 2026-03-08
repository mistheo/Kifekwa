# FastForgeV2 Documentation

> Comprehensive documentation for FastForgeV2 - A modular FastAPI framework for automatic CRUD generation via decorators.

## Documentation Structure

This documentation is organized into 8 main sections to help you navigate from basics to advanced topics:

### [01. Getting Started](01-getting-started/)
Essential guides to get you up and running quickly.

- [Quickstart Guide](01-getting-started/quickstart.md) - Get started in 5 minutes
- [Docker Setup](01-getting-started/docker.md) - Development with Docker
- [Comprehensive Tutorials](01-getting-started/tutorials.md) - Blog, library, and company website examples

### [02. Core Concepts](02-core-concepts/)
Understand the fundamental architecture and patterns.

- [Architecture Overview](02-core-concepts/architecture.md) - System design, C4 diagrams, and component explanations
- [Decorators Guide](02-core-concepts/decorators.md) - Using `@crud_model`, `@field_visibility`, and custom decorators
- [Model Registry](02-core-concepts/model-registry.md) - Centralized model configuration system
- [Model Configuration](02-core-concepts/model-config.md) - Configuring models for CRUD generation
- [DTO Generator](02-core-concepts/dto-generator.md) - Dynamic Pydantic schema generation

### [03. Features](03-features/)
Explore the powerful features of FastForgeV2.

- [Permissions System](03-features/permissions.md) - Complete guide to role-based and resource-based permissions
- [Permission Examples](03-features/permission-examples.md) - Real-world permission patterns and use cases
- [Groups & Collaboration](03-features/groups.md) - Group-based resource management and hierarchical roles
- [Image Management](03-features/image-management.md) - File upload, storage, and optimization
- [External Configuration](03-features/external-config.md) - YAML-based configuration with priority resolution

### [04. API Reference](04-api-reference/)
Complete API endpoint documentation.

- [API Endpoints](04-api-reference/endpoints.md) - Auto-generated CRUD endpoints reference

### [05. Tutorials](05-tutorials/)
Step-by-step guides and real-world examples.

- [Blog Platform Example](05-tutorials/blog-example.md) - Building a complete blog with users, posts, and comments

### [06. Advanced Topics](06-advanced/)
Deep dive into advanced features and customizations.

- [Admin UI Usage](06-advanced/admin-ui.md) - Web-based admin panel for system management
- [Admin Setup](06-advanced/admin-setup.md) - Configuring and customizing the admin interface
- [Admin Template Testing](06-advanced/admin-template-test.md) - Testing admin templates
- [Alpine.js Examples](06-advanced/alpinejs-examples.md) - Interactive UI components with Alpine.js
- [Component Usage](06-advanced/components.md) - Reusable UI components and patterns

### [07. Development](07-development/)
Development workflows, testing, and security.

- [Testing Guide](07-development/testing.md) - Unit, integration, and E2E testing templates
- [Security Report](07-development/security-report.md) - Security testing results and best practices
- [CDC Specification](07-development/cdc-specification.md) - Complete Cahier des Charges (6400+ lines)

### [08. Project Management](08-project-management/)
Project planning and roadmap.

- [Roadmap](08-project-management/roadmap.md) - Feature roadmap and future plans

---

## Quick Navigation by Topic

### Authentication & Authorization
- [Permissions System](03-features/permissions.md)
- [Permission Examples](03-features/permission-examples.md)
- [Groups & Collaboration](03-features/groups.md)

### Database & Models
- [Model Registry](02-core-concepts/model-registry.md)
- [Model Configuration](02-core-concepts/model-config.md)
- [DTO Generator](02-core-concepts/dto-generator.md)

### API Development
- [Decorators Guide](02-core-concepts/decorators.md)
- [API Endpoints](04-api-reference/endpoints.md)
- [Architecture Overview](02-core-concepts/architecture.md)

### Frontend & UI
- [Admin UI Usage](06-advanced/admin-ui.md)
- [Alpine.js Examples](06-advanced/alpinejs-examples.md)
- [Component Usage](06-advanced/components.md)

### Configuration & Setup
- [Docker Setup](01-getting-started/docker.md)
- [External Configuration](03-features/external-config.md)
- [Admin Setup](06-advanced/admin-setup.md)

---

## Documentation Statistics

| Metric | Value |
|--------|-------|
| Total Pages | 25 comprehensive guides |
| Total Lines | 23,000+ lines of documentation |
| Coverage | Architecture, API, Features, Tutorials, Testing, Security |
| Last Updated | 2025-12-30 |

---

## Completed Quickstart Tutorials

The following comprehensive tutorials are now available in the documentation:

- **Docs: Tutoriels quickstart** (5 SP) - Completed by `Stagiaire-Noc49`
    - **Tutorial 1: Simple Blog Platform**
        - User authentication and roles
        - Post creation with CRUD operations
        - Comment system with moderation
        - Categories and tags management
        - Field visibility based on user roles
        - Time: 15-20 minutes
    - **Tutorial 2: Shared Library System**
        - Book catalog management
        - Member registration and profiles
        - Borrowing system with due dates
        - Fine calculation for overdue books
        - Admin dashboard for inventory
        - Time: 20-25 minutes
    - **Tutorial 3: Company Website with CMS**
        - Dynamic page management
        - Content editing with rich text
        - Image upload and management
        - SEO optimization fields
        - Multi-language support
        - Public/draft workflow
        - Time: 25-30 minutes

**Access the tutorials**: [Comprehensive Tutorials](01-getting-started/tutorials.md)

Each tutorial includes:
- Complete source code with explanations
- Step-by-step implementation guide
- Permission configuration examples
- Testing strategies
- Common patterns and best practices

---

## Recommended Reading Paths

### Path 1: First-Time Users
1. [Quickstart Guide](01-getting-started/quickstart.md)
2. [Architecture Overview](02-core-concepts/architecture.md)
3. [Decorators Guide](02-core-concepts/decorators.md)
4. [Blog Platform Example](05-tutorials/blog-example.md)

### Path 2: Backend Developers
1. [Architecture Overview](02-core-concepts/architecture.md)
2. [Model Configuration](02-core-concepts/model-config.md)
3. [Decorators Guide](02-core-concepts/decorators.md)
4. [Permissions System](03-features/permissions.md)
5. [API Endpoints](04-api-reference/endpoints.md)

### Path 3: Full-Stack Developers
1. [Comprehensive Tutorials](01-getting-started/tutorials.md)
2. [Groups & Collaboration](03-features/groups.md)
3. [Admin UI Usage](06-advanced/admin-ui.md)
4. [Alpine.js Examples](06-advanced/alpinejs-examples.md)

### Path 4: DevOps & Testing
1. [Docker Setup](01-getting-started/docker.md)
2. [External Configuration](03-features/external-config.md)
3. [Testing Guide](07-development/testing.md)
4. [Security Report](07-development/security-report.md)

---

## Contributing to Documentation

Found a typo or want to improve the documentation? Contributions are welcome!

1. Edit the relevant `.md` file in the appropriate section
2. Follow the existing structure and formatting
3. Keep explanations clear and concise
4. Include code examples when appropriate
5. Update this README if you add new documentation files

---

## Additional Resources

- **Main README**: [/README.md](../README.md) - Project overview and quick start
- **Claude Instructions**: [/CLAUDE.md](../CLAUDE.md) - AI assistant guidance for this codebase
- **Test Documentation**: [/tests/README.md](../tests/README.md) - Testing guidelines
- **Examples**: [/examples/](../examples/) - Code examples and sample implementations

---

## Documentation Conventions

- **Code Blocks**: All code examples use syntax highlighting
- **File References**: Absolute paths from project root
- **API Endpoints**: Include HTTP method, path, and example responses
- **Diagrams**: Mermaid diagrams for architecture and flows
- **Style**: Professional, concise, and technically accurate

---

**Built with care by the FastForgeV2 team**

*Version 2.0 | Last Major Update: 2025-12-30*
