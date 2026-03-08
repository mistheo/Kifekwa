# Tutoriels Quickstart FastForgeV2

## Table des matières

1. [Introduction](#introduction)
2. [Prérequis](#prérequis)
3. [Tutoriel 1 : Blog Simple](#tutoriel-1--blog-simple)
4. [Tutoriel 2 : Système de Bibliothèque](#tutoriel-2--système-de-bibliothèque)
5. [Tutoriel 3 : Site Entreprise avec CMS](#tutoriel-3--site-entreprise-avec-cms)
6. [Patterns Communs](#patterns-communs)
7. [Prochaines Étapes](#prochaines-étapes)

## Introduction

Ces tutoriels vous guident pas à pas dans la création de trois applications complètes avec FastForgeV2. Chaque tutoriel construit un système fonctionnel en moins de 30 minutes.

**Ce que vous allez apprendre** :
- Créer des modèles avec génération CRUD automatique
- Configurer des permissions granulaires
- Implémenter des relations entre modèles
- Gérer l'authentification et les rôles
- Personnaliser les endpoints générés

**Temps estimé** :
- Tutoriel 1 (Blog) : 15-20 minutes
- Tutoriel 2 (Bibliothèque) : 20-25 minutes
- Tutoriel 3 (Site Entreprise) : 25-30 minutes

## Prérequis

### Installation

```bash
# 1. Cloner le projet
git clone https://github.com/votre-repo/FastForgeV2.git
cd FastForgeV2

# 2. Créer l'environnement virtuel
python -m venv .venv
source .venv/bin/activate  # Linux/Mac
# ou .venv\Scripts\activate  # Windows

# 3. Installer les dépendances
pip install -r requirements-dev.txt

# 4. Configurer l'environnement
cp .env.example .env

# 5. Générer les clés RSA (pour JWT)
python scripts/generate_rsa_keys.py

# 6. Démarrer MongoDB et Redis (Docker)
docker-compose up -d mongodb redis
```

### Vérification

```bash
# Vérifier MongoDB
docker-compose ps mongodb  # Doit être "Up"

# Vérifier Redis
docker-compose ps redis    # Doit être "Up"

# Lancer l'application
uvicorn app.main:app --reload

# Vérifier : http://localhost:8000/docs
```

## Tutoriel 1 : Blog Simple

**Objectif** : Créer un système de blog avec articles, catégories et commentaires.

**Fonctionnalités** :
- Articles publics en lecture, création authentifiée
- Catégories gérées par les admins
- Commentaires liés aux articles
- Brouillons privés pour les auteurs

**Durée** : 15-20 minutes

### Étape 1 : Créer le modèle Category

```python
# app/models/blog/category.py
from beanie import PydanticObjectId
from pydantic import Field

from app.core.decorators import crud_model, field_visibility
from app.core.enums import AuthLevel, CRUDOperation
from app.models.base import BaseFastForgeDocument


@field_visibility(
    public=["name", "slug", "description", "article_count"],
    admin=["is_featured", "display_order"]
)
@crud_model(
    table_name="blog_categories",
    auth={
        CRUDOperation.CREATE: AuthLevel.ADMIN,
        CRUDOperation.READ: AuthLevel.PUBLIC,
        CRUDOperation.UPDATE: AuthLevel.ADMIN,
        CRUDOperation.DELETE: AuthLevel.ADMIN,
        CRUDOperation.LIST: AuthLevel.PUBLIC,
    },
    searchable_fields=["name", "description"],
    filterable_fields=["is_featured"],
    sortable_fields=["name", "article_count", "display_order"],
)
class Category(BaseFastForgeDocument):
    """Catégorie d'articles de blog"""

    name: str = Field(min_length=2, max_length=100)
    slug: str = Field(min_length=2, max_length=100)
    description: str | None = Field(None, max_length=500)
    article_count: int = 0
    is_featured: bool = False
    display_order: int = 0

    class Settings:
        name = "blog_categories"
```

### Étape 2 : Créer le modèle Article

```python
# app/models/blog/article.py
from datetime import datetime

from beanie import PydanticObjectId
from pydantic import Field

from app.core.decorators import crud_model, field_visibility
from app.core.enums import AuthLevel, CRUDOperation
from app.models.base import BaseFastForgeDocument


@field_visibility(
    public=["title", "excerpt", "content", "author_name", "category_id",
            "published_at", "view_count", "comment_count", "tags"],
    owner=["status", "draft_content", "seo_title", "seo_description"],
    admin=["featured", "allow_comments"]
)
@crud_model(
    table_name="blog_articles",
    auth={
        CRUDOperation.CREATE: AuthLevel.AUTHENTICATED,  # Tout user peut écrire
        CRUDOperation.READ: AuthLevel.PUBLIC,
        CRUDOperation.UPDATE: AuthLevel.OWNER,          # Auteur ou admin
        CRUDOperation.DELETE: AuthLevel.ADMIN,          # Seuls admins
        CRUDOperation.LIST: AuthLevel.PUBLIC,
    },
    searchable_fields=["title", "content", "excerpt", "author_name", "tags"],
    filterable_fields=["category_id", "status", "author_id", "featured", "tags"],
    sortable_fields=["published_at", "view_count", "comment_count", "created_at"],
)
class Article(BaseFastForgeDocument):
    """Article de blog"""

    # Contenu
    title: str = Field(min_length=3, max_length=200)
    excerpt: str = Field(max_length=500)
    content: str  # Contenu publié
    draft_content: str | None = None  # Brouillon en cours

    # Métadonnées
    author_name: str
    author_id: PydanticObjectId
    category_id: PydanticObjectId

    # Statut
    status: str = "draft"  # draft, published, archived
    published_at: datetime | None = None

    # SEO
    seo_title: str | None = Field(None, max_length=70)
    seo_description: str | None = Field(None, max_length=160)

    # Engagement
    view_count: int = 0
    comment_count: int = 0
    tags: list[str] = []

    # Options admin
    featured: bool = False
    allow_comments: bool = True

    class Settings:
        name = "blog_articles"
```

### Étape 3 : Créer le modèle Comment

```python
# app/models/blog/comment.py
from beanie import PydanticObjectId
from pydantic import Field

from app.core.decorators import crud_model, field_visibility
from app.core.enums import AuthLevel, CRUDOperation
from app.models.base import BaseFastForgeDocument


@field_visibility(
    public=["content", "author_name", "article_id", "created_at"],
    owner=["is_edited"],
    admin=["is_approved", "is_spam", "ip_address"]
)
@crud_model(
    table_name="blog_comments",
    auth={
        CRUDOperation.CREATE: AuthLevel.AUTHENTICATED,
        CRUDOperation.READ: AuthLevel.PUBLIC,
        CRUDOperation.UPDATE: AuthLevel.OWNER,
        CRUDOperation.DELETE: AuthLevel.OWNER,  # Auteur peut supprimer
        CRUDOperation.LIST: AuthLevel.PUBLIC,
    },
    filterable_fields=["article_id", "author_id", "is_approved"],
    sortable_fields=["created_at"],
)
class Comment(BaseFastForgeDocument):
    """Commentaire sur un article"""

    content: str = Field(min_length=1, max_length=1000)
    article_id: PydanticObjectId
    author_name: str
    author_id: PydanticObjectId

    # Modération
    is_approved: bool = False
    is_spam: bool = False
    is_edited: bool = False

    # Tracking
    ip_address: str | None = None

    class Settings:
        name = "blog_comments"
```

### Étape 4 : Enregistrer les modèles

```python
# app/models/blog/__init__.py
from app.models.blog.article import Article
from app.models.blog.category import Category
from app.models.blog.comment import Comment

__all__ = ["Article", "Category", "Comment"]
```

```python
# app/main.py
from app.models.blog import Article, Category, Comment

def get_document_models():
    """Retourne tous les modèles Beanie à initialiser"""
    return [
        User,
        Group,
        GroupMembership,
        File,
        # Blog models
        Category,
        Article,
        Comment,
    ]
```

### Étape 5 : Tester l'API

```bash
# 1. Démarrer l'application
uvicorn app.main:app --reload

# 2. Créer un admin (via script)
python scripts/create_admin.py

# 3. Login
curl -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email": "admin@example.com", "password": "admin123"}' \
  | jq -r '.access_token' > /tmp/token

# 4. Créer une catégorie (admin requis)
curl -X POST http://localhost:8000/api/blog_categories \
  -H "Authorization: Bearer $(cat /tmp/token)" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Technologie",
    "slug": "tech",
    "description": "Articles sur la technologie"
  }'

# 5. Créer un article (authentifié requis)
curl -X POST http://localhost:8000/api/blog_articles \
  -H "Authorization: Bearer $(cat /tmp/token)" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Mon premier article",
    "excerpt": "Ceci est un extrait",
    "content": "Contenu de l'\''article...",
    "author_name": "Admin",
    "author_id": "ADMIN_OBJECT_ID",
    "category_id": "CATEGORY_ID",
    "status": "published"
  }'

# 6. Lister les articles (public)
curl http://localhost:8000/api/blog_articles

# 7. Créer un commentaire
curl -X POST http://localhost:8000/api/blog_comments \
  -H "Authorization: Bearer $(cat /tmp/token)" \
  -H "Content-Type: application/json" \
  -d '{
    "content": "Super article !",
    "article_id": "ARTICLE_ID",
    "author_name": "User",
    "author_id": "USER_OBJECT_ID"
  }'
```

### Étape 6 : Ajouter une permission personnalisée (optionnel)

Pour permettre aux auteurs de publier uniquement leurs brouillons :

```python
# app/permissions/blog.py
from app.core.decorators import permission_checker
from app.core.context.types import UserContext, UserRole
from app.models.base import BaseFastForgeDocument


@permission_checker("can_publish_article")
def can_publish_article(user: UserContext, resource: BaseFastForgeDocument) -> bool:
    """
    Permet de publier un article.

    Règles :
    - Admin : toujours
    - Auteur : seulement si status == "draft"
    """
    if user.role >= UserRole.ADMIN:
        return True

    # Vérifier ownership
    if resource.owner_id != user.id:
        return False

    # Vérifier status
    return resource.status == "draft"
```

```python
# Modifier Article pour utiliser cette permission
from app.core.registry import EndpointConfig

@crud_model(
    endpoints={
        CRUDOperation.UPDATE: EndpointConfig(
            enabled=True,
            auth_level=AuthLevel.CUSTOM,
            custom_permission="can_publish_article"
        ),
        # ... autres endpoints
    }
)
class Article(BaseFastForgeDocument):
    # ...
```

### ✅ Tutoriel 1 Terminé !

**Vous avez maintenant** :
- ✅ Un système de blog complet
- ✅ 3 modèles avec CRUD automatique
- ✅ 15 endpoints générés automatiquement
- ✅ Permissions granulaires
- ✅ Recherche et filtrage

**Endpoints disponibles** :
```
Catégories :
  POST   /api/blog_categories      (ADMIN)
  GET    /api/blog_categories/{id} (PUBLIC)
  PUT    /api/blog_categories/{id} (ADMIN)
  DELETE /api/blog_categories/{id} (ADMIN)
  GET    /api/blog_categories      (PUBLIC)

Articles :
  POST   /api/blog_articles         (AUTHENTICATED)
  GET    /api/blog_articles/{id}    (PUBLIC)
  PUT    /api/blog_articles/{id}    (OWNER/ADMIN)
  DELETE /api/blog_articles/{id}    (ADMIN)
  GET    /api/blog_articles         (PUBLIC)

Commentaires :
  POST   /api/blog_comments         (AUTHENTICATED)
  GET    /api/blog_comments/{id}    (PUBLIC)
  PUT    /api/blog_comments/{id}    (OWNER)
  DELETE /api/blog_comments/{id}    (OWNER)
  GET    /api/blog_comments         (PUBLIC)
```

## Tutoriel 2 : Système de Bibliothèque

**Objectif** : Créer un système de gestion de bibliothèque avec livres, emprunts et réservations.

**Fonctionnalités** :
- Catalogue de livres public
- Système d'emprunt pour membres
- Réservations avec file d'attente
- Gestion des retards
- Statistiques pour bibliothécaires

**Durée** : 20-25 minutes

### Étape 1 : Créer le modèle Book

```python
# app/models/library/book.py
from datetime import datetime
from decimal import Decimal

from pydantic import Field

from app.core.decorators import crud_model, field_visibility
from app.core.enums import AuthLevel, CRUDOperation
from app.models.base import BaseFastForgeDocument


@field_visibility(
    public=["title", "author", "isbn", "publisher", "publication_year",
            "description", "cover_url", "available_copies", "total_copies",
            "category", "tags"],
    users=["location", "last_borrowed_at"],
    admin=["acquisition_date", "acquisition_price", "condition"]
)
@crud_model(
    table_name="library_books",
    auth={
        CRUDOperation.CREATE: AuthLevel.ADMIN,
        CRUDOperation.READ: AuthLevel.PUBLIC,
        CRUDOperation.UPDATE: AuthLevel.ADMIN,
        CRUDOperation.DELETE: AuthLevel.ADMIN,
        CRUDOperation.LIST: AuthLevel.PUBLIC,
    },
    searchable_fields=["title", "author", "isbn", "description", "tags"],
    filterable_fields=["author", "category", "publication_year", "available_copies"],
    sortable_fields=["title", "author", "publication_year", "created_at"],
)
class Book(BaseFastForgeDocument):
    """Livre dans le catalogue de la bibliothèque"""

    # Informations principales
    title: str = Field(min_length=1, max_length=300)
    author: str = Field(min_length=1, max_length=200)
    isbn: str = Field(min_length=10, max_length=17)
    publisher: str | None = None
    publication_year: int | None = None

    # Description
    description: str | None = Field(None, max_length=2000)
    cover_url: str | None = None
    category: str
    tags: list[str] = []

    # Disponibilité
    total_copies: int = Field(ge=1)
    available_copies: int = Field(ge=0)

    # Localisation
    location: str | None = None  # Ex: "Rayon A - Étagère 3"

    # Métadonnées admin
    acquisition_date: datetime | None = None
    acquisition_price: Decimal | None = None
    condition: str = "good"  # excellent, good, fair, poor

    # Statistiques
    total_borrows: int = 0
    last_borrowed_at: datetime | None = None

    class Settings:
        name = "library_books"
```

### Étape 2 : Créer le modèle Borrow (Emprunt)

```python
# app/models/library/borrow.py
from datetime import datetime, timedelta

from beanie import PydanticObjectId
from pydantic import Field

from app.core.decorators import crud_model, field_visibility, permission_checker
from app.core.enums import AuthLevel, CRUDOperation
from app.core.context.types import UserContext, UserRole
from app.core.registry import EndpointConfig
from app.models.base import BaseFastForgeDocument


# Permission personnalisée
@permission_checker("can_manage_borrow")
def can_manage_borrow(user: UserContext, resource: BaseFastForgeDocument) -> bool:
    """
    Peut gérer un emprunt :
    - Admin/bibliothécaire : toujours
    - Emprunteur : seulement ses emprunts
    """
    if user.role >= UserRole.ADMIN:
        return True

    return resource.borrower_id == user.id


@field_visibility(
    users=["book_id", "book_title", "borrowed_at", "due_date", "status"],
    owner=["returned_at", "is_overdue", "overdue_days", "fine_amount"],
    admin=["borrower_name", "borrower_id", "notes"]
)
@crud_model(
    table_name="library_borrows",
    endpoints={
        CRUDOperation.CREATE: EndpointConfig(
            enabled=True,
            auth_level=AuthLevel.AUTHENTICATED,
            rate_limit=20  # Max 20 emprunts/heure
        ),
        CRUDOperation.READ: EndpointConfig(
            enabled=True,
            auth_level=AuthLevel.CUSTOM,
            custom_permission="can_manage_borrow"
        ),
        CRUDOperation.UPDATE: EndpointConfig(
            enabled=True,
            auth_level=AuthLevel.ADMIN  # Seuls admins modifient (retour, prolongation)
        ),
        CRUDOperation.DELETE: EndpointConfig(
            enabled=False  # Pas de suppression
        ),
        CRUDOperation.LIST: EndpointConfig(
            enabled=True,
            auth_level=AuthLevel.ADMIN
        ),
    },
    filterable_fields=["book_id", "borrower_id", "status", "is_overdue"],
    sortable_fields=["borrowed_at", "due_date", "returned_at"],
)
class Borrow(BaseFastForgeDocument):
    """Emprunt d'un livre"""

    # Livre
    book_id: PydanticObjectId
    book_title: str  # Dénormalisé pour perf

    # Emprunteur
    borrower_id: PydanticObjectId
    borrower_name: str  # Dénormalisé

    # Dates
    borrowed_at: datetime = Field(default_factory=datetime.utcnow)
    due_date: datetime  # Par défaut : borrowed_at + 14 jours
    returned_at: datetime | None = None

    # Statut
    status: str = "active"  # active, returned, overdue

    # Retard
    is_overdue: bool = False
    overdue_days: int = 0
    fine_amount: Decimal = Decimal("0.00")  # 0.50€ par jour

    # Notes admin
    notes: str | None = None

    class Settings:
        name = "library_borrows"

    def calculate_due_date(self) -> datetime:
        """Calcule la date de retour (14 jours après emprunt)"""
        return self.borrowed_at + timedelta(days=14)

    def calculate_overdue(self) -> None:
        """Calcule le retard et l'amende"""
        if self.status != "active":
            return

        now = datetime.utcnow()
        if now > self.due_date:
            self.is_overdue = True
            self.overdue_days = (now - self.due_date).days
            self.fine_amount = Decimal(str(self.overdue_days * 0.50))
            self.status = "overdue"
```

### Étape 3 : Créer le modèle Reservation

```python
# app/models/library/reservation.py
from datetime import datetime

from beanie import PydanticObjectId
from pydantic import Field

from app.core.decorators import crud_model, field_visibility
from app.core.enums import AuthLevel, CRUDOperation
from app.models.base import BaseFastForgeDocument


@field_visibility(
    users=["book_id", "book_title", "reserved_at", "status", "queue_position"],
    admin=["reserver_name", "reserver_id", "expires_at", "notified_at"]
)
@crud_model(
    table_name="library_reservations",
    auth={
        CRUDOperation.CREATE: AuthLevel.AUTHENTICATED,
        CRUDOperation.READ: AuthLevel.OWNER,
        CRUDOperation.UPDATE: AuthLevel.ADMIN,
        CRUDOperation.DELETE: AuthLevel.OWNER,  # Peut annuler sa résa
        CRUDOperation.LIST: AuthLevel.ADMIN,
    },
    filterable_fields=["book_id", "reserver_id", "status"],
    sortable_fields=["reserved_at", "queue_position"],
)
class Reservation(BaseFastForgeDocument):
    """Réservation d'un livre"""

    # Livre
    book_id: PydanticObjectId
    book_title: str

    # Utilisateur
    reserver_id: PydanticObjectId
    reserver_name: str

    # Dates
    reserved_at: datetime = Field(default_factory=datetime.utcnow)
    expires_at: datetime | None = None  # Résa expire après 48h
    notified_at: datetime | None = None  # Date de notification "livre disponible"

    # File d'attente
    queue_position: int = 1

    # Statut
    status: str = "pending"  # pending, ready, expired, fulfilled, cancelled

    class Settings:
        name = "library_reservations"
```

### Étape 4 : Enregistrer les modèles

```python
# app/models/library/__init__.py
from app.models.library.book import Book
from app.models.library.borrow import Borrow
from app.models.library.reservation import Reservation

__all__ = ["Book", "Borrow", "Reservation"]
```

```python
# app/main.py
from app.models.library import Book, Borrow, Reservation

def get_document_models():
    return [
        User,
        # ... autres modèles
        # Library models
        Book,
        Borrow,
        Reservation,
    ]
```

### Étape 5 : Créer des hooks pour automatiser la logique

```python
# app/models/library/borrow.py (ajout)
from beanie import before_event, after_event, Insert, Update

class Borrow(BaseFastForgeDocument):
    # ... champs existants

    @before_event(Insert)
    async def set_due_date(self):
        """Définit automatiquement la date de retour"""
        if not self.due_date:
            self.due_date = self.calculate_due_date()

    @after_event(Insert)
    async def decrease_available_copies(self):
        """Diminue les copies disponibles du livre"""
        from app.models.library.book import Book

        book = await Book.get(self.book_id)
        if book and book.available_copies > 0:
            book.available_copies -= 1
            book.total_borrows += 1
            book.last_borrowed_at = datetime.utcnow()
            await book.save()

    @after_event(Update)
    async def handle_return(self):
        """Gère le retour d'un livre"""
        if self.status == "returned" and self.returned_at:
            from app.models.library.book import Book

            # Augmenter les copies disponibles
            book = await Book.get(self.book_id)
            if book:
                book.available_copies += 1
                await book.save()

            # Notifier les réservations en attente
            from app.models.library.reservation import Reservation
            next_reservation = await Reservation.find_one({
                "book_id": self.book_id,
                "status": "pending"
            }).sort("queue_position")

            if next_reservation:
                next_reservation.status = "ready"
                next_reservation.notified_at = datetime.utcnow()
                await next_reservation.save()
```

### Étape 6 : Tester l'API

```bash
# 1. Login
TOKEN=$(curl -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email": "admin@example.com", "password": "admin123"}' \
  | jq -r '.access_token')

# 2. Ajouter un livre (admin)
BOOK_ID=$(curl -X POST http://localhost:8000/api/library_books \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Le Seigneur des Anneaux",
    "author": "J.R.R. Tolkien",
    "isbn": "978-2-266-15410-5",
    "category": "Fantasy",
    "total_copies": 3,
    "available_copies": 3
  }' | jq -r '.public_id')

# 3. Emprunter le livre (user)
curl -X POST http://localhost:8000/api/library_borrows \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d "{
    \"book_id\": \"$BOOK_ID\",
    \"book_title\": \"Le Seigneur des Anneaux\",
    \"borrower_id\": \"USER_ID\",
    \"borrower_name\": \"John Doe\"
  }"

# 4. Réserver un livre
curl -X POST http://localhost:8000/api/library_reservations \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d "{
    \"book_id\": \"$BOOK_ID\",
    \"book_title\": \"Le Seigneur des Anneaux\",
    \"reserver_id\": \"USER_ID\",
    \"reserver_name\": \"Jane Doe\"
  }"

# 5. Voir ses emprunts
curl http://localhost:8000/api/library_borrows?borrower_id=USER_ID \
  -H "Authorization: Bearer $TOKEN"
```

### ✅ Tutoriel 2 Terminé !

**Vous avez maintenant** :
- ✅ Un système de bibliothèque complet
- ✅ Catalogue de livres avec disponibilité
- ✅ Système d'emprunt avec dates
- ✅ Réservations avec file d'attente
- ✅ Calcul automatique des retards et amendes
- ✅ Hooks pour logique métier

**Endpoints disponibles** : 15 endpoints CRUD automatiques

## Tutoriel 3 : Site Entreprise avec CMS

**Objectif** : Créer un site web d'entreprise avec CMS pour pages, services et équipe.

**Fonctionnalités** :
- Pages statiques gérées via CMS
- Services/Produits avec catégories
- Équipe avec profils membres
- Formulaire de contact
- Multi-langue (EN/FR)

**Durée** : 25-30 minutes

### Étape 1 : Créer le modèle Page (CMS)

```python
# app/models/cms/page.py
from datetime import datetime

from pydantic import Field

from app.core.decorators import crud_model, field_visibility
from app.core.enums import AuthLevel, CRUDOperation
from app.models.base import BaseFastForgeDocument


@field_visibility(
    public=["title", "slug", "content", "language", "published_at", "meta_title", "meta_description"],
    admin=["template", "is_homepage", "display_order", "status"]
)
@crud_model(
    table_name="cms_pages",
    auth={
        CRUDOperation.CREATE: AuthLevel.ADMIN,
        CRUDOperation.READ: AuthLevel.PUBLIC,
        CRUDOperation.UPDATE: AuthLevel.ADMIN,
        CRUDOperation.DELETE: AuthLevel.ADMIN,
        CRUDOperation.LIST: AuthLevel.PUBLIC,
    },
    searchable_fields=["title", "content", "slug"],
    filterable_fields=["language", "status", "is_homepage"],
    sortable_fields=["title", "published_at", "display_order"],
)
class Page(BaseFastForgeDocument):
    """Page du CMS"""

    # Contenu
    title: str = Field(min_length=1, max_length=200)
    slug: str = Field(min_length=1, max_length=200)
    content: str  # HTML ou Markdown

    # Localisation
    language: str = "fr"  # fr, en

    # Publication
    status: str = "draft"  # draft, published
    published_at: datetime | None = None
    is_homepage: bool = False

    # Template
    template: str = "default"  # default, landing, contact, about

    # SEO
    meta_title: str | None = Field(None, max_length=70)
    meta_description: str | None = Field(None, max_length=160)

    # Navigation
    display_order: int = 0

    class Settings:
        name = "cms_pages"
```

### Étape 2 : Créer le modèle Service

```python
# app/models/cms/service.py
from decimal import Decimal

from pydantic import Field

from app.core.decorators import crud_model, field_visibility
from app.core.enums import AuthLevel, CRUDOperation
from app.models.base import BaseFastForgeDocument


@field_visibility(
    public=["name", "description", "features", "price", "currency",
            "icon", "image_url", "category", "is_featured"],
    admin=["internal_code", "cost"]
)
@crud_model(
    table_name="cms_services",
    auth={
        CRUDOperation.CREATE: AuthLevel.ADMIN,
        CRUDOperation.READ: AuthLevel.PUBLIC,
        CRUDOperation.UPDATE: AuthLevel.ADMIN,
        CRUDOperation.DELETE: AuthLevel.ADMIN,
        CRUDOperation.LIST: AuthLevel.PUBLIC,
    },
    searchable_fields=["name", "description", "features"],
    filterable_fields=["category", "is_featured", "currency"],
    sortable_fields=["name", "price", "display_order"],
)
class Service(BaseFastForgeDocument):
    """Service/Produit de l'entreprise"""

    # Informations
    name: str = Field(min_length=2, max_length=200)
    description: str
    features: list[str] = []  # Liste de features

    # Prix
    price: Decimal | None = None
    currency: str = "EUR"

    # Visuels
    icon: str | None = None  # Nom de l'icône (FontAwesome, etc.)
    image_url: str | None = None

    # Catégorie
    category: str

    # Mise en avant
    is_featured: bool = False
    display_order: int = 0

    # Admin
    internal_code: str | None = None
    cost: Decimal | None = None

    class Settings:
        name = "cms_services"
```

### Étape 3 : Créer le modèle TeamMember

```python
# app/models/cms/team_member.py
from pydantic import EmailStr, Field

from app.core.decorators import crud_model, field_visibility
from app.core.enums import AuthLevel, CRUDOperation
from app.models.base import BaseFastForgeDocument


@field_visibility(
    public=["full_name", "position", "bio", "avatar_url", "social_links", "display_order"],
    admin=["email", "phone", "is_active"]
)
@crud_model(
    table_name="cms_team_members",
    auth={
        CRUDOperation.CREATE: AuthLevel.ADMIN,
        CRUDOperation.READ: AuthLevel.PUBLIC,
        CRUDOperation.UPDATE: AuthLevel.ADMIN,
        CRUDOperation.DELETE: AuthLevel.ADMIN,
        CRUDOperation.LIST: AuthLevel.PUBLIC,
    },
    searchable_fields=["full_name", "position", "bio"],
    filterable_fields=["position", "is_active"],
    sortable_fields=["full_name", "display_order"],
)
class TeamMember(BaseFastForgeDocument):
    """Membre de l'équipe"""

    # Informations
    full_name: str = Field(min_length=2, max_length=100)
    position: str = Field(min_length=2, max_length=100)
    bio: str | None = Field(None, max_length=1000)

    # Contact (admin seulement)
    email: EmailStr | None = None
    phone: str | None = None

    # Visuels
    avatar_url: str | None = None

    # Réseaux sociaux
    social_links: dict[str, str] = {}  # {"linkedin": "url", "twitter": "url"}

    # Affichage
    display_order: int = 0
    is_active: bool = True

    class Settings:
        name = "cms_team_members"
```

### Étape 4 : Créer le modèle ContactMessage

```python
# app/models/cms/contact_message.py
from pydantic import EmailStr, Field

from app.core.decorators import crud_model, field_visibility
from app.core.enums import AuthLevel, CRUDOperation
from app.models.base import BaseFastForgeDocument


@field_visibility(
    admin=["name", "email", "subject", "message", "status", "replied_at", "ip_address"]
)
@crud_model(
    table_name="cms_contact_messages",
    endpoints={
        CRUDOperation.CREATE: AuthLevel.PUBLIC,  # Formulaire public
        CRUDOperation.READ: AuthLevel.ADMIN,
        CRUDOperation.UPDATE: AuthLevel.ADMIN,
        CRUDOperation.DELETE: AuthLevel.ADMIN,
        CRUDOperation.LIST: AuthLevel.ADMIN,
    },
    filterable_fields=["status", "created_at"],
    sortable_fields=["created_at"],
)
class ContactMessage(BaseFastForgeDocument):
    """Message de contact depuis le formulaire"""

    # Informations
    name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    subject: str = Field(min_length=2, max_length=200)
    message: str = Field(min_length=10, max_length=5000)

    # Statut
    status: str = "new"  # new, read, replied, archived

    # Tracking
    replied_at: datetime | None = None
    ip_address: str | None = None

    class Settings:
        name = "cms_contact_messages"
```

### Étape 5 : Ajouter la validation anti-spam

```python
# app/models/cms/contact_message.py (ajout)
from app.core.decorators import custom_validator


def validate_not_spam(data: dict) -> dict:
    """Validation anti-spam basique"""
    message = data.get("message", "")

    # Vérifications simples
    spam_keywords = ["viagra", "casino", "lottery", "prize"]
    message_lower = message.lower()

    for keyword in spam_keywords:
        if keyword in message_lower:
            raise ValueError("Message détecté comme spam")

    # Vérifier longueur raisonnable
    if len(message) < 10:
        raise ValueError("Message trop court")

    if len(message) > 5000:
        raise ValueError("Message trop long")

    return data


@crud_model(
    # ... config existante
    validators={
        "__model_data__": [validate_not_spam]
    }
)
class ContactMessage(BaseFastForgeDocument):
    # ...
```

### Étape 6 : Créer des routes personnalisées pour le front

```python
# app/api/routes/website.py
from fastapi import APIRouter, HTTPException
from app.models.cms import Page, Service, TeamMember

router = APIRouter(prefix="/website", tags=["Website"])


@router.get("/homepage")
async def get_homepage():
    """Récupère la page d'accueil"""
    homepage = await Page.find_one({
        "is_homepage": True,
        "status": "published"
    })

    if not homepage:
        raise HTTPException(404, "Homepage not found")

    return homepage


@router.get("/page/{slug}")
async def get_page_by_slug(slug: str, lang: str = "fr"):
    """Récupère une page par son slug"""
    page = await Page.find_one({
        "slug": slug,
        "language": lang,
        "status": "published"
    })

    if not page:
        raise HTTPException(404, f"Page '{slug}' not found")

    return page


@router.get("/services/featured")
async def get_featured_services():
    """Récupère les services mis en avant"""
    services = await Service.find({
        "is_featured": True
    }).sort("display_order").to_list()

    return services


@router.get("/team")
async def get_team():
    """Récupère l'équipe active"""
    team = await TeamMember.find({
        "is_active": True
    }).sort("display_order").to_list()

    return team
```

```python
# app/main.py
from app.api.routes import website

def create_application():
    app = FastAPI()
    # ...
    app.include_router(website.router, prefix="/api")
    # ...
    return app
```

### Étape 7 : Enregistrer et tester

```python
# app/models/cms/__init__.py
from app.models.cms.contact_message import ContactMessage
from app.models.cms.page import Page
from app.models.cms.service import Service
from app.models.cms.team_member import TeamMember

__all__ = ["Page", "Service", "TeamMember", "ContactMessage"]
```

```bash
# 1. Login admin
TOKEN=$(curl -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email": "admin@example.com", "password": "admin123"}' \
  | jq -r '.access_token')

# 2. Créer la page d'accueil
curl -X POST http://localhost:8000/api/cms_pages \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Accueil",
    "slug": "home",
    "content": "<h1>Bienvenue sur notre site</h1>",
    "status": "published",
    "is_homepage": true,
    "language": "fr"
  }'

# 3. Ajouter un service
curl -X POST http://localhost:8000/api/cms_services \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Développement Web",
    "description": "Création de sites web modernes",
    "features": ["Responsive", "SEO", "Performance"],
    "category": "Web",
    "is_featured": true,
    "price": "2500.00"
  }'

# 4. Ajouter un membre de l'équipe
curl -X POST http://localhost:8000/api/cms_team_members \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "full_name": "Jean Dupont",
    "position": "CEO",
    "bio": "20 ans d'\''expérience...",
    "email": "jean@entreprise.com",
    "social_links": {"linkedin": "https://linkedin.com/in/jeandupont"}
  }'

# 5. Envoyer un message de contact (PUBLIC)
curl -X POST http://localhost:8000/api/cms_contact_messages \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Client Potentiel",
    "email": "client@example.com",
    "subject": "Demande de devis",
    "message": "Bonjour, je souhaiterais un devis pour..."
  }'

# 6. Récupérer la homepage (route custom)
curl http://localhost:8000/api/website/homepage

# 7. Récupérer les services featured
curl http://localhost:8000/api/website/services/featured
```

### ✅ Tutoriel 3 Terminé !

**Vous avez maintenant** :
- ✅ Un CMS complet pour gérer les pages
- ✅ Catalogue de services/produits
- ✅ Gestion de l'équipe
- ✅ Formulaire de contact avec validation
- ✅ Routes personnalisées pour le front
- ✅ Support multi-langue
- ✅ 20 endpoints (15 CRUD + 5 custom)

## Patterns Communs

### Pattern 1 : Relations entre modèles

```python
# Stocker l'ID + données dénormalisées pour performance
class Article(BaseFastForgeDocument):
    category_id: PydanticObjectId  # Relation
    category_name: str  # Dénormalisé (évite JOIN)

# Récupérer les données complètes si besoin
async def get_article_with_category(article_id: str):
    article = await Article.get(article_id)
    category = await Category.get(article.category_id)
    return {"article": article, "category": category}
```

### Pattern 2 : Compteurs dénormalisés

```python
# Maintenir des compteurs pour éviter COUNT()
class Category(BaseFastForgeDocument):
    article_count: int = 0

# Mettre à jour avec hooks
class Article(BaseFastForgeDocument):
    @after_event(Insert)
    async def increment_category_count(self):
        category = await Category.get(self.category_id)
        category.article_count += 1
        await category.save()
```

### Pattern 3 : Statuts avec workflow

```python
class Article(BaseFastForgeDocument):
    status: str = "draft"  # draft → review → published → archived

    def can_publish(self, user: UserContext) -> bool:
        """Règles de publication"""
        if user.role >= UserRole.ADMIN:
            return True
        if self.owner_id == user.id and self.status == "draft":
            return True
        return False
```

### Pattern 4 : Soft delete avec cascade

```python
class Article(BaseFastForgeDocument):
    @after_event(Update)
    async def cascade_soft_delete(self):
        """Soft delete des commentaires associés"""
        if not self.is_active:  # Article supprimé
            from app.models.blog.comment import Comment

            comments = await Comment.find({"article_id": self.id}).to_list()
            for comment in comments:
                comment.is_active = False
                await comment.save()
```

### Pattern 5 : Validation métier

```python
@custom_validator(validator_func=validate_stock)
class Book(BaseFastForgeDocument):
    total_copies: int
    available_copies: int

def validate_stock(data: dict) -> dict:
    """Valide que available <= total"""
    if data.get("available_copies", 0) > data.get("total_copies", 0):
        raise ValueError("Available copies cannot exceed total copies")
    return data
```

## Prochaines Étapes

### 1. Ajouter l'authentification frontend

```typescript
// exemple-frontend.ts
const API_URL = "http://localhost:8000";

async function login(email: string, password: string) {
  const response = await fetch(`${API_URL}/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password }),
  });

  const data = await response.json();
  localStorage.setItem("access_token", data.access_token);
  return data;
}

async function fetchWithAuth(url: string) {
  const token = localStorage.getItem("access_token");

  return fetch(url, {
    headers: {
      Authorization: `Bearer ${token}`,
    },
  });
}
```

### 2. Ajouter des validations custom

```python
# app/validators/book.py
from app.core.decorators import custom_validator

@custom_validator(field="isbn", validator_func=...)
async def validate_isbn_unique(isbn: str) -> str:
    """Vérifie l'unicité de l'ISBN"""
    from app.models.library.book import Book

    existing = await Book.find_one({"isbn": isbn})
    if existing:
        raise ValueError(f"ISBN {isbn} already exists")
    return isbn
```

### 3. Ajouter des permissions complexes

```python
@permission_checker("can_borrow_book")
async def can_borrow_book(user: UserContext, resource: BaseFastForgeDocument) -> bool:
    """
    Peut emprunter si :
    - Pas de retard en cours
    - Moins de 5 emprunts actifs
    - Livre disponible
    """
    from app.models.library.borrow import Borrow

    # Vérifier retards
    overdue = await Borrow.find({
        "borrower_id": user.id,
        "is_overdue": True
    }).count()

    if overdue > 0:
        return False

    # Vérifier quota
    active_borrows = await Borrow.find({
        "borrower_id": user.id,
        "status": "active"
    }).count()

    return active_borrows < 5
```

### 4. Configurer la configuration externe (YAML)

```yaml
# config/models.yaml
version: "1.0"

models:
  Article:
    endpoints:
      create:
        rate_limit: 10  # Override
      delete:
        enabled: false  # Désactiver en prod

  Book:
    endpoints:
      create:
        auth_level: "admin"
      list:
        rate_limit: 2000
```

### 5. Ajouter des tests

```python
# tests/test_blog.py
import pytest
from app.models.blog import Article, Category

@pytest.mark.asyncio
async def test_create_article(auth_client):
    """Test de création d'article"""
    response = await auth_client.post("/api/blog_articles", json={
        "title": "Test Article",
        "excerpt": "Excerpt",
        "content": "Content",
        "author_name": "Test",
        "category_id": "..."
    })

    assert response.status_code == 201
    assert response.json()["title"] == "Test Article"
```

### 6. Déployer en production

```bash
# docker-compose.prod.yml
version: '3.8'
services:
  api:
    build: .
    environment:
      - ENVIRONMENT=production
      - DEBUG=false
      - MONGODB_URL=mongodb://prod-mongo:27017/kifekwa
    ports:
      - "8000:8000"

  mongodb:
    image: mongo:7
    volumes:
      - mongo_data:/data/db

  redis:
    image: redis:7-alpine
    volumes:
      - redis_data:/data

volumes:
  mongo_data:
  redis_data:
```

```bash
# Déployer
docker-compose -f docker-compose.prod.yml up -d
```

## Ressources

- **Documentation complète** : [Guides de documentation](.)
  - [Guide des décorateurs](DECORATORS_GUIDE.md)
  - [Guide des permissions](PERMISSIONS_GUIDE.md)
  - [Guide de configuration externe](EXTERNAL_CONFIG_GUIDE.md)
  - [Architecture](ARCHITECTURE.md)

- **Code source** : [GitHub Repository](https://github.com/votre-repo/FastForgeV2)

- **API Documentation** : http://localhost:8000/docs (Swagger UI)

- **Support** : [GitHub Issues](https://github.com/votre-repo/FastForgeV2/issues)

---

**Version** : 1.0
**Dernière mise à jour** : 2025-12-30

**Félicitations !** 🎉 Vous avez terminé les tutoriels quickstart FastForgeV2. Vous êtes maintenant prêt à créer vos propres applications avec génération CRUD automatique.
