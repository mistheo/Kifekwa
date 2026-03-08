# Guide des Permissions FastForgeV2

## Table des matières

1. [Introduction](#introduction)
2. [Vue d'ensemble du système](#vue-densemble-du-système)
3. [Matrice des Auth Levels](#matrice-des-auth-levels)
4. [Hiérarchie des rôles utilisateurs](#hiérarchie-des-rôles-utilisateurs)
5. [Auth Levels détaillés](#auth-levels-détaillés)
6. [Permissions personnalisées](#permissions-personnalisées)
7. [Groupes et permissions de groupe](#groupes-et-permissions-de-groupe)
8. [Exemples complexes](#exemples-complexes)
9. [Combinaison de permissions](#combinaison-de-permissions)
10. [Dépendances FastAPI](#dépendances-fastapi)
11. [Bonnes pratiques](#bonnes-pratiques)
12. [Dépannage](#dépannage)

## Introduction

FastForgeV2 implémente un système de permissions multi-niveaux qui combine :

- **Auth Levels** : Niveaux d'authentification pour les opérations CRUD
- **User Roles** : Rôles hiérarchiques des utilisateurs (GUEST → USER → ADMIN → SUPER_ADMIN)
- **Ownership** : Vérification de propriété des ressources
- **Custom Permissions** : Logique de permissions personnalisée
- **Group Permissions** : Permissions basées sur l'appartenance à des groupes

Ce système permet un contrôle d'accès fin et flexible adapté à tous les cas d'usage.

## Vue d'ensemble du système

### Architecture des permissions

```
┌─────────────────────────────────────────────────────────┐
│           Flux de vérification des permissions          │
├─────────────────────────────────────────────────────────┤
│                                                          │
│  1. Requête HTTP entrante                               │
│           ↓                                              │
│  2. AuthenticationMiddleware                            │
│       - Extrait le token JWT                            │
│       - Valide le token                                 │
│       - Crée UserContext                                │
│       - Injecte dans contextvars                        │
│           ↓                                              │
│  3. Route Handler                                       │
│       - Vérifie AuthLevel de l'endpoint                 │
│       - Applique dépendances FastAPI                    │
│           ↓                                              │
│  4. Vérification Permission                             │
│       ┌─────────────┬─────────────┬──────────────┐      │
│       │   PUBLIC    │ AUTHENTICATED│   OWNER     │      │
│       │  Pas de     │   Token JWT  │  Propriété  │      │
│       │  contrôle   │   valide     │   vérifiée  │      │
│       └─────────────┴─────────────┴──────────────┘      │
│       ┌──────────────┬──────────────────────────┐       │
│       │    ADMIN     │        CUSTOM             │       │
│       │  Rôle admin  │  Fonction personnalisée   │       │
│       └──────────────┴──────────────────────────┘       │
│           ↓                                              │
│  5. Accès autorisé → Traitement                         │
│     OU                                                   │
│     Accès refusé → HTTP 401/403                         │
│                                                          │
└─────────────────────────────────────────────────────────┘
```

### Composants du système

1. **AuthLevel** (Enum) : Niveaux de sécurité pour les endpoints
2. **UserRole** (Enum) : Rôles hiérarchiques des utilisateurs
3. **UserContext** (Dataclass) : Contexte de l'utilisateur authentifié
4. **PermissionChecker** : Fonctions de vérification personnalisées
5. **Dependencies FastAPI** : Injection de dépendances pour l'auth

## Matrice des Auth Levels

### Tableau de comparaison

| Auth Level | Authentification | Vérification Rôle | Vérification Propriété | Fonction Custom | Cas d'usage |
|------------|------------------|-------------------|------------------------|-----------------|-------------|
| **PUBLIC** | ❌ Non | ❌ Non | ❌ Non | ❌ Non | Pages publiques, blog, catalogue produits |
| **AUTHENTICATED** | ✅ Oui | ❌ Non | ❌ Non | ❌ Non | Profil utilisateur, dashboard, contenu membres |
| **OWNER** | ✅ Oui | ❌ Non | ✅ Oui | ❌ Non | Modifier son profil, supprimer son compte |
| **ADMIN** | ✅ Oui | ✅ Oui (Admin) | ❌ Non | ❌ Non | Gestion utilisateurs, configuration système |
| **CUSTOM** | ✅ Oui | Variable | Variable | ✅ Oui | Permissions complexes, équipes, groupes |

### Matrice d'accès par opération

| Opération CRUD | PUBLIC | AUTHENTICATED | OWNER | ADMIN | Recommandation |
|----------------|--------|---------------|-------|-------|----------------|
| **CREATE** | Inscription | Créer contenu | N/A | Créer users | AUTHENTICATED ou ADMIN |
| **READ** | Blog public | Voir profils | Voir son profil complet | Voir tout | PUBLIC ou AUTHENTICATED |
| **UPDATE** | N/A | Modifier son contenu | Modifier ses données | Modifier tout | OWNER ou ADMIN |
| **DELETE** | N/A | Rarement | Supprimer son compte | Supprimer tout | ADMIN (sauf auto-delete) |
| **LIST** | Liste publique | Liste filtrée | Ses ressources | Liste complète | AUTHENTICATED ou ADMIN |

### Matrice de compatibilité Opération × Rôle

| Opération | UserRole.GUEST | UserRole.USER | UserRole.ADMIN | UserRole.SUPER_ADMIN |
|-----------|----------------|---------------|----------------|----------------------|
| CREATE | PUBLIC | AUTHENTICATED | ADMIN | Tous niveaux |
| READ | PUBLIC | AUTHENTICATED | Tous niveaux | Tous niveaux |
| UPDATE | ❌ | OWNER | ADMIN | Tous niveaux |
| DELETE | ❌ | ❌ (sauf owner) | ADMIN | Tous niveaux |
| LIST | PUBLIC | AUTHENTICATED | Tous niveaux | Tous niveaux |

## Hiérarchie des rôles utilisateurs

### UserRole Enum

```python
class UserRole(str, Enum):
    """
    Hiérarchie : GUEST < USER < ADMIN < SUPER_ADMIN
    """
    GUEST = "guest"             # Niveau 1
    USER = "user"               # Niveau 2
    ADMIN = "admin"             # Niveau 3
    SUPER_ADMIN = "super_admin" # Niveau 4
```

### Comparaison hiérarchique

```python
# Les rôles sont comparables
UserRole.ADMIN > UserRole.USER           # True
UserRole.USER >= UserRole.GUEST          # True
UserRole.SUPER_ADMIN >= UserRole.ADMIN   # True

# Vérification de permission
UserRole.ADMIN.has_permission(UserRole.USER)        # True (admin peut faire ce que user fait)
UserRole.USER.has_permission(UserRole.ADMIN)        # False (user ne peut pas faire admin)

# Niveaux numériques
UserRole.GUEST.level        # 1
UserRole.USER.level         # 2
UserRole.ADMIN.level        # 3
UserRole.SUPER_ADMIN.level  # 4
```

### Tableau des privilèges

| Rôle | Niveau | Privilèges | Cas d'usage |
|------|--------|------------|-------------|
| **GUEST** | 1 | - Accès public uniquement<br>- Pas d'endpoints protégés<br>- Lecture seule | Visiteurs non inscrits, démonstration |
| **USER** | 2 | - Tout de GUEST<br>- Endpoints AUTHENTICATED<br>- Modifier ses propres ressources<br>- Créer du contenu | Utilisateurs standard authentifiés |
| **ADMIN** | 3 | - Tout de USER<br>- Endpoints ADMIN<br>- Gérer d'autres utilisateurs<br>- Modifier toutes ressources | Administrateurs, modérateurs |
| **SUPER_ADMIN** | 4 | - Tout de ADMIN<br>- Accès système complet<br>- Configuration globale<br>- Bypass toutes permissions | Administrateurs système |

### Matrice d'héritage des permissions

```
SUPER_ADMIN (niveau 4)
    │
    ├─ Toutes les permissions de ADMIN
    ├─ Accès système complet
    └─ Configuration globale
         │
       ADMIN (niveau 3)
         │
         ├─ Toutes les permissions de USER
         ├─ Gestion des utilisateurs
         ├─ Modification de toutes ressources
         └─ Accès aux endpoints admin
              │
            USER (niveau 2)
              │
              ├─ Toutes les permissions de GUEST
              ├─ Modification de ses ressources
              ├─ Création de contenu
              └─ Accès aux endpoints authentifiés
                   │
                 GUEST (niveau 1)
                   │
                   └─ Accès public uniquement
```

## Auth Levels détaillés

### 1. PUBLIC

**Description** : Aucune authentification requise, accessible à tous.

**Vérifications** : Aucune

**Codes HTTP** :
- ✅ 200/201 : Succès
- ❌ Jamais de 401/403

**Exemples d'usage** :

```python
from app.core.decorators import crud_model
from app.core.enums import CRUDOperation, AuthLevel

@crud_model(
    auth={
        CRUDOperation.READ: AuthLevel.PUBLIC,   # Lecture publique
        CRUDOperation.LIST: AuthLevel.PUBLIC,   # Liste publique
    }
)
class BlogPost(BaseFastForgeDocument):
    title: str
    content: str
    published: bool

# Endpoints générés :
# GET /api/blog_posts/{id}  → PUBLIC (tout le monde)
# GET /api/blog_posts        → PUBLIC (tout le monde)
```

**Cas d'usage** :
- Pages de blog
- Catalogue de produits
- Documentation publique
- Landing pages
- API publiques

**⚠️ Attention** :
- Ne pas exposer de données sensibles
- Attention au scraping/crawling
- Implémenter rate limiting même pour PUBLIC
- Utiliser field_visibility pour limiter les champs exposés

```python
@field_visibility(
    public=["title", "excerpt", "author_name"]  # Limité
    # Pas "content" complet, pas "draft_content", etc.
)
```

### 2. AUTHENTICATED

**Description** : Utilisateur authentifié requis (token JWT valide).

**Vérifications** :
1. Token JWT présent dans header `Authorization: Bearer <token>`
2. Token valide (signature, expiration)
3. Token pas blacklisté (vérification Redis)
4. UserContext créé et injecté

**Codes HTTP** :
- ✅ 200/201 : Succès
- ❌ 401 : Token manquant, invalide ou expiré

**Exemples d'usage** :

```python
@crud_model(
    auth={
        CRUDOperation.CREATE: AuthLevel.AUTHENTICATED,  # Tout user peut créer
        CRUDOperation.READ: AuthLevel.AUTHENTICATED,    # Lecture auth
        CRUDOperation.LIST: AuthLevel.AUTHENTICATED,    # Liste auth
    }
)
class UserProfile(BaseFastForgeDocument):
    bio: str
    interests: list[str]

# Endpoints générés :
# POST /api/user_profiles       → AUTHENTICATED (token requis)
# GET  /api/user_profiles/{id}  → AUTHENTICATED (token requis)
```

**Cas d'usage** :
- Dashboard utilisateur
- Profil utilisateur
- Contenu réservé membres
- Forums privés
- API protégées

**Exemple de requête** :

```bash
# Sans token → 401
curl http://localhost:8000/api/user_profiles

# Avec token → 200
curl -H "Authorization: Bearer eyJhbGc..." \
     http://localhost:8000/api/user_profiles
```

### 3. OWNER

**Description** : L'utilisateur doit être le propriétaire de la ressource.

**Vérifications** :
1. Token JWT valide (AUTHENTICATED)
2. Récupération de la ressource
3. Comparaison `user.id == resource.owner_id`
4. OU `user.role >= UserRole.ADMIN` (admins bypass)

**Codes HTTP** :
- ✅ 200/201 : Succès (propriétaire ou admin)
- ❌ 401 : Non authentifié
- ❌ 403 : Authentifié mais pas propriétaire
- ❌ 404 : Ressource inexistante

**Exemples d'usage** :

```python
@crud_model(
    auth={
        CRUDOperation.UPDATE: AuthLevel.OWNER,  # Seul le proprio peut modifier
        CRUDOperation.DELETE: AuthLevel.OWNER,  # Seul le proprio peut supprimer
    }
)
class UserSettings(BaseFastForgeDocument):
    email_notifications: bool
    privacy_level: str

# Endpoints générés :
# PUT    /api/user_settings/{id} → OWNER (proprio ou admin)
# DELETE /api/user_settings/{id} → OWNER (proprio ou admin)
```

**Logique de vérification** :

```python
# app/core/deps.py
def create_ownership_verifier(resource_getter: Callable):
    async def verify_ownership(public_id: UUID, user: UserContext):
        resource = await resource_getter(public_id)

        if not resource:
            raise HTTPException(404, "Resource not found")

        # Admin bypass
        if user.role >= UserRole.ADMIN:
            return resource

        # Ownership check
        if resource.owner_id != user.id:
            raise HTTPException(403, "You don't own this resource")

        return resource

    return verify_ownership
```

**Cas d'usage** :
- Modifier son profil
- Supprimer son compte
- Gérer ses paramètres
- Modifier ses posts/articles
- Supprimer ses fichiers

**Exemple de requête** :

```bash
# User ID 123 essaie de modifier ressource de User ID 456 → 403
curl -X PUT -H "Authorization: Bearer <token_user_123>" \
     http://localhost:8000/api/user_settings/<id_owned_by_456>

# User ID 123 modifie sa propre ressource → 200
curl -X PUT -H "Authorization: Bearer <token_user_123>" \
     http://localhost:8000/api/user_settings/<id_owned_by_123>

# Admin modifie n'importe quelle ressource → 200 (bypass)
curl -X PUT -H "Authorization: Bearer <token_admin>" \
     http://localhost:8000/api/user_settings/<any_id>
```

### 4. ADMIN

**Description** : L'utilisateur doit avoir le rôle ADMIN ou SUPER_ADMIN.

**Vérifications** :
1. Token JWT valide (AUTHENTICATED)
2. `user.role >= UserRole.ADMIN`

**Codes HTTP** :
- ✅ 200/201 : Succès (admin)
- ❌ 401 : Non authentifié
- ❌ 403 : Authentifié mais pas admin

**Exemples d'usage** :

```python
@crud_model(
    auth={
        CRUDOperation.CREATE: AuthLevel.ADMIN,  # Seuls admins créent
        CRUDOperation.DELETE: AuthLevel.ADMIN,  # Seuls admins suppriment
        CRUDOperation.LIST: AuthLevel.ADMIN,    # Seuls admins listent
    }
)
class User(BaseFastForgeDocument):
    username: str
    email: EmailStr
    role: UserRole

# Endpoints générés :
# POST   /api/users     → ADMIN (création réservée admins)
# DELETE /api/users/{id} → ADMIN (suppression réservée admins)
# GET    /api/users     → ADMIN (liste réservée admins)
```

**Cas d'usage** :
- Gestion des utilisateurs
- Configuration système
- Opérations sensibles (suppression)
- Accès aux statistiques globales
- Modération

**Exemple de requête** :

```bash
# User normal → 403
curl -X DELETE -H "Authorization: Bearer <token_user>" \
     http://localhost:8000/api/users/123

# Admin → 200
curl -X DELETE -H "Authorization: Bearer <token_admin>" \
     http://localhost:8000/api/users/123
```

### 5. CUSTOM

**Description** : Logique de permission personnalisée via une fonction.

**Vérifications** :
1. Token JWT valide (AUTHENTICATED)
2. Exécution de la fonction de permission personnalisée
3. Retour `True` = accès autorisé, `False` = accès refusé

**Codes HTTP** :
- ✅ 200/201 : Succès (permission accordée)
- ❌ 401 : Non authentifié
- ❌ 403 : Permission refusée par fonction custom

**Exemples d'usage** :

```python
from app.core.decorators import permission_checker, crud_model
from app.core.registry import EndpointConfig

# 1. Définir la fonction de permission
@permission_checker("team_member")
def is_team_member(user: UserContext, resource: BaseFastForgeDocument) -> bool:
    """Vérifie si l'utilisateur est membre de l'équipe"""
    if user.role >= UserRole.ADMIN:
        return True  # Admins bypass

    return user.id in resource.team_member_ids

# 2. Utiliser dans le modèle
@crud_model(
    endpoints={
        CRUDOperation.UPDATE: EndpointConfig(
            enabled=True,
            auth_level=AuthLevel.CUSTOM,
            custom_permission="team_member"  # ← Référence par nom
        )
    }
)
class Project(BaseFastForgeDocument):
    name: str
    team_member_ids: list[str]

# Endpoint généré :
# PUT /api/projects/{id} → CUSTOM (vérifie is_team_member)
```

**Cas d'usage** :
- Permissions basées sur l'équipe
- Permissions basées sur le groupe
- Logique métier complexe
- Permissions temporelles (fenêtre d'édition)
- Permissions conditionnelles

**Voir section** : [Permissions personnalisées](#permissions-personnalisées)

## Permissions personnalisées

### Création d'une permission

#### Étape 1 : Définir la fonction

```python
# app/permissions/project.py
from app.core.decorators import permission_checker
from app.core.context.types import UserContext, UserRole
from app.models.base import BaseFastForgeDocument

@permission_checker("project_member")
def is_project_member(
    user: UserContext,
    resource: BaseFastForgeDocument
) -> bool:
    """
    Vérifie si l'utilisateur est membre du projet.

    Règles :
    - Admin : accès autorisé
    - Membre : user.id in resource.member_ids
    - Autre : accès refusé
    """
    # Admins bypass toujours
    if user.role >= UserRole.ADMIN:
        return True

    # Vérifier membership
    if not hasattr(resource, "member_ids"):
        return False

    return user.id in resource.member_ids
```

**Signature requise** :
```python
def permission_checker_function(
    user: UserContext,
    resource: BaseFastForgeDocument
) -> bool:
    """
    Args:
        user: Contexte de l'utilisateur authentifié
        resource: Ressource accédée

    Returns:
        True si permission accordée, False sinon
    """
```

#### Étape 2 : Enregistrer la permission

```python
# app/permissions/__init__.py
from app.permissions.project import is_project_member

# Les permissions sont auto-enregistrées via @permission_checker
# Importer pour assurer l'enregistrement au démarrage
```

#### Étape 3 : Utiliser dans un modèle

```python
from app.core.registry import EndpointConfig
from app.core.enums import AuthLevel

@crud_model(
    endpoints={
        CRUDOperation.READ: EndpointConfig(
            enabled=True,
            auth_level=AuthLevel.CUSTOM,
            custom_permission="project_member"
        ),
        CRUDOperation.UPDATE: EndpointConfig(
            enabled=True,
            auth_level=AuthLevel.CUSTOM,
            custom_permission="project_admin"  # Autre permission
        )
    }
)
class Project(BaseFastForgeDocument):
    name: str
    member_ids: list[str]
    admin_ids: list[str]
```

### Exemples de permissions personnalisées

#### Exemple 1 : Permission basée sur l'équipe

```python
@permission_checker("team_admin")
def is_team_admin(user: UserContext, resource: BaseFastForgeDocument) -> bool:
    """
    Vérifie si l'utilisateur est admin de l'équipe.

    Admin du site : bypass
    Admin de l'équipe : user.id in resource.admin_ids
    """
    if user.role >= UserRole.ADMIN:
        return True

    if not hasattr(resource, "admin_ids"):
        return False

    return user.id in resource.admin_ids
```

#### Exemple 2 : Permission temporelle

```python
from datetime import datetime, timezone, timedelta

@permission_checker("can_edit_within_24h")
def can_edit_within_24h(user: UserContext, resource: BaseFastForgeDocument) -> bool:
    """
    Permet la modification dans les 24h après création.

    Admin : bypass
    Propriétaire : dans les 24h après created_at
    Autre : refusé
    """
    # Admin bypass
    if user.role >= UserRole.ADMIN:
        return True

    # Vérifier ownership
    if not hasattr(resource, "owner_id") or resource.owner_id != user.id:
        return False

    # Vérifier fenêtre temporelle
    if not hasattr(resource, "created_at"):
        return False

    elapsed = datetime.now(timezone.utc) - resource.created_at
    return elapsed < timedelta(hours=24)
```

#### Exemple 3 : Permission basée sur le statut

```python
@permission_checker("can_publish")
def can_publish_article(user: UserContext, resource: BaseFastForgeDocument) -> bool:
    """
    Permet de publier un article.

    Admin : toujours
    Auteur : si status == "draft"
    Autre : jamais
    """
    if user.role >= UserRole.ADMIN:
        return True

    # Vérifier ownership
    if not hasattr(resource, "owner_id") or resource.owner_id != user.id:
        return False

    # Vérifier status
    if not hasattr(resource, "status"):
        return False

    # Seulement si encore en draft
    return resource.status == "draft"
```

#### Exemple 4 : Permission avec vérification async

```python
@permission_checker("has_active_subscription")
async def has_active_subscription(
    user: UserContext,
    resource: BaseFastForgeDocument
) -> bool:
    """
    Vérifie l'abonnement premium actif.

    Admin : bypass
    User : abonnement actif requis
    """
    if user.role >= UserRole.ADMIN:
        return True

    from app.models.subscription import Subscription

    # Requête async en base
    subscription = await Subscription.find_one({
        "user_id": user.id,
        "is_active": True,
        "tier": {"$in": ["premium", "vip"]}
    })

    return subscription is not None
```

#### Exemple 5 : Permission combinée

```python
@permission_checker("project_collaborator")
def is_project_collaborator(
    user: UserContext,
    resource: BaseFastForgeDocument
) -> bool:
    """
    Vérifie si l'utilisateur est collaborateur (membre OU admin).

    Admin site : bypass
    Admin projet : user.id in admin_ids
    Membre projet : user.id in member_ids
    """
    if user.role >= UserRole.ADMIN:
        return True

    # Admin du projet
    if hasattr(resource, "admin_ids") and user.id in resource.admin_ids:
        return True

    # Membre du projet
    if hasattr(resource, "member_ids") and user.id in resource.member_ids:
        return True

    return False
```

## Groupes et permissions de groupe

### GroupAuthLevel Enum

```python
class GroupAuthLevel(Enum):
    """Niveaux d'auth basés sur les groupes"""
    GROUP_MEMBER = "group_member"  # Membre du groupe
    GROUP_ADMIN = "group_admin"    # Admin du groupe
    GROUP_OWNER = "group_owner"    # Propriétaire du groupe
```

### Modèle de groupe

```python
from app.core.enums import GroupAuthLevel

class GroupRole(str, Enum):
    """Rôles dans un groupe"""
    MEMBER = "member"    # Niveau 1
    ADMIN = "admin"      # Niveau 2
    OWNER = "owner"      # Niveau 3

class GroupMembership(BaseFastForgeDocument):
    """Association utilisateur ↔ groupe"""
    group_id: PydanticObjectId
    user_id: PydanticObjectId
    role: GroupRole

class Group(BaseFastForgeDocument):
    """Groupe d'utilisateurs"""
    name: str
    description: str
    owner_id: PydanticObjectId
```

### Permission basée sur le groupe

```python
@permission_checker("group_admin")
async def is_group_admin(
    user: UserContext,
    resource: BaseFastForgeDocument
) -> bool:
    """
    Vérifie si l'utilisateur est admin du groupe de la ressource.
    """
    # Admin site bypass
    if user.role >= UserRole.ADMIN:
        return True

    # Vérifier que la ressource appartient à un groupe
    if not hasattr(resource, "group_id"):
        return False

    from app.models.group import GroupMembership, GroupRole

    # Récupérer le membership
    membership = await GroupMembership.find_one({
        "group_id": resource.group_id,
        "user_id": user.id
    })

    if not membership:
        return False

    # Vérifier le rôle (admin ou owner)
    return membership.role in {GroupRole.ADMIN, GroupRole.OWNER}
```

### Utilisation

```python
@crud_model(
    endpoints={
        CRUDOperation.CREATE: EndpointConfig(
            auth_level=AuthLevel.CUSTOM,
            custom_permission="group_member"  # Membre suffit pour créer
        ),
        CRUDOperation.UPDATE: EndpointConfig(
            auth_level=AuthLevel.CUSTOM,
            custom_permission="group_admin"  # Admin requis pour modifier
        ),
        CRUDOperation.DELETE: EndpointConfig(
            auth_level=AuthLevel.CUSTOM,
            custom_permission="group_owner"  # Owner requis pour supprimer
        )
    }
)
class GroupResource(BaseFastForgeDocument):
    """Ressource appartenant à un groupe"""
    group_id: PydanticObjectId
    name: str
    data: dict
```

## Exemples complexes

### Exemple 1 : Système de blog multi-niveaux

```python
# Permissions personnalisées
@permission_checker("can_moderate")
def can_moderate_post(user: UserContext, resource: BaseFastForgeDocument) -> bool:
    """Modérateurs ou admins peuvent modérer"""
    if user.role >= UserRole.ADMIN:
        return True

    # Vérifier si user est modérateur
    if hasattr(user, "is_moderator") and user.is_moderator:
        return True

    return False

@permission_checker("can_publish")
def can_publish_post(user: UserContext, resource: BaseFastForgeDocument) -> bool:
    """
    Publier un article :
    - Admin : toujours
    - Auteur : si status == draft
    - Modérateur : si status == review
    """
    if user.role >= UserRole.ADMIN:
        return True

    status = getattr(resource, "status", None)

    # Auteur peut publier son draft
    if resource.owner_id == user.id and status == "draft":
        return True

    # Modérateur peut publier après review
    if hasattr(user, "is_moderator") and user.is_moderator and status == "review":
        return True

    return False

# Modèle
@field_visibility(
    public=["title", "excerpt", "author_name", "published_at"],
    users=["content", "tags", "category"],
    owner=["draft_content", "status", "view_count"],
    admin=["internal_notes", "moderation_flags"]
)
@crud_model(
    table_name="blog_posts",
    endpoints={
        CRUDOperation.CREATE: EndpointConfig(
            auth_level=AuthLevel.AUTHENTICATED,
            rate_limit=20
        ),
        CRUDOperation.READ: EndpointConfig(
            auth_level=AuthLevel.PUBLIC,
            rate_limit=1000
        ),
        CRUDOperation.UPDATE: EndpointConfig(
            auth_level=AuthLevel.CUSTOM,
            custom_permission="can_publish"
        ),
        CRUDOperation.DELETE: EndpointConfig(
            auth_level=AuthLevel.CUSTOM,
            custom_permission="can_moderate"
        ),
        CRUDOperation.LIST: EndpointConfig(
            auth_level=AuthLevel.PUBLIC,
            rate_limit=500
        )
    },
    filterable_fields=["status", "category", "author_id"],
    sortable_fields=["published_at", "view_count"]
)
class BlogPost(BaseFastForgeDocument):
    title: str
    excerpt: str
    content: str
    draft_content: str | None = None
    status: str = "draft"  # draft, review, published, archived
    author_name: str
    category: str
    tags: list[str] = []
    published_at: datetime | None = None
    view_count: int = 0
    internal_notes: str | None = None
    moderation_flags: list[str] = []
```

### Exemple 2 : Système de fichiers avec quotas

```python
@permission_checker("within_storage_quota")
async def within_storage_quota(
    user: UserContext,
    resource: BaseFastForgeDocument
) -> bool:
    """Vérifie si l'utilisateur n'a pas dépassé son quota"""
    # Admin bypass
    if user.role >= UserRole.ADMIN:
        return True

    from app.models.file import File
    from app.models.user import User

    # Récupérer l'utilisateur
    user_doc = await User.find_one({"_id": user.id})
    if not user_doc:
        return False

    # Quota selon abonnement
    quotas = {
        "free": 1_073_741_824,      # 1 GB
        "basic": 10_737_418_240,    # 10 GB
        "premium": 107_374_182_400, # 100 GB
    }

    user_quota = quotas.get(user_doc.subscription_tier, quotas["free"])

    # Calculer l'utilisation actuelle
    files = await File.find({"owner_id": user.id, "is_active": True}).to_list()
    total_size = sum(f.size for f in files)

    # Ajouter la taille du nouveau fichier
    new_file_size = getattr(resource, "size", 0)

    return (total_size + new_file_size) <= user_quota

@crud_model(
    endpoints={
        CRUDOperation.CREATE: EndpointConfig(
            auth_level=AuthLevel.CUSTOM,
            custom_permission="within_storage_quota",
            rate_limit=100
        ),
        CRUDOperation.DELETE: EndpointConfig(
            auth_level=AuthLevel.OWNER,
            rate_limit=50
        )
    }
)
class File(BaseFastForgeDocument):
    filename: str
    size: int
    mime_type: str
    storage_path: str
```

### Exemple 3 : Projet avec équipe et rôles

```python
# Permissions pour projet
@permission_checker("project_viewer")
async def can_view_project(user: UserContext, resource: BaseFastForgeDocument) -> bool:
    """Viewer, membre, admin ou owner peut voir"""
    if user.role >= UserRole.ADMIN:
        return True

    # Vérifier tous les rôles possibles
    return (
        user.id in getattr(resource, "viewer_ids", []) or
        user.id in getattr(resource, "member_ids", []) or
        user.id in getattr(resource, "admin_ids", []) or
        user.id == resource.owner_id
    )

@permission_checker("project_editor")
async def can_edit_project(user: UserContext, resource: BaseFastForgeDocument) -> bool:
    """Membre, admin ou owner peut éditer"""
    if user.role >= UserRole.ADMIN:
        return True

    return (
        user.id in getattr(resource, "member_ids", []) or
        user.id in getattr(resource, "admin_ids", []) or
        user.id == resource.owner_id
    )

@permission_checker("project_admin")
async def is_project_admin(user: UserContext, resource: BaseFastForgeDocument) -> bool:
    """Admin ou owner du projet"""
    if user.role >= UserRole.ADMIN:
        return True

    return (
        user.id in getattr(resource, "admin_ids", []) or
        user.id == resource.owner_id
    )

# Modèle
@crud_model(
    endpoints={
        CRUDOperation.READ: EndpointConfig(
            auth_level=AuthLevel.CUSTOM,
            custom_permission="project_viewer"
        ),
        CRUDOperation.UPDATE: EndpointConfig(
            auth_level=AuthLevel.CUSTOM,
            custom_permission="project_editor"
        ),
        CRUDOperation.DELETE: EndpointConfig(
            auth_level=AuthLevel.CUSTOM,
            custom_permission="project_admin"
        )
    }
)
class Project(BaseFastForgeDocument):
    name: str
    description: str

    # Hiérarchie de rôles
    viewer_ids: list[str] = []   # Lecture seule
    member_ids: list[str] = []   # Édition
    admin_ids: list[str] = []    # Gestion
    # owner_id hérité de BaseFastForgeDocument
```

## Combinaison de permissions

### AND : Plusieurs conditions requises

```python
@permission_checker("premium_and_verified")
async def is_premium_and_verified(
    user: UserContext,
    resource: BaseFastForgeDocument
) -> bool:
    """Utilisateur premium ET vérifié"""
    if user.role >= UserRole.ADMIN:
        return True

    from app.models.user import User

    user_doc = await User.get(user.id)

    # Les DEUX conditions doivent être vraies
    return (
        user_doc.subscription_tier == "premium" and
        user_doc.email_verified == True
    )
```

### OR : Une condition suffit

```python
@permission_checker("admin_or_moderator")
def is_admin_or_moderator(user: UserContext, resource: BaseFastForgeDocument) -> bool:
    """Admin du site OU modérateur"""
    # UNE des conditions suffit
    return (
        user.role >= UserRole.ADMIN or
        getattr(user, "is_moderator", False)
    )
```

### Permissions en chaîne

```python
# Permission 1 : Vérifier membership
@permission_checker("team_member")
def is_team_member(user: UserContext, resource: BaseFastForgeDocument) -> bool:
    return user.id in resource.member_ids

# Permission 2 : Vérifier + quota
@permission_checker("team_member_with_quota")
async def is_team_member_with_quota(
    user: UserContext,
    resource: BaseFastForgeDocument
) -> bool:
    # Vérifier d'abord le membership
    if not is_team_member(user, resource):
        return False

    # Ensuite vérifier le quota
    from app.services.quota import check_quota
    return await check_quota(user.id, "team_action")
```

## Dépendances FastAPI

### Dépendances disponibles

```python
from app.core.deps import (
    get_current_user,        # Optional user
    get_required_user,       # Required user (401 if missing)
    get_required_admin,      # Required admin (403 if not admin)
    require_role,            # Factory: require minimum role
    CurrentUser,             # Type alias
    RequiredUser,            # Type alias
)
```

### 1. get_current_user (optionnel)

```python
from fastapi import APIRouter, Depends
from app.core.deps import get_current_user
from app.core.context.types import UserContext

router = APIRouter()

@router.get("/optional-auth")
async def optional_auth(user: UserContext | None = Depends(get_current_user)):
    """Endpoint avec auth optionnelle"""
    if user:
        return {"message": f"Hello {user.username}", "authenticated": True}
    return {"message": "Hello guest", "authenticated": False}
```

### 2. get_required_user (obligatoire)

```python
from app.core.deps import get_required_user

@router.get("/protected")
async def protected_route(user: UserContext = Depends(get_required_user)):
    """Endpoint protégé - auth obligatoire"""
    return {"email": user.email, "role": user.role}

# Sans token → 401 Unauthorized
# Avec token → 200 OK
```

### 3. get_required_admin (admin uniquement)

```python
from app.core.deps import get_required_admin

@router.post("/admin/users")
async def create_user(
    data: CreateUserDTO,
    admin: UserContext = Depends(get_required_admin)
):
    """Endpoint admin uniquement"""
    # Seuls les admins arrivent ici
    return {"message": "User created by admin"}

# User normal → 403 Forbidden
# Admin → 200 OK
```

### 4. require_role (factory)

```python
from app.core.deps import require_role
from app.core.context.types import UserRole

@router.get("/dashboard")
async def dashboard(
    user: UserContext = Depends(require_role(UserRole.USER))
):
    """Au moins USER requis"""
    return {"message": "Dashboard"}

@router.get("/admin/stats")
async def admin_stats(
    user: UserContext = Depends(require_role(UserRole.ADMIN))
):
    """Au moins ADMIN requis"""
    return {"stats": {...}}
```

### 5. Type Aliases

```python
from app.core.deps import CurrentUser, RequiredUser

@router.get("/profile")
async def get_profile(user: CurrentUser):
    """Équivalent à Depends(get_current_user)"""
    pass

@router.put("/profile")
async def update_profile(user: RequiredUser):
    """Équivalent à Depends(get_required_user)"""
    pass
```

### Combinaison de dépendances

```python
from app.core.deps import get_required_user, create_ownership_verifier
from app.models.user import User

# Vérifier ownership
ownership_verifier = create_ownership_verifier(User.find_by_public_id)

@router.put("/users/{public_id}")
async def update_user(
    public_id: UUID,
    data: UpdateUserDTO,
    user: UserContext = Depends(get_required_user),
    resource: User = Depends(ownership_verifier)
):
    """
    Dépendances combinées :
    1. get_required_user → 401 si pas authentifié
    2. ownership_verifier → 403 si pas propriétaire
    """
    # Seul le propriétaire ou admin arrive ici
    resource.update(**data.dict(exclude_unset=True))
    await resource.save()
    return resource
```

## Bonnes pratiques

### 1. Toujours préférer OWNER à AUTHENTICATED pour les modifications

```python
# ❌ MAUVAIS - N'importe qui authentifié peut modifier
@crud_model(
    endpoints={
        CRUDOperation.UPDATE: EndpointConfig(auth_level=AuthLevel.AUTHENTICATED)
    }
)

# ✅ BON - Seul le propriétaire peut modifier
@crud_model(
    endpoints={
        CRUDOperation.UPDATE: EndpointConfig(auth_level=AuthLevel.OWNER)
    }
)
```

### 2. Admin bypass dans les permissions personnalisées

```python
# ✅ BON - Toujours bypass pour admin
@permission_checker("custom_permission")
def check_permission(user: UserContext, resource: BaseFastForgeDocument) -> bool:
    # Admin bypass en premier
    if user.role >= UserRole.ADMIN:
        return True

    # Logique custom ensuite
    return custom_logic(user, resource)
```

### 3. Rate limiting même pour PUBLIC

```python
# ✅ BON - Rate limit même public
@crud_model(
    endpoints={
        CRUDOperation.READ: EndpointConfig(
            auth_level=AuthLevel.PUBLIC,
            rate_limit=1000  # ← Important !
        )
    }
)
```

### 4. Field visibility cohérente avec auth level

```python
# ✅ BON - Cohérence auth + visibility
@field_visibility(
    public=["title", "excerpt"],  # Peu de champs
    users=["content"],            # Plus pour auth
    owner=["draft", "stats"]      # Complet pour owner
)
@crud_model(
    endpoints={
        CRUDOperation.READ: EndpointConfig(auth_level=AuthLevel.PUBLIC)
    }
)
```

### 5. Permissions nommées de manière descriptive

```python
# ❌ MAUVAIS
@permission_checker("check1")
def check1(...):
    pass

# ✅ BON
@permission_checker("can_publish_article")
def can_publish_article(...):
    pass
```

### 6. Documentation des permissions

```python
@permission_checker("team_admin")
def is_team_admin(user: UserContext, resource: BaseFastForgeDocument) -> bool:
    """
    Vérifie si l'utilisateur est admin de l'équipe.

    Règles :
    - Admin du site : bypass automatique
    - Admin de l'équipe : user.id in resource.admin_ids
    - Autre : accès refusé

    Args:
        user: Contexte utilisateur authentifié
        resource: Ressource (doit avoir admin_ids)

    Returns:
        True si autorisé, False sinon
    """
    # ...
```

### 7. Gestion des erreurs dans les permissions

```python
@permission_checker("safe_permission")
def safe_permission_check(user: UserContext, resource: BaseFastForgeDocument) -> bool:
    """Permission avec gestion d'erreurs"""
    try:
        # Logique qui peut échouer
        return risky_operation(user, resource)
    except Exception as e:
        # Logger l'erreur
        logger.error(f"Permission check failed: {e}")
        # Refuser par défaut en cas d'erreur
        return False
```

### 8. Tests de permissions

```python
# tests/test_permissions.py
import pytest
from app.permissions.project import is_team_member

async def test_team_member_permission():
    """Test de la permission team_member"""

    # Setup
    user = UserContext(id="123", email="user@test.com", role=UserRole.USER)
    project = Project(member_ids=["123", "456"])

    # Test : membre autorisé
    assert is_team_member(user, project) == True

    # Test : non-membre refusé
    non_member = UserContext(id="789", email="other@test.com", role=UserRole.USER)
    assert is_team_member(non_member, project) == False

    # Test : admin bypass
    admin = UserContext(id="789", email="admin@test.com", role=UserRole.ADMIN)
    assert is_team_member(admin, project) == True
```

### 9. Audit des permissions

```python
@permission_checker("audited_permission")
async def audited_permission(user: UserContext, resource: BaseFastForgeDocument) -> bool:
    """Permission avec audit"""
    result = custom_check(user, resource)

    # Logger l'accès
    await AuditLog.create(
        user_id=user.id,
        resource_id=resource.id,
        action="permission_check",
        permission="audited_permission",
        result=result
    )

    return result
```

### 10. Permissions par environnement

```python
# .env.development
PERMISSION_STRICT_MODE=false

# .env.production
PERMISSION_STRICT_MODE=true

# Permission
@permission_checker("dev_friendly_permission")
def dev_friendly_permission(user: UserContext, resource: BaseFastForgeDocument) -> bool:
    """Permission plus permissive en dev"""
    from app.config.settings import get_settings

    settings = get_settings()

    # En dev, tous les users auth peuvent
    if settings.ENVIRONMENT == "development":
        return user is not None

    # En prod, logique stricte
    return user.role >= UserRole.ADMIN
```

## Dépannage

### Problème 1 : Toujours 401 même avec token

**Symptôme** :
```
401 Unauthorized
{"detail": "Authentication required"}
```

**Causes** :
1. Token expiré
2. Token blacklisté
3. Token invalide (signature incorrecte)
4. Header Authorization mal formaté

**Solutions** :

```bash
# Vérifier le header
curl -v -H "Authorization: Bearer YOUR_TOKEN" http://localhost:8000/api/endpoint

# Doit être exactement :
# Authorization: Bearer <token>
# Pas "Token", pas "JWT", pas "Basic"

# Vérifier l'expiration du token
python -c "
import jwt
token = 'YOUR_TOKEN'
decoded = jwt.decode(token, options={'verify_signature': False})
print(f\"Expires: {decoded['exp']}\")
"

# Obtenir un nouveau token
curl -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email": "user@example.com", "password": "password"}'
```

### Problème 2 : 403 alors que je suis propriétaire

**Symptôme** :
```
403 Forbidden
{"detail": "You don't own this resource"}
```

**Causes** :
1. `owner_id` pas défini sur la ressource
2. Comparaison d'IDs avec mauvais type (str vs ObjectId)
3. Hook `@after_event(Insert)` pas exécuté

**Solutions** :

```python
# Vérifier owner_id dans la base
from app.models.user import User

user = await User.find_by_public_id(public_id)
print(f"owner_id: {user.owner_id}")
print(f"current_user_id: {current_user.id}")

# Vérifier le hook
class MyModel(BaseFastForgeDocument):
    @after_event(Insert)
    async def set_owner(self):
        """Ce hook DOIT s'exécuter"""
        user = get_current_user()
        if user:
            self.owner_id = user.id
            await self.save()
```

### Problème 3 : Permission personnalisée jamais trouvée

**Symptôme** :
```
KeyError: 'team_member'
```

**Cause** : Permission pas enregistrée (fichier pas importé).

**Solution** :

```python
# 1. Vérifier que @permission_checker est utilisé
@permission_checker("team_member")  # ← Important
def is_team_member(...):
    pass

# 2. Importer dans app/permissions/__init__.py
from app.permissions.project import is_team_member

# 3. Importer dans app/main.py
import app.permissions  # ← Force l'enregistrement

# 4. Vérifier l'enregistrement
from app.core.decorators import PermissionCheckerRegistry

registry = PermissionCheckerRegistry()
print(registry.list_checkers())  # Doit contenir "team_member"
```

### Problème 4 : Admin a 403 malgré bypass

**Symptôme** : Admin ne peut pas accéder malgré le bypass.

**Cause** : Comparaison de rôle incorrecte ou type incompatible.

**Solution** :

```python
# ❌ MAUVAIS
if user.role == "admin":  # String comparison fragile
    return True

# ✅ BON
if user.role >= UserRole.ADMIN:  # Enum comparison robuste
    return True

# Ou
if user.is_admin():  # Helper method
    return True
```

### Problème 5 : Permission custom retourne True mais toujours 403

**Symptôme** : La permission retourne `True` mais l'accès est refusé.

**Cause** : La fonction de permission lève une exception non gérée.

**Solution** :

```python
# Ajouter gestion d'erreur
@permission_checker("safe_check")
def safe_check(user: UserContext, resource: BaseFastForgeDocument) -> bool:
    try:
        result = risky_operation(user, resource)
        print(f"Permission check result: {result}")  # Debug
        return result
    except Exception as e:
        print(f"Permission check error: {e}")  # Debug
        return False  # Refuser par défaut
```

### Problème 6 : Rate limit bloque admin

**Symptôme** : Admins sont bloqués par rate limiting.

**Cause** : Rate limit s'applique à tous (pas de bypass admin).

**Solution** :

```python
# Personnaliser le middleware de rate limiting
# app/core/middleware/rate_limit.py

async def dispatch(self, request: Request, call_next):
    user = get_current_user()

    # Bypass pour admins
    if user and user.role >= UserRole.ADMIN:
        return await call_next(request)

    # Rate limiting normal
    # ...
```

### Problème 7 : OWNER ne fonctionne pas sur LIST

**Symptôme** : `AuthLevel.OWNER` sur LIST ne filtre pas par propriétaire.

**Cause** : LIST retourne plusieurs ressources, pas de ressource unique à vérifier.

**Solution** :

```python
# ❌ MAUVAIS - OWNER n'a pas de sens pour LIST
endpoints={
    CRUDOperation.LIST: EndpointConfig(auth_level=AuthLevel.OWNER)
}

# ✅ BON - Utiliser AUTHENTICATED + filtrer côté serveur
endpoints={
    CRUDOperation.LIST: EndpointConfig(auth_level=AuthLevel.AUTHENTICATED)
}

# Dans le route handler
@router.get("/my-resources")
async def list_my_resources(user: UserContext = Depends(get_required_user)):
    """Liste filtrée par owner_id"""
    resources = await MyModel.find({"owner_id": user.id}).to_list()
    return resources
```

### Problème 8 : GroupAuthLevel non reconnu

**Symptôme** : `GroupAuthLevel` ne fonctionne pas.

**Cause** : GroupAuthLevel est pour les permissions custom, pas pour AuthLevel.

**Solution** :

```python
# ❌ MAUVAIS
endpoints={
    CRUDOperation.UPDATE: EndpointConfig(
        auth_level=GroupAuthLevel.GROUP_ADMIN  # ← Erreur
    )
}

# ✅ BON - Utiliser CUSTOM avec permission
endpoints={
    CRUDOperation.UPDATE: EndpointConfig(
        auth_level=AuthLevel.CUSTOM,
        custom_permission="group_admin"
    )
}

@permission_checker("group_admin")
async def is_group_admin(user, resource):
    # Logique group auth ici
    pass
```

### Problème 9 : Field visibility ne respecte pas les permissions

**Symptôme** : Tous les champs sont visibles malgré field_visibility.

**Cause** : field_visibility s'applique aux DTOs, pas aux dépendances directes.

**Solution** :

```python
# Utiliser les DTOs générés automatiquement
# NE PAS retourner directement le document Beanie

# ❌ MAUVAIS
@router.get("/users/{id}")
async def get_user(user_id: str):
    user = await User.get(user_id)
    return user  # ← Tous les champs exposés !

# ✅ BON - Laisser le générateur CRUD gérer
# Les routes auto-générées utilisent les DTOs avec field_visibility
```

### Problème 10 : Async permission ne s'exécute pas

**Symptôme** : Permission async retourne toujours `False`.

**Cause** : Oubli du `await` lors de l'appel.

**Solution** :

```python
# La fonction de permission
@permission_checker("async_check")
async def async_check(user, resource):
    result = await some_async_operation()
    return result

# L'appel doit être await (géré automatiquement par kifekwa)
# Pas d'action requise si utilisé via custom_permission
```

---

## Références

- **Enums d'auth** : [app/core/enums/auth.py](app/core/enums/auth.py)
- **User context** : [app/core/context/types.py](app/core/context/types.py)
- **Dépendances FastAPI** : [app/core/deps.py](app/core/deps.py)
- **Permission checker** : [app/core/decorators/permission.py](app/core/decorators/permission.py)
- **Guide décorateurs** : [DECORATORS_GUIDE.md](DECORATORS_GUIDE.md)
- **Architecture** : [ARCHITECTURE.md](ARCHITECTURE.md)

---

**Version** : 1.0
**Dernière mise à jour** : 2025-12-30
