# Advanced Topics

Deep dive into advanced features, customizations, and best practices for production-ready FastForgeV2 applications.

## Contents

### [Admin UI Usage](admin-ui.md)
Web-based administration panel for system management.

**What you'll learn:**
- Accessing the admin panel
- User management interface
- Resource browsing and editing
- Bulk operations
- System monitoring dashboard
- Configuration management
- Audit log viewing

**Key features:**
- Auto-generated CRUD interfaces
- Data visualization
- Export capabilities (CSV, JSON, Excel)
- Advanced search and filtering
- Permission-based access
- Responsive design

**284 lines** | **Essential for system administrators**

---

### [Admin Setup](admin-setup.md)
Configuring and customizing the admin interface.

**What you'll learn:**
- Installation and configuration
- Custom admin views
- Adding custom actions
- Customizing list displays
- Form customization
- Widget configuration
- Theme customization
- Dashboard widgets

**Topics covered:**
- Admin authentication setup
- Registering models in admin
- Custom filters and actions
- Inline editing
- Permission integration
- Audit trail setup

**219 lines** | **Admin panel customization guide**

---

### [Admin Template Testing](admin-template-test.md)
Testing strategies for admin templates and UI components.

**What you'll learn:**
- Template rendering tests
- UI component testing
- JavaScript interaction tests
- Form submission testing
- Permission boundary testing
- Browser compatibility testing

**234 lines** | **Quality assurance for admin UI**

---

### [Alpine.js Examples](alpinejs-examples.md)
Interactive UI components using Alpine.js for lightweight reactivity.

**What you'll learn:**
- Alpine.js basics in FastForgeV2 context
- Data binding patterns
- Event handling
- Component composition
- API integration
- State management
- Form handling with validation
- Real-time updates

**Examples included:**
- Dynamic forms with conditional fields
- Auto-saving drafts
- Real-time search with debouncing
- Modal dialogs
- Dropdown menus
- Tabs and accordions
- Data tables with sorting
- Notification toasts

**510 lines** | **Building interactive UIs**

---

### [Component Usage](components.md)
Reusable UI components and design patterns.

**What you'll learn:**
- Component library overview
- Using pre-built components
- Creating custom components
- Component composition
- Props and slots
- Styling components
- Accessibility best practices

**Available components:**
- Forms (input, select, checkbox, radio)
- Buttons and button groups
- Cards and panels
- Tables with pagination
- Modals and dialogs
- Alerts and notifications
- Badges and tags
- Progress indicators
- Navigation components

**455 lines** | **UI component library reference**

---

## Advanced Patterns

### Custom Permission Checkers

Implement complex authorization logic beyond role-based permissions:

```python
def can_publish_post(user: UserContext, post: Post) -> bool:
    """Custom permission: only editors and post owners can publish"""
    if user.role >= UserRole.ADMIN:
        return True

    if post.owner_id == user.id:
        # Owner can publish if they have 10+ published posts
        published_count = await Post.find({
            "owner_id": user.id,
            "status": PostStatus.PUBLISHED
        }).count()
        return published_count >= 10

    return False

@crud_model(
    operations={
        CRUDOperation.UPDATE: EndpointConfig(
            enabled=True,
            auth_level=AuthLevel.CUSTOM,
            custom_permission=can_publish_post
        )
    }
)
class Post(BaseFastForgeDocument):
    # ...
```

### Dynamic Field Visibility

Adjust visible fields based on context:

```python
@field_visibility_dynamic
def get_post_visibility(user: UserContext | None, post: Post) -> list[str]:
    """Dynamic field visibility based on post status and user"""
    base_fields = ["title", "summary", "created_at"]

    if post.status == PostStatus.PUBLISHED:
        base_fields.extend(["content", "author_id", "tags"])

    if user:
        base_fields.extend(["category", "comments_count"])

    if user and user.id == post.owner_id:
        base_fields.extend(["status", "draft_version", "analytics"])

    if user and user.role >= UserRole.ADMIN:
        base_fields.extend(["internal_notes", "moderation_status"])

    return base_fields
```

### Lifecycle Hooks with Side Effects

Trigger actions on model events:

```python
class Post(BaseFastForgeDocument):
    @after_event(Insert)
    async def notify_followers(self):
        """Send notifications when new post is published"""
        if self.status == PostStatus.PUBLISHED:
            followers = await Follower.find({"following_id": self.owner_id}).to_list()
            await notification_service.bulk_notify(
                user_ids=[f.follower_id for f in followers],
                message=f"New post: {self.title}",
                link=f"/posts/{self.public_id}"
            )

    @after_event(Update)
    async def update_search_index(self):
        """Update search index on content changes"""
        if self.status == PostStatus.PUBLISHED:
            await search_service.index_document(
                id=str(self.public_id),
                title=self.title,
                content=self.content,
                tags=self.tags
            )

    @before_event(Delete)
    async def cleanup_relations(self):
        """Delete related resources before post deletion"""
        # Delete comments
        await Comment.find({"post_id": self.id}).delete()

        # Delete analytics
        await Analytics.find({"resource_id": self.id}).delete()

        # Remove from search index
        await search_service.remove_document(str(self.public_id))
```

### Custom Query Builders

Create specialized query methods:

```python
class Post(BaseFastForgeDocument):
    @classmethod
    async def find_trending(
        cls,
        days: int = 7,
        limit: int = 10
    ) -> list["Post"]:
        """Find trending posts based on recent views and engagement"""
        cutoff_date = datetime.utcnow() - timedelta(days=days)

        pipeline = [
            {
                "$match": {
                    "status": PostStatus.PUBLISHED,
                    "created_at": {"$gte": cutoff_date}
                }
            },
            {
                "$addFields": {
                    "engagement_score": {
                        "$add": [
                            "$view_count",
                            {"$multiply": ["$comment_count", 3]},
                            {"$multiply": ["$like_count", 2]}
                        ]
                    }
                }
            },
            {"$sort": {"engagement_score": -1}},
            {"$limit": limit}
        ]

        return await cls.aggregate(pipeline).to_list()

    @classmethod
    async def find_by_tag_intersection(
        cls,
        tags: list[str],
        min_matches: int = 2
    ) -> list["Post"]:
        """Find posts matching multiple tags"""
        return await cls.find({
            "tags": {"$in": tags},
            "status": PostStatus.PUBLISHED
        }).aggregate([
            {
                "$addFields": {
                    "match_count": {
                        "$size": {
                            "$setIntersection": ["$tags", tags]
                        }
                    }
                }
            },
            {"$match": {"match_count": {"$gte": min_matches}}},
            {"$sort": {"match_count": -1}}
        ]).to_list()
```

### Background Task Integration

Integrate with Celery or similar for async tasks:

```python
from celery import Celery

celery = Celery('kifekwa', broker='redis://localhost:6379')

@celery.task
def process_uploaded_image(file_id: str):
    """Background task for image processing"""
    file = await File.find_by_public_id(UUID(file_id))

    # Generate thumbnails
    thumbnails = image_service.generate_thumbnails(file.path, sizes=[
        (150, 150),
        (300, 300),
        (800, 600)
    ])

    # Optimize original
    optimized = image_service.optimize(file.path, quality=85)

    # Extract metadata
    metadata = image_service.extract_exif(file.path)

    # Update file record
    file.thumbnails = thumbnails
    file.optimized_url = optimized
    file.metadata = metadata
    await file.save()

# In your route
@router.post("/files/upload")
async def upload_file(file: UploadFile):
    saved_file = await file_service.save(file)

    # Trigger background processing
    process_uploaded_image.delay(str(saved_file.public_id))

    return {"id": saved_file.public_id, "status": "processing"}
```

---

## Production Best Practices

### Logging and Monitoring

```python
import logging
from pythonjsonlogger import jsonlogger

# Structured logging
logger = logging.getLogger(__name__)
logHandler = logging.StreamHandler()
formatter = jsonlogger.JsonFormatter()
logHandler.setFormatter(formatter)
logger.addHandler(logHandler)

class Post(BaseFastForgeDocument):
    @after_event(Insert)
    async def log_creation(self):
        logger.info(
            "post_created",
            extra={
                "post_id": str(self.public_id),
                "author_id": str(self.owner_id),
                "status": self.status,
                "timestamp": datetime.utcnow().isoformat()
            }
        )
```

### Caching Strategies

```python
from functools import lru_cache
import aioredis

class Post(BaseFastForgeDocument):
    @classmethod
    @lru_cache(maxsize=100)
    async def get_popular_tags(cls, limit: int = 20) -> list[str]:
        """Cache popular tags for 5 minutes"""
        redis = await aioredis.from_url("redis://localhost")
        cache_key = f"popular_tags:{limit}"

        # Try cache first
        cached = await redis.get(cache_key)
        if cached:
            return json.loads(cached)

        # Calculate from database
        pipeline = [
            {"$unwind": "$tags"},
            {"$group": {"_id": "$tags", "count": {"$sum": 1}}},
            {"$sort": {"count": -1}},
            {"$limit": limit}
        ]
        results = await cls.aggregate(pipeline).to_list()
        tags = [r["_id"] for r in results]

        # Cache for 5 minutes
        await redis.setex(cache_key, 300, json.dumps(tags))

        return tags
```

### Rate Limiting Customization

```python
from app.core.middleware.rate_limit import RateLimiter

# Custom rate limiter per endpoint
async def custom_rate_limit(request: Request):
    user = get_current_user()

    if user and user.role >= UserRole.ADMIN:
        # Admins get higher limits
        return RateLimiter(limit=1000, window=3600)
    elif user:
        # Authenticated users
        return RateLimiter(limit=100, window=3600)
    else:
        # Anonymous users
        return RateLimiter(limit=10, window=3600)

@router.post("/posts", dependencies=[Depends(custom_rate_limit)])
async def create_post(data: CreatePostDTO):
    # ...
```

---

## Next Steps

After mastering advanced topics:

- **[Testing Guide](../07-development/testing.md)** - Comprehensive testing strategies
- **[Security Report](../07-development/security-report.md)** - Security best practices
- **[CDC Specification](../07-development/cdc-specification.md)** - Complete technical specifications

---

[Back to Documentation Index](../README.md)
