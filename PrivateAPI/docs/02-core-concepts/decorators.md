# Guide des Décorateurs FastForgeV2

## Table des matières

1. [Introduction](#introduction)
2. [Décorateurs disponibles](#décorateurs-disponibles)
3. [@crud_model - Génération CRUD automatique](#crud_model---génération-crud-automatique)
4. [@field_visibility - Contrôle de visibilité des champs](#field_visibility---contrôle-de-visibilité-des-champs)
5. [@permission_checker - Permissions personnalisées](#permission_checker---permissions-personnalisées)
6. [@validate_with_pydantic - Validation Pydantic](#validate_with_pydantic---validation-pydantic)
7. [@custom_validator - Validation personnalisée](#custom_validator---validation-personnalisée)
8. [Cas d'usage](#cas-dusage)
9. [Bonnes pratiques](#bonnes-pratiques)
10. [Dépannage](#dépannage)

## Introduction

FastForgeV2 utilise un système de décorateurs Python pour configurer de manière déclarative la génération automatique d'endpoints CRUD, le contrôle d'accès aux champs, les permissions personnalisées et la validation des données. Cette approche permet de :

- **Réduire le code boilerplate** : Pas besoin d'écrire manuellement chaque endpoint CRUD
- **Configuration déclarative** : Tout se configure via des décorateurs au niveau du modèle
- **Séparation des préoccupations** : La logique métier reste séparée de la configuration API
- **Type-safe** : Validation de type complète avec MyPy strict mode

## Décorateurs disponibles

| Décorateur | Fichier | Objectif |
|------------|---------|----------|
| `@crud_model` | [app/core/decorators/model.py](app/core/decorators/model.py) | Génération automatique d'endpoints CRUD |
| `@field_visibility` | [app/core/decorators/field.py](app/core/decorators/field.py) | Contrôle de visibilité des champs par niveau d'accès |
| `@permission_checker` | [app/core/decorators/permission.py](app/core/decorators/permission.py) | Enregistrement de fonctions de permissions personnalisées |
| `@validate_with_pydantic` | [app/core/decorators/validator.py](app/core/decorators/validator.py) | Validation avec schéma Pydantic |
| `@custom_validator` | [app/core/decorators/validator.py](app/core/decorators/validator.py) | Validation personnalisée par champ |

## @crud_model - Génération CRUD automatique

### Description

Le décorateur `@crud_model` est le décorateur principal de FastForgeV2. Il enregistre un modèle dans le `ModelRegistry` et configure la génération automatique d'endpoints CRUD (Create, Read, Update, Delete, List).

### Signature

```python
def crud_model(
    *,
    table_name: str | None = None,
    auth: AuthLevel | dict[CRUDOperation, AuthLevel] = AuthLevel.AUTHENTICATED,
    endpoints: dict[CRUDOperation, bool | EndpointConfig] | None = None,
    soft_delete: bool = True,
    admin_ui: bool = False,
    searchable_fields: list[str] | None = None,
    filterable_fields: list[str] | None = None,
    sortable_fields: list[str] | None = None,
    field_visibility: dict[str, Any] | None = None,
    validators: dict[str, list[Callable]] | None = None,
    metadata: dict[str, Any] | None = None,
) -> Callable[[T], T]:
```

### Paramètres

#### `table_name` (str, optionnel)
- **Description** : Nom de la collection MongoDB
- **Défaut** : `{nom_classe_lowercase}s` (ex: `User` → `users`)
- **Exemple** : `table_name="utilisateurs"`

#### `auth` (AuthLevel | dict, optionnel)
- **Description** : Niveau(x) d'authentification requis
- **Défaut** : `AuthLevel.AUTHENTICATED`
- **Options** :
  - `AuthLevel.PUBLIC` : Pas d'authentification
  - `AuthLevel.AUTHENTICATED` : Token JWT valide requis
  - `AuthLevel.OWNER` : Utilisateur propriétaire de la ressource
  - `AuthLevel.ADMIN` : Rôle admin requis
  - `AuthLevel.CUSTOM` : Fonction de permission personnalisée
- **Peut être** :
  - Un `AuthLevel` unique pour toutes les opérations
  - Un `dict[CRUDOperation, AuthLevel]` pour configurer chaque opération séparément

**Exemple simple (même niveau pour tout)** :
```python
@crud_model(auth=AuthLevel.ADMIN)
class AdminLog(BaseFastForgeDocument):
    message: str
```

**Exemple avancé (niveaux différents)** :
```python
@crud_model(
    auth={
        CRUDOperation.CREATE: AuthLevel.PUBLIC,        # Inscription ouverte
        CRUDOperation.READ: AuthLevel.AUTHENTICATED,   # Lecture authentifiée
        CRUDOperation.UPDATE: AuthLevel.OWNER,         # Mise à jour par le propriétaire
        CRUDOperation.DELETE: AuthLevel.ADMIN,         # Suppression admin uniquement
        CRUDOperation.LIST: AuthLevel.ADMIN,           # Liste admin uniquement
    }
)
class User(BaseFastForgeDocument):
    username: str
    email: EmailStr
```

#### `endpoints` (dict, optionnel)
- **Description** : Configuration fine de chaque endpoint
- **Défaut** : Tous les endpoints activés avec le niveau `auth`
- **Format** : `dict[CRUDOperation, bool | EndpointConfig]`
  - `True/False` : Activer/désactiver l'endpoint
  - `EndpointConfig` : Configuration complète avec rate limiting

**Exemple de désactivation** :
```python
@crud_model(
    endpoints={
        CRUDOperation.CREATE: True,
        CRUDOperation.READ: True,
        CRUDOperation.LIST: True,
        CRUDOperation.UPDATE: False,  # Pas de modification
        CRUDOperation.DELETE: False,  # Pas de suppression
    }
)
class AuditLog(BaseFastForgeDocument):
    """Logs d'audit en lecture seule"""
    message: str
    timestamp: datetime
```

**Exemple avec rate limiting** :
```python
from app.core.registry import EndpointConfig

@crud_model(
    endpoints={
        CRUDOperation.CREATE: EndpointConfig(
            enabled=True,
            auth_level=AuthLevel.ADMIN,
            rate_limit=10,  # 10 requêtes/heure max
        ),
        CRUDOperation.DELETE: EndpointConfig(
            enabled=True,
            auth_level=AuthLevel.ADMIN,
            rate_limit=5,   # 5 requêtes/heure max
        ),
    }
)
class ApiKey(BaseFastForgeDocument):
    key: str
    created_by: str
```

#### `soft_delete` (bool, optionnel)
- **Description** : Activer la suppression logique (soft delete)
- **Défaut** : `True`
- **Comportement** :
  - `True` : Met `is_active=False`, conserve le document
  - `False` : Supprime physiquement le document de MongoDB

**Exemple** :
```python
@crud_model(soft_delete=True)
class User(BaseFastForgeDocument):
    """Les utilisateurs ne sont jamais vraiment supprimés"""
    username: str

@crud_model(soft_delete=False)
class TempSession(BaseFastForgeDocument):
    """Les sessions temporaires sont vraiment supprimées"""
    session_id: str
```

#### `admin_ui` (bool, optionnel)
- **Description** : Générer une interface admin pour ce modèle
- **Défaut** : `False`
- **Note** : Fonctionnalité future, non implémentée actuellement

#### `searchable_fields` (list[str], optionnel)
- **Description** : Champs utilisables pour la recherche full-text
- **Défaut** : `[]`
- **Exemple** : `searchable_fields=["username", "email", "bio"]`

#### `filterable_fields` (list[str], optionnel)
- **Description** : Champs utilisables dans les filtres de requête
- **Défaut** : `[]`
- **Usage** : `GET /api/users?role=admin&is_active=true`

**Exemple** :
```python
@crud_model(
    filterable_fields=["role", "is_active", "created_at", "country"]
)
class User(BaseFastForgeDocument):
    role: UserRole
    is_active: bool
    country: str

# Requêtes possibles :
# GET /api/users?role=admin
# GET /api/users?is_active=true&country=France
```

#### `sortable_fields` (list[str], optionnel)
- **Description** : Champs utilisables pour le tri
- **Défaut** : `[]`
- **Usage** : `GET /api/users?sort_by=created_at&sort_order=desc`

**Exemple** :
```python
@crud_model(
    sortable_fields=["created_at", "updated_at", "username", "email"]
)
class User(BaseFastForgeDocument):
    username: str
    email: EmailStr

# Requêtes possibles :
# GET /api/users?sort_by=created_at&sort_order=desc
# GET /api/users?sort_by=username&sort_order=asc
```

#### `field_visibility` (dict, optionnel)
- **Description** : Configuration de visibilité des champs (rarement utilisé directement)
- **Préférer** : Utiliser le décorateur `@field_visibility` à la place
- **Défaut** : `None`

#### `validators` (dict, optionnel)
- **Description** : Validateurs personnalisés (rarement utilisé directement)
- **Préférer** : Utiliser `@validate_with_pydantic` ou `@custom_validator`
- **Défaut** : `{}`

#### `metadata` (dict, optionnel)
- **Description** : Métadonnées personnalisées arbitraires
- **Défaut** : `{}`
- **Usage** : Stocker des informations supplémentaires pour extensions futures

### Exemples complets

#### Exemple 1 : Configuration minimale

```python
from app.models.base import BaseFastForgeDocument
from app.core.decorators import crud_model

@crud_model()
class Article(BaseFastForgeDocument):
    """
    Configuration par défaut :
    - table_name = "articles"
    - Tous les endpoints activés
    - auth = AUTHENTICATED pour tout
    - soft_delete = True
    """
    title: str
    content: str
    author_id: str

# Endpoints générés :
# POST   /api/articles              (AUTHENTICATED)
# GET    /api/articles/{public_id}  (AUTHENTICATED)
# PUT    /api/articles/{public_id}  (AUTHENTICATED)
# DELETE /api/articles/{public_id}  (AUTHENTICATED)
# GET    /api/articles              (AUTHENTICATED)
```

#### Exemple 2 : Blog avec permissions variées

```python
from app.core.decorators import crud_model, field_visibility
from app.core.enums import CRUDOperation, AuthLevel

@field_visibility(
    public=["title", "excerpt", "author_name", "published_at"],
    users=["content"],
    owner=["draft_content", "view_count"],
    admin=["seo_keywords", "internal_notes"]
)
@crud_model(
    table_name="blog_posts",
    auth={
        CRUDOperation.CREATE: AuthLevel.AUTHENTICATED,  # Tout utilisateur peut créer
        CRUDOperation.READ: AuthLevel.PUBLIC,           # Lecture publique
        CRUDOperation.UPDATE: AuthLevel.OWNER,          # Modification par l'auteur
        CRUDOperation.DELETE: AuthLevel.OWNER,          # Suppression par l'auteur
        CRUDOperation.LIST: AuthLevel.PUBLIC,           # Liste publique
    },
    searchable_fields=["title", "content", "author_name"],
    filterable_fields=["author_id", "category", "published", "published_at"],
    sortable_fields=["created_at", "published_at", "view_count", "title"],
    soft_delete=True
)
class BlogPost(BaseFastForgeDocument):
    title: str = Field(min_length=3, max_length=200)
    excerpt: str = Field(max_length=500)
    content: str
    draft_content: str | None = None
    author_name: str
    author_id: PydanticObjectId
    category: str
    published: bool = False
    published_at: datetime | None = None
    view_count: int = 0
    seo_keywords: list[str] = []
    internal_notes: str | None = None
```

#### Exemple 3 : API Keys avec rate limiting strict

```python
from app.core.registry import EndpointConfig

@crud_model(
    table_name="api_keys",
    endpoints={
        CRUDOperation.CREATE: EndpointConfig(
            enabled=True,
            auth_level=AuthLevel.ADMIN,
            rate_limit=10,  # Max 10 créations/heure
        ),
        CRUDOperation.READ: EndpointConfig(
            enabled=True,
            auth_level=AuthLevel.OWNER,
            rate_limit=100,
        ),
        CRUDOperation.UPDATE: False,  # Pas de modification (recréer)
        CRUDOperation.DELETE: EndpointConfig(
            enabled=True,
            auth_level=AuthLevel.ADMIN,
            rate_limit=5,  # Max 5 suppressions/heure
        ),
        CRUDOperation.LIST: EndpointConfig(
            enabled=True,
            auth_level=AuthLevel.ADMIN,
            rate_limit=50,
        ),
    },
    soft_delete=False,  # Vraie suppression
    filterable_fields=["user_id", "is_active", "created_at"],
    sortable_fields=["created_at"]
)
class ApiKey(BaseFastForgeDocument):
    key: str = Field(min_length=32, max_length=64)
    user_id: PydanticObjectId
    name: str = Field(min_length=3, max_length=100)
    permissions: list[str] = []
    last_used_at: datetime | None = None
```

#### Exemple 4 : Logs en lecture seule

```python
@crud_model(
    table_name="audit_logs",
    endpoints={
        CRUDOperation.CREATE: True,   # Création interne uniquement
        CRUDOperation.READ: True,     # Lecture
        CRUDOperation.LIST: True,     # Liste
        CRUDOperation.UPDATE: False,  # Pas de modification
        CRUDOperation.DELETE: False,  # Pas de suppression
    },
    auth=AuthLevel.ADMIN,  # Tout en admin
    searchable_fields=["message", "user_email"],
    filterable_fields=["level", "category", "user_id", "created_at"],
    sortable_fields=["created_at", "level"],
    soft_delete=False  # Pas de suppression du tout
)
class AuditLog(BaseFastForgeDocument):
    level: str  # INFO, WARNING, ERROR
    category: str  # AUTH, CRUD, PERMISSION
    message: str
    user_id: PydanticObjectId | None = None
    user_email: str | None = None
    ip_address: str | None = None
    user_agent: str | None = None
    metadata: dict[str, Any] = {}
```

### Notes importantes

1. **Ordre des décorateurs** : `@field_visibility` AVANT `@crud_model`
   ```python
   @field_visibility(...)  # 1er
   @crud_model(...)        # 2ème
   class MyModel:
       pass
   ```

2. **Table name par défaut** : Si non spécifié, utilise `{class_name.lower()}s`
   - `User` → `users`
   - `BlogPost` → `blogposts` (⚠️ pas `blog_posts`)
   - **Préférer** : Toujours spécifier explicitement `table_name`

3. **Héritage requis** : La classe doit hériter de `BaseFastForgeDocument`

4. **Enregistrement automatique** : Le modèle est automatiquement enregistré dans `ModelRegistry`

## @field_visibility - Contrôle de visibilité des champs

### Description

Le décorateur `@field_visibility` contrôle quels champs d'un modèle sont visibles selon le niveau d'accès de l'utilisateur. Cela permet de créer différentes "vues" du même document selon qui fait la requête.

### Signature

```python
def field_visibility(
    *,
    public: list[str] | None = None,
    users: list[str] | None = None,
    owner: list[str] | None = None,
    admin: list[str] | None = None,
    groups: dict[str, list[str]] | None = None,
    default: str | None = None,
    strict: bool = False,
) -> Callable[[T], T]:
```

### Paramètres

#### `public` (list[str], optionnel)
- **Description** : Champs visibles par tout le monde (non authentifié)
- **Défaut** : `[]`
- **Exemple** : `public=["username", "bio", "avatar_url"]`

#### `users` (list[str], optionnel)
- **Description** : Champs visibles par les utilisateurs authentifiés
- **Défaut** : `[]`
- **Mode non-strict** : Inclut aussi les champs `public`
- **Mode strict** : Uniquement ces champs

#### `owner` (list[str], optionnel)
- **Description** : Champs visibles par le propriétaire de la ressource
- **Défaut** : `[]`
- **Mode non-strict** : Inclut `public` + `users` + `owner`
- **Mode strict** : Uniquement ces champs

#### `admin` (list[str], optionnel)
- **Description** : Champs visibles par les administrateurs
- **Défaut** : `[]`
- **Mode non-strict** : Inclut tous les champs de tous les niveaux
- **Mode strict** : Uniquement ces champs

#### `groups` (dict[str, list[str]], optionnel)
- **Description** : Champs visibles pour des groupes spécifiques
- **Défaut** : `{}`
- **Format** : `{"nom_groupe": ["champ1", "champ2"]}`
- **Exemple** : `groups={"premium": ["premium_content"], "vip": ["vip_notes"]}`

#### `default` (str, optionnel)
- **Description** : Niveau de visibilité par défaut si non spécifié
- **Options** : `"public"`, `"users"`, `"owner"`, `"admin"`
- **Défaut** : `None`

#### `strict` (bool, optionnel)
- **Description** : Mode de visibilité
- **Défaut** : `False` (hiérarchique)
- **Valeurs** :
  - `False` : Mode hiérarchique - les niveaux supérieurs héritent des inférieurs
  - `True` : Mode strict - chaque niveau voit uniquement ses champs explicites

### Hiérarchie des niveaux (mode non-strict)

```
public (niveau 0)
  ↓ hérite de
users (niveau 1) = public + users
  ↓ hérite de
owner (niveau 2) = public + users + owner
  ↓ hérite de
admin (niveau 3) = public + users + owner + admin
```

### Champs système (toujours visibles)

Ces champs sont automatiquement ajoutés à toutes les réponses :
- `public_id` (UUID)
- `created_at` (datetime)
- `updated_at` (datetime)
- `is_active` (bool)
- `deleted_at` (datetime | None)

### Exemples

#### Exemple 1 : Profil utilisateur avec niveaux hiérarchiques

```python
from app.core.decorators import crud_model, field_visibility

@field_visibility(
    public=["username", "bio", "avatar_url"],
    users=["email", "country"],
    owner=["phone", "birth_date", "private_notes"],
    admin=["ip_addresses", "failed_login_attempts", "is_banned"]
)
@crud_model(table_name="users")
class User(BaseFastForgeDocument):
    # Champs publics
    username: str
    bio: str | None = None
    avatar_url: str | None = None

    # Champs pour utilisateurs authentifiés
    email: EmailStr
    country: str

    # Champs propriétaire uniquement
    phone: str | None = None
    birth_date: datetime | None = None
    private_notes: str | None = None

    # Champs admin uniquement
    ip_addresses: list[str] = []
    failed_login_attempts: int = 0
    is_banned: bool = False

# Exemples de réponses selon le niveau :

# PUBLIC (utilisateur non authentifié) :
{
    "public_id": "550e8400-...",
    "username": "johndoe",
    "bio": "Software developer",
    "avatar_url": "https://...",
    "created_at": "2025-01-01T00:00:00Z",
    "updated_at": "2025-01-01T00:00:00Z"
}

# USERS (utilisateur authentifié, pas propriétaire) :
{
    "public_id": "550e8400-...",
    "username": "johndoe",
    "bio": "Software developer",
    "avatar_url": "https://...",
    "email": "john@example.com",  # ← Nouveau
    "country": "France",           # ← Nouveau
    "created_at": "2025-01-01T00:00:00Z",
    "updated_at": "2025-01-01T00:00:00Z"
}

# OWNER (propriétaire) :
{
    "public_id": "550e8400-...",
    "username": "johndoe",
    "bio": "Software developer",
    "avatar_url": "https://...",
    "email": "john@example.com",
    "country": "France",
    "phone": "+33612345678",         # ← Nouveau
    "birth_date": "1990-01-15",      # ← Nouveau
    "private_notes": "Remember...",  # ← Nouveau
    "created_at": "2025-01-01T00:00:00Z",
    "updated_at": "2025-01-01T00:00:00Z"
}

# ADMIN :
{
    "public_id": "550e8400-...",
    "username": "johndoe",
    "bio": "Software developer",
    "avatar_url": "https://...",
    "email": "john@example.com",
    "country": "France",
    "phone": "+33612345678",
    "birth_date": "1990-01-15",
    "private_notes": "Remember...",
    "ip_addresses": ["192.168.1.1"],  # ← Nouveau
    "failed_login_attempts": 0,        # ← Nouveau
    "is_banned": false,                # ← Nouveau
    "created_at": "2025-01-01T00:00:00Z",
    "updated_at": "2025-01-01T00:00:00Z"
}
```

#### Exemple 2 : Mode strict (pas d'héritage)

```python
@field_visibility(
    public=["title"],
    users=["title", "content"],  # Doit répéter "title"
    owner=["title", "content", "draft_notes"],  # Doit répéter tout
    admin=["title", "content", "draft_notes", "internal_flags"],
    strict=True  # ← Mode strict activé
)
@crud_model(table_name="articles")
class Article(BaseFastForgeDocument):
    title: str
    content: str
    draft_notes: str | None = None
    internal_flags: dict[str, Any] = {}

# En mode strict :
# - PUBLIC voit : title
# - USERS voit : title, content (PAS d'héritage automatique)
# - OWNER voit : title, content, draft_notes
# - ADMIN voit : title, content, draft_notes, internal_flags
```

#### Exemple 3 : Groupes d'utilisateurs

```python
@field_visibility(
    public=["title", "excerpt"],
    users=["content"],
    groups={
        "premium": ["premium_content", "pdf_download_link"],
        "vip": ["vip_notes", "early_access_content"],
        "staff": ["author_notes"]
    }
)
@crud_model(table_name="articles")
class Article(BaseFastForgeDocument):
    title: str
    excerpt: str
    content: str

    # Contenu premium
    premium_content: str | None = None
    pdf_download_link: str | None = None

    # Contenu VIP
    vip_notes: str | None = None
    early_access_content: str | None = None

    # Notes staff
    author_notes: str | None = None

# Utilisateur authentifié + groupe "premium" verra :
# - Champs public : title, excerpt
# - Champs users : content
# - Champs premium : premium_content, pdf_download_link
```

#### Exemple 4 : Validation stricte des champs

```python
@field_visibility(
    public=["username"],
    users=["email", "invalid_field"],  # ← ERREUR !
    strict=True
)
@crud_model(table_name="users")
class User(BaseFastForgeDocument):
    username: str
    email: EmailStr

# Lève ValueError :
# "Invalid fields in 'users' visibility level for model 'User': 'invalid_field'.
#  These fields do not exist in the model.
#  Available fields: username, email, created_at, ..."
```

### Fonction utilitaire : `get_visible_fields()`

Vous pouvez utiliser `get_visible_fields()` pour obtenir programmatiquement les champs visibles :

```python
from app.core.decorators import get_visible_fields
from app.core.registry import FieldVisibilityConfig

config = FieldVisibilityConfig(
    public=["username"],
    users=["email"],
    owner=["phone"],
    admin=["internal_notes"],
)

# Utilisateur public
fields = get_visible_fields(config, access_level="public")
# → {'username', 'public_id', 'created_at', 'updated_at', ...}

# Utilisateur authentifié
fields = get_visible_fields(config, access_level="users")
# → {'username', 'email', 'public_id', 'created_at', 'updated_at', ...}

# Propriétaire
fields = get_visible_fields(config, access_level="users", is_owner=True)
# → {'username', 'email', 'phone', 'public_id', 'created_at', 'updated_at', ...}

# Admin
fields = get_visible_fields(config, is_admin=True)
# → {'username', 'email', 'phone', 'internal_notes', 'public_id', ...}

# Avec groupes
fields = get_visible_fields(
    config,
    access_level="users",
    user_groups=["premium"]
)
```

### Notes importantes

1. **Ordre des décorateurs** : `@field_visibility` doit être AVANT `@crud_model`
2. **Champs système** : Toujours inclus automatiquement (public_id, created_at, etc.)
3. **Validation stricte** : En mode `strict=True`, valide que tous les champs existent
4. **Pas de duplicata** : Chaque champ doit être listé une seule fois par niveau
5. **Hiérarchie** : Par défaut, les niveaux supérieurs héritent des inférieurs

## @permission_checker - Permissions personnalisées

### Description

Le décorateur `@permission_checker` enregistre une fonction de vérification de permissions personnalisée dans le `PermissionCheckerRegistry`. Cette fonction peut ensuite être référencée par son nom dans la configuration d'endpoints avec `AuthLevel.CUSTOM`.

### Signature

```python
def permission_checker(name: str) -> Callable[[F], F]:
```

### Paramètres

#### `name` (str, requis)
- **Description** : Nom unique identifiant cette permission
- **Format** : Chaîne non vide
- **Exemple** : `"team_member"`, `"project_admin"`, `"can_publish"`

### Signature de la fonction de vérification

Votre fonction de permission doit avoir cette signature :

```python
def check_permission(
    user: UserContext,
    resource: BaseFastForgeDocument
) -> bool:
    """
    Vérifie si l'utilisateur a la permission.

    Args:
        user: Contexte de l'utilisateur authentifié
        resource: Document/ressource accédée

    Returns:
        True si permission accordée, False sinon
    """
    # Votre logique ici
    return True  # ou False
```

### Exemples

#### Exemple 1 : Permission basique - Membre d'équipe

```python
from app.core.decorators import permission_checker
from app.core.context.types import UserContext
from app.models.base import BaseFastForgeDocument

@permission_checker("team_member")
def is_team_member(user: UserContext, resource: BaseFastForgeDocument) -> bool:
    """
    Vérifie si l'utilisateur est membre de l'équipe du projet.
    """
    # Vérifier que la ressource a un champ team_member_ids
    if not hasattr(resource, "team_member_ids"):
        return False

    # Vérifier si l'ID de l'utilisateur est dans la liste
    return user.id in resource.team_member_ids


# Utilisation dans un modèle :
from app.core.registry import EndpointConfig
from app.core.enums import AuthLevel, CRUDOperation

@crud_model(
    endpoints={
        CRUDOperation.UPDATE: EndpointConfig(
            enabled=True,
            auth_level=AuthLevel.CUSTOM,
            custom_permission="team_member"  # ← Référence par nom
        ),
    }
)
class Project(BaseFastForgeDocument):
    name: str
    team_member_ids: list[PydanticObjectId]

# Seuls les membres de l'équipe (+ admins) peuvent modifier le projet
```

#### Exemple 2 : Permission complexe - Admin de projet OU admin site

```python
@permission_checker("project_admin")
def is_project_admin(user: UserContext, resource: BaseFastForgeDocument) -> bool:
    """
    Vérifie si l'utilisateur est admin du projet ou admin du site.
    """
    # Les admins du site ont toujours accès
    if user.role >= UserRole.ADMIN:
        return True

    # Sinon, vérifier si admin du projet
    if hasattr(resource, "admin_ids"):
        return user.id in resource.admin_ids

    return False


@crud_model(
    endpoints={
        CRUDOperation.DELETE: EndpointConfig(
            enabled=True,
            auth_level=AuthLevel.CUSTOM,
            custom_permission="project_admin"
        ),
    }
)
class Project(BaseFastForgeDocument):
    name: str
    team_member_ids: list[PydanticObjectId]
    admin_ids: list[PydanticObjectId]
```

#### Exemple 3 : Permission basée sur un statut - Peut publier

```python
@permission_checker("can_publish")
def can_publish_article(user: UserContext, resource: BaseFastForgeDocument) -> bool:
    """
    Vérifie si l'utilisateur peut publier l'article.

    Règles :
    - Admin : toujours
    - Propriétaire : si le statut est "draft"
    - Autre : jamais
    """
    # Admins peuvent toujours publier
    if user.role >= UserRole.ADMIN:
        return True

    # Propriétaire peut publier si c'est encore un brouillon
    if hasattr(resource, "owner_id") and resource.owner_id == user.id:
        return getattr(resource, "status", None) == "draft"

    return False


@crud_model(
    endpoints={
        CRUDOperation.UPDATE: EndpointConfig(
            enabled=True,
            auth_level=AuthLevel.CUSTOM,
            custom_permission="can_publish"
        ),
    }
)
class Article(BaseFastForgeDocument):
    title: str
    content: str
    status: str  # "draft", "published", "archived"
```

#### Exemple 4 : Permission avec vérification async

```python
from app.models.subscription import Subscription

@permission_checker("premium_feature")
async def has_premium_subscription(
    user: UserContext,
    resource: BaseFastForgeDocument
) -> bool:
    """
    Vérifie si l'utilisateur a un abonnement premium actif.
    """
    # Les admins ont toujours accès
    if user.role >= UserRole.ADMIN:
        return True

    # Vérifier l'abonnement dans la base de données
    subscription = await Subscription.find_one({
        "user_id": user.id,
        "is_active": True,
        "tier": {"$in": ["premium", "vip"]}
    })

    return subscription is not None


@crud_model(
    endpoints={
        CRUDOperation.READ: EndpointConfig(
            enabled=True,
            auth_level=AuthLevel.CUSTOM,
            custom_permission="premium_feature"
        ),
    }
)
class PremiumContent(BaseFastForgeDocument):
    title: str
    content: str
    tier_required: str  # "basic", "premium", "vip"
```

#### Exemple 5 : Permission combinée avec plusieurs conditions

```python
from datetime import datetime, timezone

@permission_checker("can_edit_during_window")
def can_edit_during_window(
    user: UserContext,
    resource: BaseFastForgeDocument
) -> bool:
    """
    Vérifie si l'utilisateur peut modifier pendant la fenêtre d'édition.

    Règles :
    - Admin : toujours
    - Propriétaire : dans les 24h après création
    - Autre : jamais
    """
    # Admins peuvent toujours éditer
    if user.role >= UserRole.ADMIN:
        return True

    # Vérifier la propriété
    if not hasattr(resource, "owner_id") or resource.owner_id != user.id:
        return False

    # Vérifier la fenêtre de 24h
    if hasattr(resource, "created_at"):
        elapsed = datetime.now(timezone.utc) - resource.created_at
        return elapsed.total_seconds() < 24 * 3600  # 24 heures

    return False
```

### Récupération programmatique

Vous pouvez récupérer et utiliser les permissions enregistrées :

```python
from app.core.decorators import PermissionCheckerRegistry

# Obtenir le registre singleton
registry = PermissionCheckerRegistry()

# Vérifier si une permission existe
if registry.has_checker("team_member"):
    print("Permission 'team_member' est enregistrée")

# Récupérer une fonction de permission
checker = registry.get_checker("team_member")
if checker:
    # Utiliser la fonction
    has_permission = checker(current_user, document)

# Lister toutes les permissions enregistrées
all_permissions = registry.list_checkers()
print(f"Permissions disponibles : {all_permissions}")

# Désenregistrer une permission (pour tests)
registry.unregister("team_member")

# Nettoyer toutes les permissions (pour tests)
registry.clear()
```

### Notes importantes

1. **Nom unique** : Chaque permission doit avoir un nom unique. Une erreur est levée si on essaie d'enregistrer deux fois le même nom.

2. **Enregistrement au démarrage** : Les permissions sont enregistrées au moment de l'import du module. Assurez-vous que tous les fichiers contenant des `@permission_checker` sont importés au démarrage.

3. **Support async** : Les fonctions de permission peuvent être `async` si elles nécessitent des requêtes en base de données.

4. **Admins par défaut** : Souvent, on donne toujours accès aux admins en début de fonction :
   ```python
   if user.role >= UserRole.ADMIN:
       return True
   ```

5. **Gestion d'erreurs** : Si la fonction lève une exception, l'accès est refusé par défaut. Préférer retourner `False` explicitement.

6. **Tests** : Utilisez `registry.clear()` dans les fixtures de test pour nettoyer entre les tests.

## @validate_with_pydantic - Validation Pydantic

### Description

Le décorateur `@validate_with_pydantic` attache un schéma Pydantic `BaseModel` à un modèle pour validation automatique des données entrantes. Cela permet de réutiliser des schémas de validation existants ou d'ajouter une validation supplémentaire au-delà des annotations de type du modèle.

### Signature

```python
def validate_with_pydantic(schema: type[BaseModel]) -> Callable[[T], T]:
```

### Paramètres

#### `schema` (type[BaseModel], requis)
- **Description** : Classe Pydantic BaseModel utilisée pour la validation
- **Type** : Doit être une sous-classe de `pydantic.BaseModel`
- **Exemple** : Une classe définissant des règles de validation strictes

### Exemples

#### Exemple 1 : Validation stricte pour création d'utilisateur

```python
from pydantic import BaseModel, EmailStr, Field, field_validator
from app.core.decorators import crud_model, validate_with_pydantic

# Définir le schéma de validation
class UserCreateSchema(BaseModel):
    """Schéma de validation stricte pour création d'utilisateur"""

    username: str = Field(
        min_length=3,
        max_length=50,
        pattern=r"^[a-zA-Z0-9_]+$"  # Alphanumérique + underscore uniquement
    )
    email: EmailStr
    password: str = Field(
        min_length=8,
        max_length=128
    )
    age: int = Field(ge=18, le=120)  # Entre 18 et 120 ans

    @field_validator("password")
    @classmethod
    def validate_password_strength(cls, v: str) -> str:
        """Vérifie que le mot de passe contient au moins une majuscule, une minuscule et un chiffre"""
        if not any(c.isupper() for c in v):
            raise ValueError("Password must contain at least one uppercase letter")
        if not any(c.islower() for c in v):
            raise ValueError("Password must contain at least one lowercase letter")
        if not any(c.isdigit() for c in v):
            raise ValueError("Password must contain at least one digit")
        return v


# Appliquer le schéma au modèle
@crud_model(table_name="users")
@validate_with_pydantic(UserCreateSchema)  # ← Validation automatique
class User(BaseFastForgeDocument):
    username: str
    email: str
    password: str
    age: int

# Les données entrantes seront validées avec UserCreateSchema avant création
# POST /api/users avec {"username": "ab", ...} → ERREUR (min 3 chars)
# POST /api/users avec {"password": "simple"} → ERREUR (pas de majuscule/chiffre)
```

#### Exemple 2 : Validation de produit avec prix

```python
from decimal import Decimal

class ProductCreateSchema(BaseModel):
    """Validation pour création de produit"""

    name: str = Field(min_length=3, max_length=200)
    description: str | None = Field(None, max_length=2000)
    price: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    stock: int = Field(ge=0, le=999999)
    category: str = Field(min_length=2)

    @field_validator("price")
    @classmethod
    def validate_reasonable_price(cls, v: Decimal) -> Decimal:
        """Empêche les prix absurdement élevés"""
        if v > Decimal("1000000"):
            raise ValueError("Price cannot exceed 1,000,000")
        return v


@crud_model(table_name="products")
@validate_with_pydantic(ProductCreateSchema)
class Product(BaseFastForgeDocument):
    name: str
    description: str | None = None
    price: Decimal
    stock: int
    category: str
    sold_count: int = 0
```

#### Exemple 3 : Validation avec dépendances entre champs

```python
from datetime import datetime, timezone

class EventCreateSchema(BaseModel):
    """Validation pour création d'événement"""

    title: str = Field(min_length=3, max_length=200)
    start_date: datetime
    end_date: datetime
    max_attendees: int = Field(ge=1, le=10000)

    @field_validator("end_date")
    @classmethod
    def validate_end_after_start(cls, v: datetime, info) -> datetime:
        """Vérifie que la date de fin est après le début"""
        start_date = info.data.get("start_date")
        if start_date and v <= start_date:
            raise ValueError("end_date must be after start_date")
        return v

    @field_validator("start_date")
    @classmethod
    def validate_not_in_past(cls, v: datetime) -> datetime:
        """Vérifie que l'événement n'est pas dans le passé"""
        if v < datetime.now(timezone.utc):
            raise ValueError("Cannot create events in the past")
        return v


@crud_model(table_name="events")
@validate_with_pydantic(EventCreateSchema)
class Event(BaseFastForgeDocument):
    title: str
    start_date: datetime
    end_date: datetime
    max_attendees: int
    current_attendees: int = 0
```

#### Exemple 4 : Validation avec transformation de données

```python
class ArticleCreateSchema(BaseModel):
    """Validation avec normalisation automatique"""

    title: str = Field(min_length=3, max_length=200)
    slug: str | None = None
    content: str = Field(min_length=10)
    tags: list[str] = Field(default_factory=list, max_length=10)

    @field_validator("title")
    @classmethod
    def normalize_title(cls, v: str) -> str:
        """Normalise le titre (trim et capitalise)"""
        return v.strip().title()

    @field_validator("slug")
    @classmethod
    def generate_slug_if_missing(cls, v: str | None, info) -> str:
        """Génère un slug à partir du titre si non fourni"""
        if v is None:
            title = info.data.get("title", "")
            # Conversion simple : lowercase, espaces → tirets
            return title.lower().replace(" ", "-")
        return v.lower().strip()

    @field_validator("tags")
    @classmethod
    def normalize_tags(cls, v: list[str]) -> list[str]:
        """Normalise les tags : lowercase, unique, triés"""
        normalized = [tag.lower().strip() for tag in v]
        return sorted(set(normalized))


@crud_model(table_name="articles")
@validate_with_pydantic(ArticleCreateSchema)
class Article(BaseFastForgeDocument):
    title: str
    slug: str
    content: str
    tags: list[str]
```

### Notes importantes

1. **Ordre des décorateurs** : `@validate_with_pydantic` doit être APRÈS `@crud_model`
   ```python
   @crud_model(...)               # 1er
   @validate_with_pydantic(...)   # 2ème
   class MyModel:
       pass
   ```

2. **Schéma doit être BaseModel** : Le paramètre `schema` doit être une classe héritant de `pydantic.BaseModel`, sinon une `TypeError` est levée.

3. **Validation automatique** : La validation se produit automatiquement lors de la création/mise à jour via les endpoints CRUD générés.

4. **Transformation de données** : Les `@field_validator` peuvent transformer les données (normalisation, génération de valeurs dérivées).

5. **Un seul schéma** : On ne peut attacher qu'un seul schéma Pydantic par modèle. Le dernier décorateur appliqué écrase les précédents.

6. **Erreurs de validation** : Les erreurs Pydantic `ValidationError` sont automatiquement converties en réponses HTTP 422 avec détails.

## @custom_validator - Validation personnalisée

### Description

Le décorateur `@custom_validator` permet d'ajouter des fonctions de validation personnalisées à un modèle ou à des champs spécifiques. Contrairement à `@validate_with_pydantic`, il permet une validation programmatique simple sans créer de schéma Pydantic.

### Signature

```python
def custom_validator(
    *,
    field: str | None = None,
    validator_func: Callable[[Any], Any] | None = None,
) -> Callable[[T], T] | Callable[[Callable[[Any], Any]], Callable[[T], T]]:
```

### Paramètres

#### `field` (str, optionnel)
- **Description** : Nom du champ à valider
- **Défaut** : `None` (valide les données du modèle entier)
- **Exemple** : `field="age"`, `field="email"`

#### `validator_func` (Callable, optionnel)
- **Description** : Fonction de validation à appliquer
- **Requis** : Si utilisé comme décorateur de classe
- **Signature** : `def validate(value: Any) -> Any`
- **Retour** : Valeur validée (peut être modifiée) ou lève `ValueError`

### Modes d'utilisation

#### Mode 1 : Décorateur de classe avec fonction externe

```python
def validate_age(value: int) -> int:
    """Valide que l'âge est dans une plage raisonnable"""
    if value < 18 or value > 120:
        raise ValueError("Age must be between 18 and 120")
    return value

@crud_model(table_name="users")
@custom_validator(field="age", validator_func=validate_age)
class User(BaseFastForgeDocument):
    age: int
```

#### Mode 2 : Décorateur de fonction inline (méthode de classe)

```python
@crud_model(table_name="users")
class User(BaseFastForgeDocument):
    age: int

    @custom_validator(field="age")
    def validate_user_age(value: int) -> int:
        """Valide l'âge de l'utilisateur"""
        if value < 18:
            raise ValueError("Must be 18 or older")
        return value
```

### Exemples

#### Exemple 1 : Validation simple d'un champ

```python
from app.core.decorators import crud_model, custom_validator

def validate_username(value: str) -> str:
    """
    Valide le format du nom d'utilisateur.

    Règles :
    - 3-50 caractères
    - Alphanumérique + underscore uniquement
    - Ne peut pas commencer par un chiffre
    """
    if len(value) < 3 or len(value) > 50:
        raise ValueError("Username must be between 3 and 50 characters")

    if not value.replace("_", "").isalnum():
        raise ValueError("Username can only contain letters, numbers, and underscores")

    if value[0].isdigit():
        raise ValueError("Username cannot start with a number")

    return value.lower()  # Normalise en minuscules


@crud_model(table_name="users")
@custom_validator(field="username", validator_func=validate_username)
class User(BaseFastForgeDocument):
    username: str
    email: EmailStr
```

#### Exemple 2 : Validation avec transformation

```python
def normalize_email(value: str) -> str:
    """
    Normalise et valide l'email.

    - Convertit en minuscules
    - Supprime les espaces
    - Vérifie le format basique
    """
    email = value.strip().lower()

    if "@" not in email or "." not in email.split("@")[1]:
        raise ValueError("Invalid email format")

    return email


@crud_model(table_name="users")
@custom_validator(field="email", validator_func=normalize_email)
class User(BaseFastForgeDocument):
    username: str
    email: str  # Sera normalisé automatiquement
```

#### Exemple 3 : Validation de données complètes du modèle

```python
def validate_event_dates(data: dict[str, Any]) -> dict[str, Any]:
    """
    Valide la cohérence des dates d'un événement.

    Vérifie :
    - end_date > start_date
    - registration_deadline < start_date
    """
    start = data.get("start_date")
    end = data.get("end_date")
    deadline = data.get("registration_deadline")

    if start and end and end <= start:
        raise ValueError("end_date must be after start_date")

    if start and deadline and deadline >= start:
        raise ValueError("registration_deadline must be before start_date")

    return data


@crud_model(table_name="events")
@custom_validator(validator_func=validate_event_dates)  # Pas de field = tout le modèle
class Event(BaseFastForgeDocument):
    title: str
    start_date: datetime
    end_date: datetime
    registration_deadline: datetime
```

#### Exemple 4 : Plusieurs validateurs sur le même champ

```python
def validate_password_length(value: str) -> str:
    """Vérifie la longueur du mot de passe"""
    if len(value) < 8:
        raise ValueError("Password must be at least 8 characters")
    if len(value) > 128:
        raise ValueError("Password must not exceed 128 characters")
    return value


def validate_password_complexity(value: str) -> str:
    """Vérifie la complexité du mot de passe"""
    if not any(c.isupper() for c in value):
        raise ValueError("Password must contain at least one uppercase letter")
    if not any(c.islower() for c in value):
        raise ValueError("Password must contain at least one lowercase letter")
    if not any(c.isdigit() for c in value):
        raise ValueError("Password must contain at least one digit")
    return value


@crud_model(table_name="users")
@custom_validator(field="password", validator_func=validate_password_length)
@custom_validator(field="password", validator_func=validate_password_complexity)
class User(BaseFastForgeDocument):
    username: str
    password: str

# Les validateurs s'exécutent dans l'ordre :
# 1. validate_password_length
# 2. validate_password_complexity
```

#### Exemple 5 : Validation conditionnelle

```python
def validate_parent_consent(data: dict[str, Any]) -> dict[str, Any]:
    """
    Vérifie le consentement parental pour les mineurs.

    Si age < 18, parent_consent doit être True.
    """
    age = data.get("age")
    parent_consent = data.get("parent_consent", False)

    if age is not None and age < 18 and not parent_consent:
        raise ValueError("Users under 18 require parent consent")

    return data


@crud_model(table_name="users")
@custom_validator(validator_func=validate_parent_consent)
class User(BaseFastForgeDocument):
    username: str
    age: int
    parent_consent: bool = False
```

#### Exemple 6 : Validation avec accès à la base de données (async)

```python
async def validate_unique_email(value: str) -> str:
    """
    Vérifie l'unicité de l'email dans la base de données.

    Note: Utilisé principalement pour démonstration.
    En pratique, utilisez unique=True dans Beanie.
    """
    existing_user = await User.find_one({"email": value})

    if existing_user:
        raise ValueError(f"Email {value} is already registered")

    return value


@crud_model(table_name="users")
@custom_validator(field="email", validator_func=validate_unique_email)
class User(BaseFastForgeDocument):
    username: str
    email: str
```

### Validation inline avec méthode de classe

```python
@crud_model(table_name="products")
class Product(BaseFastForgeDocument):
    name: str
    price: float
    discount_percent: int = 0

    @custom_validator(field="price")
    def validate_price_positive(value: float) -> float:
        """Le prix doit être positif"""
        if value <= 0:
            raise ValueError("Price must be greater than 0")
        return value

    @custom_validator(field="discount_percent")
    def validate_discount_range(value: int) -> int:
        """La réduction doit être entre 0 et 100"""
        if value < 0 or value > 100:
            raise ValueError("Discount must be between 0 and 100")
        return value
```

### Notes importantes

1. **Ordre des décorateurs** : `@custom_validator` doit être APRÈS `@crud_model`

2. **Ordre d'exécution** : Les validateurs multiples sur le même champ s'exécutent dans l'ordre de déclaration (de bas en haut dans le code source)

3. **Retour de valeur** : La fonction doit retourner la valeur (potentiellement transformée). Ne pas retourner = `None` sera utilisé

4. **Lever des exceptions** : Utilisez `ValueError` pour signaler une erreur de validation avec message descriptif

5. **Support async** : Les validateurs peuvent être `async` s'ils nécessitent des requêtes en base

6. **Différence avec Pydantic** : Plus léger que `@validate_with_pydantic`, idéal pour des validations simples

7. **Cumul possible** : On peut combiner `@validate_with_pydantic` et `@custom_validator` sur le même modèle

## Cas d'usage

### Cas 1 : Blog avec permissions granulaires

**Contexte** : Système de blog où les articles ont des statuts différents et des permissions variées selon le rôle.

**Exigences** :
- Création d'articles : Utilisateurs authentifiés
- Lecture publique pour articles publiés
- Modifications : Auteur uniquement
- Suppression : Admin uniquement
- Brouillons invisibles aux non-propriétaires
- Statistiques visibles uniquement à l'auteur et aux admins

**Solution** :

```python
from app.core.decorators import crud_model, field_visibility, custom_validator
from app.core.enums import CRUDOperation, AuthLevel
from app.core.registry import EndpointConfig

@field_visibility(
    public=["title", "excerpt", "author_name", "published_at", "view_count"],
    users=["content", "tags", "category"],
    owner=["draft_content", "seo_title", "seo_description", "analytics"],
    admin=["internal_notes", "moderation_flags", "ip_address"]
)
@crud_model(
    table_name="blog_posts",
    auth={
        CRUDOperation.CREATE: AuthLevel.AUTHENTICATED,
        CRUDOperation.READ: AuthLevel.PUBLIC,
        CRUDOperation.UPDATE: AuthLevel.OWNER,
        CRUDOperation.DELETE: AuthLevel.ADMIN,
        CRUDOperation.LIST: AuthLevel.PUBLIC,
    },
    searchable_fields=["title", "content", "tags", "author_name"],
    filterable_fields=["author_id", "category", "status", "published_at", "tags"],
    sortable_fields=["published_at", "view_count", "created_at", "title"],
    soft_delete=True
)
@custom_validator(field="slug", validator_func=lambda slug: slug.lower().strip())
class BlogPost(BaseFastForgeDocument):
    # Informations publiques
    title: str = Field(min_length=3, max_length=200)
    excerpt: str = Field(max_length=500)
    slug: str = Field(min_length=3, max_length=200)
    author_name: str
    author_id: PydanticObjectId
    published_at: datetime | None = None
    view_count: int = 0

    # Informations pour utilisateurs authentifiés
    content: str
    tags: list[str] = []
    category: str

    # Informations propriétaire uniquement
    draft_content: str | None = None
    seo_title: str | None = None
    seo_description: str | None = None
    analytics: dict[str, Any] = {}

    # Informations admin uniquement
    internal_notes: str | None = None
    moderation_flags: list[str] = []
    ip_address: str | None = None

    # Statut
    status: str = "draft"  # draft, published, archived

# Endpoints générés :
# POST   /api/blog_posts              → AUTHENTICATED (tout utilisateur peut créer)
# GET    /api/blog_posts/{id}         → PUBLIC (lecture publique)
# PUT    /api/blog_posts/{id}         → OWNER (auteur ou admin)
# DELETE /api/blog_posts/{id}         → ADMIN
# GET    /api/blog_posts?category=tech&status=published → PUBLIC (liste avec filtres)
```

### Cas 2 : Système de projets avec équipes

**Contexte** : Plateforme de gestion de projets où les utilisateurs peuvent créer des projets et inviter des membres d'équipe.

**Exigences** :
- Création de projets : Utilisateurs authentifiés
- Lecture : Membres de l'équipe uniquement
- Modification : Admins du projet
- Suppression : Propriétaire ou site admin
- Champs sensibles (budget) visibles aux admins uniquement

**Solution** :

```python
from app.core.decorators import permission_checker

# Définir les permissions personnalisées
@permission_checker("project_member")
def is_project_member(user: UserContext, resource: BaseFastForgeDocument) -> bool:
    """Vérifie si l'utilisateur est membre du projet"""
    if user.role >= UserRole.ADMIN:
        return True
    return user.id in resource.member_ids

@permission_checker("project_admin")
def is_project_admin(user: UserContext, resource: BaseFastForgeDocument) -> bool:
    """Vérifie si l'utilisateur est admin du projet"""
    if user.role >= UserRole.ADMIN:
        return True
    return user.id in resource.admin_ids

# Définir le modèle
@field_visibility(
    users=["name", "description", "status", "created_at"],
    owner=["member_ids", "admin_ids", "progress"],
    admin=["budget", "revenue", "profit_margin", "internal_notes"]
)
@crud_model(
    table_name="projects",
    endpoints={
        CRUDOperation.CREATE: EndpointConfig(
            enabled=True,
            auth_level=AuthLevel.AUTHENTICATED,
            rate_limit=20  # Max 20 projets/heure
        ),
        CRUDOperation.READ: EndpointConfig(
            enabled=True,
            auth_level=AuthLevel.CUSTOM,
            custom_permission="project_member"
        ),
        CRUDOperation.UPDATE: EndpointConfig(
            enabled=True,
            auth_level=AuthLevel.CUSTOM,
            custom_permission="project_admin"
        ),
        CRUDOperation.DELETE: EndpointConfig(
            enabled=True,
            auth_level=AuthLevel.OWNER
        ),
        CRUDOperation.LIST: EndpointConfig(
            enabled=True,
            auth_level=AuthLevel.AUTHENTICATED
        ),
    },
    filterable_fields=["status", "owner_id", "created_at"],
    sortable_fields=["created_at", "updated_at", "name"]
)
class Project(BaseFastForgeDocument):
    # Informations basiques
    name: str = Field(min_length=3, max_length=200)
    description: str
    status: str = "active"  # active, completed, archived

    # Membres
    member_ids: list[PydanticObjectId] = []
    admin_ids: list[PydanticObjectId] = []

    # Progression
    progress: int = Field(ge=0, le=100, default=0)

    # Informations financières (admin uniquement)
    budget: Decimal | None = None
    revenue: Decimal | None = None
    profit_margin: Decimal | None = None

    # Notes internes
    internal_notes: str | None = None
```

### Cas 3 : API avec rate limiting strict

**Contexte** : API Keys pour accès programmatique avec quotas stricts.

**Exigences** :
- Création d'API keys : Admin uniquement, max 10/heure
- Lecture : Propriétaire de la clé
- Pas de modification (clés immuables, recréer si besoin)
- Suppression : Admin uniquement, max 5/heure
- Liste : Admin uniquement

**Solution** :

```python
import secrets

def generate_api_key(value: str | None) -> str:
    """Génère une clé API sécurisée si non fournie"""
    if value is None:
        return secrets.token_urlsafe(32)
    return value

@field_visibility(
    owner=["key", "name", "last_used_at", "request_count"],
    admin=["user_id", "created_by", "ip_addresses", "is_active"]
)
@crud_model(
    table_name="api_keys",
    endpoints={
        CRUDOperation.CREATE: EndpointConfig(
            enabled=True,
            auth_level=AuthLevel.ADMIN,
            rate_limit=10
        ),
        CRUDOperation.READ: EndpointConfig(
            enabled=True,
            auth_level=AuthLevel.OWNER
        ),
        CRUDOperation.UPDATE: False,  # Pas de modification
        CRUDOperation.DELETE: EndpointConfig(
            enabled=True,
            auth_level=AuthLevel.ADMIN,
            rate_limit=5
        ),
        CRUDOperation.LIST: EndpointConfig(
            enabled=True,
            auth_level=AuthLevel.ADMIN,
            rate_limit=50
        ),
    },
    filterable_fields=["user_id", "is_active", "created_at"],
    sortable_fields=["created_at", "last_used_at"],
    soft_delete=False  # Vraie suppression
)
@custom_validator(field="key", validator_func=generate_api_key)
class ApiKey(BaseFastForgeDocument):
    key: str
    name: str = Field(min_length=3, max_length=100)
    user_id: PydanticObjectId
    permissions: list[str] = []
    last_used_at: datetime | None = None
    request_count: int = 0
    ip_addresses: list[str] = []
```

### Cas 4 : E-commerce avec contenu premium

**Contexte** : Boutique en ligne avec contenu premium pour abonnés.

**Exigences** :
- Lecture publique des informations de base
- Prix et stock visibles aux utilisateurs authentifiés
- Contenu premium (vidéos, PDFs) visible aux abonnés premium uniquement
- Statistiques de vente visibles aux admins uniquement

**Solution** :

```python
@permission_checker("premium_subscriber")
async def has_premium_subscription(
    user: UserContext,
    resource: BaseFastForgeDocument
) -> bool:
    """Vérifie l'abonnement premium actif"""
    if user.role >= UserRole.ADMIN:
        return True

    from app.models.subscription import Subscription
    subscription = await Subscription.find_one({
        "user_id": user.id,
        "is_active": True,
        "tier": {"$in": ["premium", "vip"]}
    })
    return subscription is not None


@field_visibility(
    public=["name", "description", "thumbnail_url", "category"],
    users=["price", "stock", "images"],
    groups={
        "premium": ["video_url", "pdf_download_url", "source_files"],
        "vip": ["exclusive_content"]
    },
    admin=["cost", "profit_margin", "sold_count", "revenue"]
)
@crud_model(
    table_name="products",
    auth={
        CRUDOperation.CREATE: AuthLevel.ADMIN,
        CRUDOperation.READ: AuthLevel.PUBLIC,
        CRUDOperation.UPDATE: AuthLevel.ADMIN,
        CRUDOperation.DELETE: AuthLevel.ADMIN,
        CRUDOperation.LIST: AuthLevel.PUBLIC,
    },
    searchable_fields=["name", "description", "category"],
    filterable_fields=["category", "price", "stock", "is_available"],
    sortable_fields=["price", "created_at", "sold_count", "name"]
)
class Product(BaseFastForgeDocument):
    # Public
    name: str
    description: str
    thumbnail_url: str
    category: str

    # Utilisateurs authentifiés
    price: Decimal
    stock: int
    images: list[str] = []

    # Premium
    video_url: str | None = None
    pdf_download_url: str | None = None
    source_files: list[str] = []

    # VIP
    exclusive_content: str | None = None

    # Admin
    cost: Decimal
    profit_margin: Decimal
    sold_count: int = 0
    revenue: Decimal = Decimal("0.00")

    is_available: bool = True
```

## Bonnes pratiques

### 1. Ordre des décorateurs

**Règle** : Appliquer les décorateurs dans cet ordre (de haut en bas) :

```python
@field_visibility(...)      # 1. En premier
@crud_model(...)            # 2. Ensuite
@validate_with_pydantic(...)  # 3. Validation Pydantic (optionnel)
@custom_validator(...)      # 4. Validateurs personnalisés (optionnel)
class MyModel(BaseFastForgeDocument):
    pass
```

**Pourquoi ?**
- `@field_visibility` stocke sa config sur la classe avant que `@crud_model` ne l'enregistre
- `@crud_model` doit s'exécuter en premier pour enregistrer le modèle
- Les validateurs s'appliquent après l'enregistrement

### 2. Nommage des tables

**Préférer** : Toujours spécifier explicitement `table_name`

```python
# ✅ BON
@crud_model(table_name="blog_posts")
class BlogPost(BaseFastForgeDocument):
    pass

# ❌ ÉVITER (génère "blogposts", pas "blog_posts")
@crud_model()
class BlogPost(BaseFastForgeDocument):
    pass
```

### 3. Configuration par défaut intelligente

Pour des modèles simples, utiliser la configuration par défaut :

```python
# Configuration minimale pour un modèle standard
@crud_model()
class SimpleModel(BaseFastForgeDocument):
    name: str

# Équivalent à :
@crud_model(
    table_name="simplemodels",  # ⚠️ Pluriel automatique
    auth=AuthLevel.AUTHENTICATED,
    endpoints=None,  # Tous activés
    soft_delete=True
)
```

### 4. Sécurité : Éviter les champs sensibles

**Jamais** exposer de champs sensibles, même en admin :

```python
# ❌ MAUVAIS
@field_visibility(
    admin=["hashed_password", "api_secret"]  # Ne JAMAIS exposer
)

# ✅ BON - Ne pas inclure du tout dans field_visibility
@field_visibility(
    public=["username"],
    admin=["last_login", "failed_attempts"]  # Métadonnées OK
)
class User(BaseFastForgeDocument):
    username: str
    hashed_password: str  # Jamais exposé dans les DTOs
    api_secret: str       # Jamais exposé dans les DTOs
```

### 5. Rate limiting approprié

Ajuster les limites selon le type d'opération :

```python
@crud_model(
    endpoints={
        CRUDOperation.CREATE: EndpointConfig(
            auth_level=AuthLevel.ADMIN,
            rate_limit=10  # Création limitée
        ),
        CRUDOperation.READ: EndpointConfig(
            auth_level=AuthLevel.AUTHENTICATED,
            rate_limit=1000  # Lecture plus permissive
        ),
        CRUDOperation.DELETE: EndpointConfig(
            auth_level=AuthLevel.ADMIN,
            rate_limit=5  # Suppression très limitée
        ),
    }
)
```

### 6. Validation progressive

Combiner validation Pydantic et validateurs personnalisés :

```python
# Schéma Pydantic pour validation structurelle
class UserSchema(BaseModel):
    username: str = Field(min_length=3, max_length=50)
    email: EmailStr
    age: int = Field(ge=18)

# Validateur personnalisé pour logique métier complexe
async def check_unique_username(value: str) -> str:
    existing = await User.find_one({"username": value})
    if existing:
        raise ValueError("Username already taken")
    return value

@crud_model(table_name="users")
@validate_with_pydantic(UserSchema)  # Validation structurelle
@custom_validator(field="username", validator_func=check_unique_username)  # Validation métier
class User(BaseFastForgeDocument):
    username: str
    email: str
    age: int
```

### 7. Documentation des permissions personnalisées

Toujours documenter les permissions avec des docstrings clairs :

```python
@permission_checker("can_approve_post")
def can_approve_blog_post(user: UserContext, resource: BaseFastForgeDocument) -> bool:
    """
    Vérifie si l'utilisateur peut approuver un article de blog.

    Règles d'approbation :
    - Les admins du site peuvent toujours approuver
    - Les éditeurs peuvent approuver si l'article est en statut "review"
    - Les auteurs ne peuvent jamais approuver leurs propres articles

    Args:
        user: Contexte de l'utilisateur authentifié
        resource: Article de blog à approuver

    Returns:
        True si l'utilisateur peut approuver, False sinon
    """
    if user.role >= UserRole.ADMIN:
        return True

    # ... logique métier ...
```

### 8. Utiliser `soft_delete` pour l'audit

Préférer `soft_delete=True` pour conserver l'historique :

```python
# ✅ BON pour données importantes (utilisateurs, transactions)
@crud_model(soft_delete=True)
class User(BaseFastForgeDocument):
    pass

# ✅ OK pour données temporaires (sessions, cache)
@crud_model(soft_delete=False)
class TempSession(BaseFastForgeDocument):
    pass
```

### 9. Filtres et tri cohérents

Exposer les champs logiques pour filtrage et tri :

```python
@crud_model(
    # Filtres = champs avec valeurs discrètes ou dates
    filterable_fields=["status", "category", "author_id", "is_published", "created_at"],

    # Tri = champs numériques, dates, ou texte court
    sortable_fields=["created_at", "updated_at", "view_count", "title"],

    # Recherche = champs texte long
    searchable_fields=["title", "content", "author_name"]
)
class Article(BaseFastForgeDocument):
    title: str
    content: str
    status: str
    category: str
    author_id: str
    author_name: str
    is_published: bool
    view_count: int
```

### 10. Tester les permissions

Toujours tester les différents niveaux d'accès :

```python
# tests/test_permissions.py
async def test_blog_post_visibility():
    """Test que la visibilité des champs fonctionne correctement"""

    # Créer un article
    post = await BlogPost.create(title="Test", content="Content")

    # Public → doit voir seulement titre
    public_response = await client.get(f"/api/blog_posts/{post.public_id}")
    assert "title" in public_response.json()
    assert "content" not in public_response.json()

    # User → doit voir titre + contenu
    user_response = await auth_client.get(f"/api/blog_posts/{post.public_id}")
    assert "title" in user_response.json()
    assert "content" in user_response.json()
    assert "draft_content" not in user_response.json()

    # Owner → doit voir tout sauf admin fields
    owner_response = await owner_client.get(f"/api/blog_posts/{post.public_id}")
    assert "draft_content" in owner_response.json()
    assert "internal_notes" not in owner_response.json()

    # Admin → doit tout voir
    admin_response = await admin_client.get(f"/api/blog_posts/{post.public_id}")
    assert "internal_notes" in admin_response.json()
```

## Dépannage

### Problème 1 : "Model not registered"

**Symptôme** :
```python
ValueError: Model 'User' is not registered in ModelRegistry
```

**Cause** : Le décorateur `@crud_model` n'a pas été appliqué ou le modèle n'a pas été importé.

**Solution** :
1. Vérifier que `@crud_model` est présent sur la classe
2. S'assurer que le fichier du modèle est importé dans `app/main.py`
3. Vérifier l'ordre des décorateurs

```python
# ✅ BON
@crud_model(table_name="users")
class User(BaseFastForgeDocument):
    pass

# app/main.py
from app.models.user import User  # ← Import nécessaire

def get_document_models():
    return [User]
```

### Problème 2 : Champs non visibles malgré la configuration

**Symptôme** : Un champ configuré dans `@field_visibility` n'apparaît pas dans les réponses API.

**Cause** : Le champ n'existe pas dans le modèle ou le nom est mal orthographié.

**Solution** :
Activer la validation stricte pour détecter les erreurs :

```python
@field_visibility(
    public=["usrname"],  # ← Typo !
    strict=True  # ← Active la validation
)
@crud_model(table_name="users")
class User(BaseFastForgeDocument):
    username: str  # ← Nom correct

# Lève ValueError :
# "Invalid fields in 'public' visibility level for model 'User': 'usrname'.
#  These fields do not exist in the model.
#  Available fields: username, ..."
```

### Problème 3 : Permission checker non trouvée

**Symptôme** :
```python
KeyError: 'team_member'
```

**Cause** : Le fichier contenant `@permission_checker` n'a pas été importé au démarrage.

**Solution** :
Créer un fichier `app/core/permissions/__init__.py` et importer toutes les permissions :

```python
# app/core/permissions/project.py
@permission_checker("team_member")
def is_team_member(user, resource):
    return user.id in resource.member_ids

# app/core/permissions/__init__.py
from app.core.permissions.project import is_team_member

# app/main.py
import app.core.permissions  # ← Force l'import au démarrage
```

### Problème 4 : Validation Pydantic échoue silencieusement

**Symptôme** : Les données invalides passent sans erreur.

**Cause** : Le schéma Pydantic n'est pas une sous-classe de `BaseModel`.

**Solution** :
```python
# ❌ MAUVAIS
class UserSchema:  # Pas de BaseModel !
    username: str

# ✅ BON
from pydantic import BaseModel

class UserSchema(BaseModel):
    username: str = Field(min_length=3)
```

### Problème 5 : Ordre des décorateurs incorrect

**Symptôme** : Configuration de `@field_visibility` ignorée.

**Cause** : `@field_visibility` appliqué après `@crud_model`.

**Solution** :
```python
# ❌ MAUVAIS
@crud_model(table_name="users")
@field_visibility(public=["username"])  # ← Trop tard
class User(BaseFastForgeDocument):
    username: str

# ✅ BON
@field_visibility(public=["username"])  # ← Avant @crud_model
@crud_model(table_name="users")
class User(BaseFastForgeDocument):
    username: str
```

### Problème 6 : Rate limiting ne fonctionne pas

**Symptôme** : Les requêtes ne sont pas limitées malgré `rate_limit` configuré.

**Cause** : Redis n'est pas disponible ou non configuré.

**Solution** :
1. Vérifier que Redis est démarré :
   ```bash
   docker-compose ps redis
   ```
2. Vérifier la configuration dans `.env` :
   ```
   REDIS_HOST=localhost
   REDIS_PORT=6379
   ```
3. Consulter les logs au démarrage :
   ```
   INFO: Redis connection successful
   ```

### Problème 7 : Validateur custom ne s'exécute pas

**Symptôme** : Les données invalides passent la validation.

**Cause** : Le validateur ne lève pas `ValueError` ou retourne `None`.

**Solution** :
```python
# ❌ MAUVAIS
def validate_age(value: int) -> None:  # ← Retourne None !
    if value < 18:
        print("Invalid age")  # ← Ne lève pas d'exception

# ✅ BON
def validate_age(value: int) -> int:
    if value < 18:
        raise ValueError("Must be 18 or older")  # ← Exception
    return value  # ← Retourne la valeur
```

### Problème 8 : Endpoints non générés

**Symptôme** : `GET /api/users` retourne 404.

**Cause** : Le router généré n'est pas inclus dans l'application.

**Solution** :
Vérifier que `RouteGenerator` est appelé dans `app/main.py` :

```python
# app/main.py
from app.api.generator.route_generator import RouteGenerator
from app.core.registry import ModelRegistry

def create_application() -> FastAPI:
    app = FastAPI()

    # Générer les routes CRUD pour tous les modèles enregistrés
    registry = ModelRegistry()
    for model_name in registry.all_models().keys():
        router = RouteGenerator.generate_crud_routes(model_name)
        app.include_router(router, prefix="/api", tags=[model_name])

    return app
```

### Problème 9 : Champs système manquants

**Symptôme** : `public_id`, `created_at` absents des réponses.

**Cause** : Utilisation de `include_system_fields=False` dans `get_visible_fields()`.

**Solution** :
Les champs système sont automatiquement ajoutés par défaut. Si vous les excluez manuellement, ne le faites pas :

```python
# ❌ MAUVAIS
fields = get_visible_fields(config, include_system_fields=False)

# ✅ BON (défaut)
fields = get_visible_fields(config)  # include_system_fields=True par défaut
```

### Problème 10 : Soft delete ne fonctionne pas

**Symptôme** : Les documents sont vraiment supprimés de MongoDB malgré `soft_delete=True`.

**Cause** : Vérifier l'implémentation de la méthode DELETE dans le route generator.

**Solution** :
S'assurer que la configuration est correcte :

```python
@crud_model(
    soft_delete=True  # ← Doit être True
)
class User(BaseFastForgeDocument):
    pass

# Vérifier que BaseFastForgeDocument a la méthode soft_delete :
# app/models/base.py
class BaseFastForgeDocument(Document):
    async def soft_delete(self, deleted_by: PydanticObjectId) -> None:
        self.is_active = False
        self.deleted_at = datetime.utcnow()
        self.deleted_by = deleted_by
        await self.save()
```

---

## Références

- **Code source des décorateurs** : [app/core/decorators/](app/core/decorators/)
- **Documentation architecture** : [ARCHITECTURE.md](ARCHITECTURE.md)
- **Guide utilisateur principal** : [CLAUDE.md](../CLAUDE.md)
- **Tests des décorateurs** : [tests/unit/test_decorators.py](tests/unit/test_decorators.py)

---

**Version** : 1.0
**Dernière mise à jour** : 2025-12-30
