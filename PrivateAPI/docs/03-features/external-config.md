# Guide de Configuration Externe FastForgeV2

## Table des matières

1. [Introduction](#introduction)
2. [Vue d'ensemble](#vue-densemble)
3. [Format YAML complet](#format-yaml-complet)
4. [Structure de configuration](#structure-de-configuration)
5. [Exemples de configurations](#exemples-de-configurations)
6. [Résolution de priorités](#résolution-de-priorités)
7. [Variables d'environnement](#variables-denvironnement)
8. [Validation et schémas](#validation-et-schémas)
9. [Cas d'usage avancés](#cas-dusage-avancés)
10. [Bonnes pratiques](#bonnes-pratiques)
11. [Dépannage](#dépannage)

## Introduction

FastForgeV2 supporte la configuration externe via des fichiers YAML pour permettre une configuration déclarative des modèles CRUD sans modifier le code Python. Cette approche permet de :

- **Déploiement flexible** : Changer la configuration sans rebuild
- **Configuration par environnement** : Dev, staging, production avec des configs différentes
- **Gestion centralisée** : Un seul fichier pour tous les modèles
- **Override déclaratif** : Surcharger les configurations par défaut des décorateurs
- **Versioning** : Tracer les changements de configuration dans Git

## Vue d'ensemble

### Architecture de configuration

```
┌─────────────────────────────────────────────────┐
│         Hiérarchie de Priorité                  │
├─────────────────────────────────────────────────┤
│  1. Variables d'environnement (plus haute)      │
│  2. Fichier YAML externe                        │
│  3. Décorateurs Python (@crud_model)            │
│  4. Valeurs par défaut kifekwa (plus basse)   │
└─────────────────────────────────────────────────┘
```

### Activation de la configuration externe

Dans votre fichier `.env` :

```bash
# Activer la configuration externe YAML
ENABLE_EXTERNAL_CONFIG=true

# Chemin vers le fichier de configuration (optionnel)
# Par défaut : config/models.yaml
EXTERNAL_CONFIG_PATH=config/models.yaml
```

### Fichiers de configuration

```
project/
├── config/
│   ├── models.yaml           # Configuration principale
│   ├── models.dev.yaml       # Surcharge développement
│   ├── models.staging.yaml   # Surcharge staging
│   └── models.prod.yaml      # Surcharge production
├── .env                      # Variables d'environnement
└── app/
    └── models/               # Modèles Python avec décorateurs
```

## Format YAML complet

### Structure racine

```yaml
# config/models.yaml
version: "1.0"  # Version du schéma de configuration

# Configuration globale (optionnel)
global:
  soft_delete: true
  default_auth: authenticated
  default_rate_limit: 100
  admin_ui: false

# Configuration par modèle
models:
  User:
    # Configuration du modèle User
    ...

  BlogPost:
    # Configuration du modèle BlogPost
    ...
```

### Configuration complète d'un modèle

```yaml
models:
  User:
    # Nom de la table/collection MongoDB
    table_name: "users"

    # Suppression logique (soft delete)
    soft_delete: true

    # Interface d'administration
    admin_ui: true

    # Configuration des endpoints CRUD
    endpoints:
      create:
        enabled: true
        auth_level: "public"           # public, authenticated, owner, admin, custom
        rate_limit: 10                 # Requêtes par heure
        custom_permission: null        # Nom de la permission personnalisée

      read:
        enabled: true
        auth_level: "authenticated"
        rate_limit: 1000

      update:
        enabled: true
        auth_level: "owner"            # Propriétaire ou admin
        rate_limit: 50

      delete:
        enabled: true
        auth_level: "admin"
        rate_limit: 5

      list:
        enabled: true
        auth_level: "admin"
        rate_limit: 100

    # Visibilité des champs par niveau d'accès
    field_visibility:
      public:
        - username
        - bio
        - avatar_url

      users:
        - email
        - country

      owner:
        - phone
        - birth_date
        - private_notes

      admin:
        - ip_addresses
        - failed_login_attempts
        - is_banned

      # Groupes personnalisés
      groups:
        premium:
          - premium_content
        vip:
          - vip_notes

      # Configuration de visibilité
      default: "public"              # Niveau par défaut
      strict: false                  # Mode strict (pas d'héritage)

    # Champs de recherche (full-text)
    searchable_fields:
      - username
      - email
      - bio

    # Champs filtrables
    filterable_fields:
      - role
      - is_active
      - country
      - created_at

    # Champs triables
    sortable_fields:
      - created_at
      - updated_at
      - username
      - email

    # Validateurs personnalisés
    validators:
      username:
        - validate_username_unique
        - validate_username_format
      email:
        - validate_email_unique
      age:
        - validate_minimum_age

    # Métadonnées personnalisées
    metadata:
      category: "core"
      version: "1.0"
      description: "User management model"
```

## Structure de configuration

### Section `global`

Configuration par défaut pour tous les modèles (peut être surchargée par modèle).

```yaml
global:
  # Suppression logique par défaut
  soft_delete: true

  # Niveau d'authentification par défaut
  default_auth: "authenticated"

  # Rate limiting par défaut
  default_rate_limit: 100

  # Interface admin par défaut
  admin_ui: false

  # Pagination par défaut
  default_page_size: 20
  max_page_size: 100
```

### Section `models`

Configuration spécifique par modèle. Chaque clé correspond au nom de la classe du modèle.

```yaml
models:
  # Le nom doit correspondre EXACTEMENT au nom de la classe Python
  User:
    table_name: "users"
    # ...

  BlogPost:
    table_name: "blog_posts"
    # ...
```

### Sous-section `endpoints`

Configuration des 5 opérations CRUD :

```yaml
endpoints:
  create:
    enabled: true                    # Activer/désactiver
    auth_level: "public"            # Niveau d'auth requis
    rate_limit: 10                  # Limite par heure (null = pas de limite)
    custom_permission: null         # Nom de permission personnalisée

  read:
    enabled: true
    auth_level: "authenticated"
    rate_limit: 1000

  update:
    enabled: true
    auth_level: "owner"
    rate_limit: 50

  delete:
    enabled: true
    auth_level: "admin"
    rate_limit: 5

  list:
    enabled: true
    auth_level: "authenticated"
    rate_limit: 100
```

**Niveaux d'authentification disponibles** :
- `public` : Pas d'authentification requise
- `authenticated` : Token JWT valide requis
- `owner` : Utilisateur propriétaire de la ressource
- `admin` : Rôle administrateur requis
- `custom` : Permission personnalisée (voir `custom_permission`)

### Sous-section `field_visibility`

Contrôle quels champs sont visibles selon le niveau d'accès :

```yaml
field_visibility:
  # Champs visibles par tous (non authentifié)
  public:
    - id
    - username
    - bio

  # Champs visibles par utilisateurs authentifiés
  # En mode non-strict : hérite de public + users
  users:
    - email
    - country

  # Champs visibles par le propriétaire
  # En mode non-strict : hérite de public + users + owner
  owner:
    - phone
    - private_notes

  # Champs visibles par les admins
  # En mode non-strict : hérite de tous les niveaux
  admin:
    - internal_notes
    - ip_address

  # Groupes personnalisés (cumulatifs)
  groups:
    premium:
      - premium_content
    staff:
      - internal_stats

  # Options de visibilité
  default: "public"      # Niveau par défaut si non spécifié
  strict: false         # true = pas d'héritage entre niveaux
```

### Sous-section `validators`

Référence des validateurs personnalisés par champ :

```yaml
validators:
  # Clé = nom du champ
  # Valeur = liste de noms de fonctions de validation
  username:
    - validate_username_unique
    - validate_username_format

  email:
    - validate_email_domain
    - validate_email_unique

  age:
    - validate_minimum_age
```

**Note** : Les fonctions doivent être enregistrées via `@custom_validator` dans le code Python.

## Exemples de configurations

### Exemple 1 : Blog avec permissions granulaires

```yaml
# config/models.yaml
version: "1.0"

global:
  soft_delete: true
  default_rate_limit: 100

models:
  BlogPost:
    table_name: "blog_posts"
    soft_delete: true
    admin_ui: true

    endpoints:
      create:
        enabled: true
        auth_level: "authenticated"
        rate_limit: 20

      read:
        enabled: true
        auth_level: "public"
        rate_limit: 1000

      update:
        enabled: true
        auth_level: "owner"
        rate_limit: 30

      delete:
        enabled: true
        auth_level: "admin"
        rate_limit: 5

      list:
        enabled: true
        auth_level: "public"
        rate_limit: 500

    field_visibility:
      public:
        - title
        - excerpt
        - author_name
        - published_at
        - view_count

      users:
        - content
        - tags
        - category

      owner:
        - draft_content
        - seo_title
        - seo_description
        - analytics

      admin:
        - internal_notes
        - moderation_flags
        - ip_address

      strict: false

    searchable_fields:
      - title
      - content
      - tags
      - author_name

    filterable_fields:
      - author_id
      - category
      - status
      - published_at
      - tags

    sortable_fields:
      - published_at
      - view_count
      - created_at
      - title

    metadata:
      category: "content"
      description: "Blog posts with granular permissions"
```

### Exemple 2 : API Keys avec rate limiting strict

```yaml
models:
  ApiKey:
    table_name: "api_keys"
    soft_delete: false  # Vraie suppression
    admin_ui: true

    endpoints:
      create:
        enabled: true
        auth_level: "admin"
        rate_limit: 10

      read:
        enabled: true
        auth_level: "owner"
        rate_limit: 100

      update:
        enabled: false  # Pas de modification

      delete:
        enabled: true
        auth_level: "admin"
        rate_limit: 5

      list:
        enabled: true
        auth_level: "admin"
        rate_limit: 50

    field_visibility:
      owner:
        - key
        - name
        - last_used_at
        - request_count

      admin:
        - user_id
        - created_by
        - ip_addresses
        - is_active

    filterable_fields:
      - user_id
      - is_active
      - created_at

    sortable_fields:
      - created_at
      - last_used_at
```

### Exemple 3 : E-commerce avec contenu premium

```yaml
models:
  Product:
    table_name: "products"
    soft_delete: true
    admin_ui: true

    endpoints:
      create:
        enabled: true
        auth_level: "admin"
        rate_limit: 50

      read:
        enabled: true
        auth_level: "public"
        rate_limit: 2000

      update:
        enabled: true
        auth_level: "admin"
        rate_limit: 100

      delete:
        enabled: true
        auth_level: "admin"
        rate_limit: 10

      list:
        enabled: true
        auth_level: "public"
        rate_limit: 1000

    field_visibility:
      public:
        - name
        - description
        - thumbnail_url
        - category

      users:
        - price
        - stock
        - images

      groups:
        premium:
          - video_url
          - pdf_download_url
          - source_files

        vip:
          - exclusive_content
          - early_access

      admin:
        - cost
        - profit_margin
        - sold_count
        - revenue

      strict: false

    searchable_fields:
      - name
      - description
      - category

    filterable_fields:
      - category
      - price
      - stock
      - is_available

    sortable_fields:
      - price
      - created_at
      - sold_count
      - name
```

### Exemple 4 : Système de projets avec permissions personnalisées

```yaml
models:
  Project:
    table_name: "projects"
    soft_delete: true
    admin_ui: true

    endpoints:
      create:
        enabled: true
        auth_level: "authenticated"
        rate_limit: 20

      read:
        enabled: true
        auth_level: "custom"
        custom_permission: "project_member"
        rate_limit: 500

      update:
        enabled: true
        auth_level: "custom"
        custom_permission: "project_admin"
        rate_limit: 100

      delete:
        enabled: true
        auth_level: "owner"
        rate_limit: 10

      list:
        enabled: true
        auth_level: "authenticated"
        rate_limit: 200

    field_visibility:
      users:
        - name
        - description
        - status
        - created_at

      owner:
        - member_ids
        - admin_ids
        - progress

      admin:
        - budget
        - revenue
        - profit_margin
        - internal_notes

    filterable_fields:
      - status
      - owner_id
      - created_at

    sortable_fields:
      - created_at
      - updated_at
      - name

    validators:
      name:
        - validate_project_name_unique
```

### Exemple 5 : Configuration multi-environnements

**Fichier de base** (`config/models.yaml`) :

```yaml
version: "1.0"

global:
  soft_delete: true
  default_auth: "authenticated"
  default_rate_limit: 100

models:
  User:
    table_name: "users"
    endpoints:
      create:
        enabled: true
        auth_level: "public"
      read:
        enabled: true
        auth_level: "authenticated"
      update:
        enabled: true
        auth_level: "owner"
      delete:
        enabled: true
        auth_level: "admin"
      list:
        enabled: true
        auth_level: "admin"
```

**Surcharge développement** (`config/models.dev.yaml`) :

```yaml
version: "1.0"

models:
  User:
    # En dev : rate limits plus permissifs
    endpoints:
      create:
        rate_limit: 1000  # Beaucoup plus permissif
      list:
        auth_level: "authenticated"  # Liste accessible à tous en dev
        rate_limit: 5000

    # Debug : tous les champs visibles en dev
    field_visibility:
      users:
        - username
        - email
        - role
        - created_at
        - ip_addresses
```

**Surcharge production** (`config/models.prod.yaml`) :

```yaml
version: "1.0"

models:
  User:
    # En prod : rate limits stricts
    endpoints:
      create:
        rate_limit: 5  # Très restrictif
      delete:
        enabled: false  # Désactiver suppression en prod
      list:
        auth_level: "admin"  # Seulement admins
        rate_limit: 50

    # Prod : visibilité minimale
    field_visibility:
      public:
        - username
      users:
        - email
      strict: true  # Mode strict activé
```

## Résolution de priorités

### Hiérarchie des configurations

FastForgeV2 résout les configurations dans cet ordre (du plus prioritaire au moins prioritaire) :

```
1. Variables d'environnement (ENV)
   ↓ écrase
2. Fichier YAML externe (config/models.yaml)
   ↓ écrase
3. Décorateurs Python (@crud_model, @field_visibility)
   ↓ écrase
4. Valeurs par défaut kifekwa
```

### Règles de fusion

#### Règle 1 : Fusion par champ (Merge)

Pour les objets complexes, la fusion se fait **champ par champ** :

```python
# Décorateur Python
@crud_model(
    endpoints={
        CRUDOperation.CREATE: EndpointConfig(auth_level=AuthLevel.ADMIN, rate_limit=10),
        CRUDOperation.READ: EndpointConfig(auth_level=AuthLevel.PUBLIC),
    }
)
```

```yaml
# YAML (surcharge partielle)
models:
  User:
    endpoints:
      create:
        rate_limit: 50  # ← Écrase seulement rate_limit, garde auth_level=admin
      delete:
        enabled: true   # ← Nouveau endpoint
        auth_level: "admin"
```

**Résultat final** :
- CREATE : `auth_level=admin` (Python), `rate_limit=50` (YAML)
- READ : `auth_level=public` (Python), `rate_limit=null` (défaut)
- DELETE : `enabled=true`, `auth_level=admin` (YAML)

#### Règle 2 : Remplacement complet (Override)

Pour les listes, **remplacement complet** (pas de fusion) :

```python
# Python
@field_visibility(
    public=["username", "bio"]
)
```

```yaml
# YAML
field_visibility:
  public:
    - username  # ← Remplace COMPLÈTEMENT la liste Python
```

**Résultat** : `public = ["username"]` (pas `["username", "bio"]`)

#### Règle 3 : Variables d'environnement (override ciblé)

Les variables d'environnement peuvent surcharger des valeurs spécifiques :

```bash
# .env
MODEL_USER_ENDPOINT_CREATE_RATE_LIMIT=5
MODEL_USER_SOFT_DELETE=false
```

**Format de variable** :
```
MODEL_{ModelName}_{Section}_{SubSection}_{Field}=value
```

**Exemples** :
```bash
# Surcharger le rate limit de CREATE pour User
MODEL_USER_ENDPOINT_CREATE_RATE_LIMIT=5

# Désactiver l'endpoint DELETE pour BlogPost
MODEL_BLOGPOST_ENDPOINT_DELETE_ENABLED=false

# Changer l'auth level de LIST pour Project
MODEL_PROJECT_ENDPOINT_LIST_AUTH_LEVEL=admin
```

### Exemple complet de résolution

**1. Valeurs par défaut kifekwa** :
```python
# Internes au framework
soft_delete = True
auth_level = AuthLevel.AUTHENTICATED
rate_limit = None
```

**2. Décorateur Python** :
```python
@crud_model(
    table_name="users",
    soft_delete=True,
    endpoints={
        CRUDOperation.CREATE: EndpointConfig(
            auth_level=AuthLevel.PUBLIC,
            rate_limit=100
        )
    }
)
@field_visibility(
    public=["username", "bio"],
    users=["email"]
)
class User(BaseFastForgeDocument):
    pass
```

**3. YAML externe** :
```yaml
models:
  User:
    endpoints:
      create:
        rate_limit: 50  # Écrase Python
      delete:
        enabled: true
        auth_level: "admin"

    field_visibility:
      public:
        - username  # Remplace liste Python
```

**4. Variables d'environnement** :
```bash
MODEL_USER_ENDPOINT_CREATE_RATE_LIMIT=10
```

**Résultat final** :
```python
User:
  table_name: "users"                    # Python
  soft_delete: True                      # Python (ou défaut)

  endpoints:
    create:
      auth_level: AuthLevel.PUBLIC       # Python
      rate_limit: 10                     # ENV (priorité max)

    delete:
      enabled: True                      # YAML
      auth_level: AuthLevel.ADMIN        # YAML

  field_visibility:
    public: ["username"]                 # YAML (remplace Python)
    users: ["email"]                     # Python (non surchargé)
```

### Ordre de chargement

```mermaid
graph TD
    A[Démarrage application] --> B[Charger valeurs par défaut]
    B --> C[Lire décorateurs Python]
    C --> D{ENABLE_EXTERNAL_CONFIG=true?}
    D -->|Non| E[Fin: Utiliser config Python]
    D -->|Oui| F[Charger config/models.yaml]
    F --> G{Fichier environnement existe?}
    G -->|Oui| H[Charger config/models.ENVIRONMENT.yaml]
    G -->|Non| I[Continuer]
    H --> I
    I --> J[Appliquer variables ENV]
    J --> K[Fusionner configurations]
    K --> L[Valider schéma final]
    L --> M[Enregistrer dans ModelRegistry]
```

## Variables d'environnement

### Configuration globale

```bash
# Activer la configuration externe
ENABLE_EXTERNAL_CONFIG=true

# Chemin du fichier principal (défaut: config/models.yaml)
EXTERNAL_CONFIG_PATH=config/models.yaml

# Environnement (dev, staging, prod)
ENVIRONMENT=production

# Auto-charger config/models.{ENVIRONMENT}.yaml
AUTO_LOAD_ENV_CONFIG=true
```

### Variables par modèle

Format général :
```
MODEL_{ModelName}_{Section}_{Field}=value
```

**Exemples pour le modèle `User`** :

```bash
# Table name
MODEL_USER_TABLE_NAME=users

# Soft delete
MODEL_USER_SOFT_DELETE=true

# Admin UI
MODEL_USER_ADMIN_UI=false

# Endpoint CREATE
MODEL_USER_ENDPOINT_CREATE_ENABLED=true
MODEL_USER_ENDPOINT_CREATE_AUTH_LEVEL=public
MODEL_USER_ENDPOINT_CREATE_RATE_LIMIT=10

# Endpoint READ
MODEL_USER_ENDPOINT_READ_ENABLED=true
MODEL_USER_ENDPOINT_READ_AUTH_LEVEL=authenticated
MODEL_USER_ENDPOINT_READ_RATE_LIMIT=1000

# Endpoint UPDATE
MODEL_USER_ENDPOINT_UPDATE_ENABLED=true
MODEL_USER_ENDPOINT_UPDATE_AUTH_LEVEL=owner
MODEL_USER_ENDPOINT_UPDATE_RATE_LIMIT=50

# Endpoint DELETE
MODEL_USER_ENDPOINT_DELETE_ENABLED=true
MODEL_USER_ENDPOINT_DELETE_AUTH_LEVEL=admin
MODEL_USER_ENDPOINT_DELETE_RATE_LIMIT=5

# Endpoint LIST
MODEL_USER_ENDPOINT_LIST_ENABLED=true
MODEL_USER_ENDPOINT_LIST_AUTH_LEVEL=admin
MODEL_USER_ENDPOINT_LIST_RATE_LIMIT=100
```

### Cas d'usage : Override rapide en production

```bash
# .env.production
ENVIRONMENT=production

# Désactiver complètement l'endpoint DELETE en prod
MODEL_USER_ENDPOINT_DELETE_ENABLED=false
MODEL_BLOGPOST_ENDPOINT_DELETE_ENABLED=false
MODEL_PROJECT_ENDPOINT_DELETE_ENABLED=false

# Rate limits très stricts en prod
MODEL_USER_ENDPOINT_CREATE_RATE_LIMIT=5
MODEL_BLOGPOST_ENDPOINT_CREATE_RATE_LIMIT=10
```

## Validation et schémas

### Validation automatique

FastForgeV2 valide automatiquement la configuration YAML au démarrage :

```python
# Erreurs détectées automatiquement :
# ✗ Nom de modèle inexistant
# ✗ auth_level invalide
# ✗ Champs dans field_visibility qui n'existent pas
# ✗ Validateurs référencés mais non enregistrés
# ✗ Rate limit négatif
# ✗ Syntaxe YAML invalide
```

### Schéma JSON Schema (référence)

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "type": "object",
  "required": ["version"],
  "properties": {
    "version": {
      "type": "string",
      "pattern": "^\\d+\\.\\d+$"
    },
    "global": {
      "type": "object",
      "properties": {
        "soft_delete": {"type": "boolean"},
        "default_auth": {
          "type": "string",
          "enum": ["public", "authenticated", "owner", "admin", "custom"]
        },
        "default_rate_limit": {"type": "integer", "minimum": 0},
        "admin_ui": {"type": "boolean"}
      }
    },
    "models": {
      "type": "object",
      "patternProperties": {
        "^[A-Z][a-zA-Z0-9]*$": {
          "type": "object",
          "properties": {
            "table_name": {"type": "string"},
            "soft_delete": {"type": "boolean"},
            "admin_ui": {"type": "boolean"},
            "endpoints": {
              "type": "object",
              "properties": {
                "create": {"$ref": "#/definitions/endpoint"},
                "read": {"$ref": "#/definitions/endpoint"},
                "update": {"$ref": "#/definitions/endpoint"},
                "delete": {"$ref": "#/definitions/endpoint"},
                "list": {"$ref": "#/definitions/endpoint"}
              }
            },
            "field_visibility": {
              "type": "object",
              "properties": {
                "public": {"type": "array", "items": {"type": "string"}},
                "users": {"type": "array", "items": {"type": "string"}},
                "owner": {"type": "array", "items": {"type": "string"}},
                "admin": {"type": "array", "items": {"type": "string"}},
                "groups": {
                  "type": "object",
                  "patternProperties": {
                    ".*": {"type": "array", "items": {"type": "string"}}
                  }
                },
                "default": {
                  "type": "string",
                  "enum": ["public", "users", "owner", "admin"]
                },
                "strict": {"type": "boolean"}
              }
            },
            "searchable_fields": {"type": "array", "items": {"type": "string"}},
            "filterable_fields": {"type": "array", "items": {"type": "string"}},
            "sortable_fields": {"type": "array", "items": {"type": "string"}},
            "validators": {
              "type": "object",
              "patternProperties": {
                ".*": {"type": "array", "items": {"type": "string"}}
              }
            },
            "metadata": {"type": "object"}
          }
        }
      }
    }
  },
  "definitions": {
    "endpoint": {
      "type": "object",
      "properties": {
        "enabled": {"type": "boolean"},
        "auth_level": {
          "type": "string",
          "enum": ["public", "authenticated", "owner", "admin", "custom"]
        },
        "rate_limit": {"type": ["integer", "null"], "minimum": 0},
        "custom_permission": {"type": ["string", "null"]}
      }
    }
  }
}
```

### Validation en ligne de commande

```bash
# Valider la configuration sans démarrer l'application
python -m app.utils.validate_config config/models.yaml

# Sortie :
# ✓ Configuration valide
# ✓ 5 modèles configurés : User, BlogPost, Project, ApiKey, Product
# ✓ Tous les champs référencés existent
# ✓ Tous les validateurs sont enregistrés
```

## Cas d'usage avancés

### Cas 1 : Configuration par feature flag

```yaml
# config/models.yaml
models:
  BetaFeature:
    table_name: "beta_features"

    # Contrôlé par variable d'environnement
    # Si FEATURE_BETA_ENABLED=false → endpoints désactivés
    endpoints:
      create:
        enabled: ${FEATURE_BETA_ENABLED:-false}
      read:
        enabled: ${FEATURE_BETA_ENABLED:-false}
      update:
        enabled: ${FEATURE_BETA_ENABLED:-false}
      delete:
        enabled: ${FEATURE_BETA_ENABLED:-false}
      list:
        enabled: ${FEATURE_BETA_ENABLED:-false}
```

```bash
# .env
FEATURE_BETA_ENABLED=true  # Activer la feature
```

### Cas 2 : Rate limiting dynamique par tiers

```yaml
models:
  ApiRequest:
    endpoints:
      create:
        # Variable ENV : API_TIER_RATE_LIMIT
        # free=10, basic=100, premium=1000, enterprise=10000
        rate_limit: ${API_TIER_RATE_LIMIT:-10}
```

```bash
# .env (selon abonnement client)
API_TIER_RATE_LIMIT=1000  # Client premium
```

### Cas 3 : Configuration A/B testing

```yaml
# config/models.v1.yaml (ancien)
models:
  User:
    endpoints:
      list:
        auth_level: "admin"

# config/models.v2.yaml (nouveau)
models:
  User:
    endpoints:
      list:
        auth_level: "authenticated"  # Expérience : liste accessible à tous
```

```bash
# .env
EXTERNAL_CONFIG_PATH=config/models.${AB_TEST_VERSION:-v1}.yaml
AB_TEST_VERSION=v2  # Tester nouvelle version
```

### Cas 4 : Configuration par région

```yaml
# config/models.eu.yaml
models:
  User:
    validators:
      email:
        - validate_gdpr_compliance
    metadata:
      region: "EU"
      gdpr_compliant: true

# config/models.us.yaml
models:
  User:
    validators:
      email:
        - validate_ccpa_compliance
    metadata:
      region: "US"
      ccpa_compliant: true
```

```bash
# .env
REGION=eu
EXTERNAL_CONFIG_PATH=config/models.${REGION}.yaml
```

## Bonnes pratiques

### 1. Versioning de configuration

Toujours inclure un numéro de version :

```yaml
version: "1.0"  # ← Important pour migrations futures
```

### 2. Commentaires explicites

Documenter les choix de configuration :

```yaml
models:
  User:
    endpoints:
      delete:
        enabled: false
        # Raison : Compliance GDPR - soft delete uniquement
        # Changé le : 2025-01-15
        # Par : @john
```

### 3. Configuration minimale

Ne surcharger que ce qui est nécessaire :

```yaml
# ✅ BON - Surcharge ciblée
models:
  User:
    endpoints:
      create:
        rate_limit: 5  # Seul le rate limit change

# ❌ ÉVITER - Répéter toute la config
models:
  User:
    endpoints:
      create:
        enabled: true
        auth_level: "public"
        rate_limit: 5
        custom_permission: null
```

### 4. Séparation des environnements

Structure recommandée :

```
config/
├── models.yaml           # Base commune
├── models.dev.yaml       # Surcharge dev
├── models.staging.yaml   # Surcharge staging
└── models.prod.yaml      # Surcharge prod
```

### 5. Secrets dans ENV, config dans YAML

```yaml
# ✅ BON - Config dans YAML
models:
  User:
    endpoints:
      create:
        rate_limit: 10

# ❌ ÉVITER - Secrets dans YAML
# NE JAMAIS mettre de secrets dans YAML !
```

```bash
# ✅ BON - Secrets dans .env
JWT_SECRET_KEY=super-secret-key
DATABASE_PASSWORD=p@ssw0rd
```

### 6. Validation avant déploiement

Toujours valider avant de merger :

```bash
# CI/CD pipeline
- name: Validate configuration
  run: |
    python -m app.utils.validate_config config/models.yaml
    python -m app.utils.validate_config config/models.prod.yaml
```

### 7. Documentation des permissions personnalisées

```yaml
models:
  Project:
    endpoints:
      update:
        auth_level: "custom"
        custom_permission: "project_admin"
        # Documentation :
        # Fonction : is_project_admin() dans app/permissions/project.py
        # Logique : Admin du projet OU admin du site
```

### 8. Rate limiting cohérent

```yaml
global:
  default_rate_limit: 100  # Base

models:
  User:
    endpoints:
      create:
        rate_limit: 10   # Plus restrictif (création)
      read:
        rate_limit: 1000 # Plus permissif (lecture)
      delete:
        rate_limit: 5    # Très restrictif (suppression)
```

### 9. Field visibility progressive

```yaml
field_visibility:
  public:
    - username       # Minimal

  users:
    - email          # Ajouter progressivement

  owner:
    - phone          # Informations sensibles
    - private_notes

  admin:
    - ip_addresses   # Données admin uniquement
    - internal_flags
```

### 10. Backup avant changements

```bash
# Avant modification
cp config/models.yaml config/models.yaml.backup.$(date +%Y%m%d)

# Modifier
vim config/models.yaml

# Valider
python -m app.utils.validate_config config/models.yaml

# Si OK, déployer
# Si KO, restaurer : cp config/models.yaml.backup.* config/models.yaml
```

## Dépannage

### Problème 1 : Configuration YAML ignorée

**Symptôme** : Les changements dans `models.yaml` n'ont aucun effet.

**Causes possibles** :
1. `ENABLE_EXTERNAL_CONFIG=false` dans `.env`
2. Fichier YAML au mauvais emplacement
3. Erreur de syntaxe YAML (silent fail)

**Solutions** :

```bash
# 1. Vérifier l'activation
grep ENABLE_EXTERNAL_CONFIG .env
# Doit être : ENABLE_EXTERNAL_CONFIG=true

# 2. Vérifier le chemin
ls -la config/models.yaml
# Le fichier doit exister

# 3. Valider la syntaxe YAML
python -c "import yaml; yaml.safe_load(open('config/models.yaml'))"
# Ne doit pas afficher d'erreur
```

### Problème 2 : Nom de modèle incorrect

**Symptôme** :
```
WARNING: Model 'user' not found in registry (referenced in YAML)
```

**Cause** : Le nom doit correspondre EXACTEMENT au nom de la classe Python.

**Solution** :

```yaml
# ❌ MAUVAIS
models:
  user:  # ← Minuscule
    ...

  users:  # ← Pluriel
    ...

# ✅ BON
models:
  User:  # ← Exact match avec class User
    ...
```

### Problème 3 : Champs field_visibility inexistants

**Symptôme** :
```
ValueError: Invalid fields in 'public' visibility level: 'usrname'
```

**Cause** : Typo dans le nom du champ.

**Solution** :

Activer le mode strict pour détecter les erreurs :

```yaml
field_visibility:
  public:
    - username  # ✓ Correct
    # - usrname  # ✗ Typo détecté avec strict=true
  strict: true
```

### Problème 4 : Validateur non trouvé

**Symptôme** :
```
KeyError: 'validate_username_unique'
```

**Cause** : Le validateur référencé n'est pas enregistré via `@custom_validator`.

**Solution** :

```python
# app/validators/user.py
from app.core.decorators import custom_validator

@custom_validator(field="username", validator_func=...)
def validate_username_unique(value: str) -> str:
    # ...
    return value

# app/main.py
import app.validators.user  # ← Importer pour enregistrer
```

### Problème 5 : Permission personnalisée non trouvée

**Symptôme** :
```
KeyError: 'project_admin' in PermissionCheckerRegistry
```

**Cause** : Permission référencée mais pas enregistrée.

**Solution** :

```python
# app/permissions/project.py
from app.core.decorators import permission_checker

@permission_checker("project_admin")
def is_project_admin(user, resource):
    return True

# app/main.py
import app.permissions.project  # ← Importer
```

### Problème 6 : Rate limit ne fonctionne pas

**Symptôme** : Pas de limitation malgré la configuration.

**Cause** : Redis non disponible ou désactivé.

**Solution** :

```bash
# Vérifier Redis
docker-compose ps redis

# Vérifier la config
grep ENABLE_RATE_LIMITING .env
# Doit être : ENABLE_RATE_LIMITING=true

grep REDIS_URL .env
# Doit pointer vers Redis valide
```

### Problème 7 : Fusion ENV + YAML incorrecte

**Symptôme** : Variable ENV ignorée.

**Cause** : Format de variable incorrect.

**Solution** :

```bash
# ❌ MAUVAIS
USER_ENDPOINT_CREATE_RATE_LIMIT=10

# ✅ BON (préfixe MODEL_)
MODEL_USER_ENDPOINT_CREATE_RATE_LIMIT=10
```

### Problème 8 : Configuration environnement non chargée

**Symptôme** : `models.prod.yaml` ignoré en production.

**Cause** : `AUTO_LOAD_ENV_CONFIG` désactivé ou `ENVIRONMENT` incorrect.

**Solution** :

```bash
# .env
ENVIRONMENT=production
AUTO_LOAD_ENV_CONFIG=true

# Vérifier le fichier existe
ls -la config/models.prod.yaml
```

### Problème 9 : Syntaxe YAML invalide

**Symptôme** :
```
yaml.scanner.ScannerError: mapping values are not allowed here
```

**Cause** : Erreur d'indentation YAML.

**Solution** :

```yaml
# ❌ MAUVAIS (indentation incorrecte)
models:
User:
  endpoints:

# ✅ BON (indentation correcte : 2 espaces)
models:
  User:
    endpoints:
```

**Validation** :
```bash
# Valider syntaxe
yamllint config/models.yaml

# Ou avec Python
python -c "import yaml; yaml.safe_load(open('config/models.yaml'))"
```

### Problème 10 : Hot reload ne fonctionne pas

**Symptôme** : Changements dans YAML nécessitent un redémarrage.

**Cause** : Hot reload désactivé ou en production.

**Solution** :

```bash
# .env
ENABLE_HOT_RELOAD=true
ENVIRONMENT=development  # Hot reload désactivé en production
```

**Note** : Le hot reload de configuration est une feature avancée. En production, préférer un redémarrage graceful après changement de config.

---

## Références

- **Settings Python** : [app/config/settings.py](app/config/settings.py)
- **Variables d'environnement** : [.env.example](.env.example)
- **Documentation décorateurs** : [DECORATORS_GUIDE.md](DECORATORS_GUIDE.md)
- **Architecture** : [ARCHITECTURE.md](ARCHITECTURE.md)

---

**Version** : 1.0
**Dernière mise à jour** : 2025-12-30
