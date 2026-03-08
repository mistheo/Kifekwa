# Guide d'utilisation de l'AdminUI

Ce guide explique comment utiliser les vues auto-générées de l'AdminUI pour gérer vos modèles.

## 🚀 Vue d'ensemble

L'AdminUI offre 3 fonctionnalités principales:

1. **Vue détail auto-générée** - Affichage complet d'un objet
2. **Actions en masse** - Export CSV et suppression groupée
3. **Contrôle d'accès** - Protection admin avec logging et CSRF

## 📋 Vue détail - Utilisation

### Option 1: Enregistrer le modèle avec @crud_model

Le modèle User est maintenant enregistré avec le décorateur:

```python
from app.core.decorators.model import crud_model
from app.core.enums.auth import AuthLevel
from app.core.enums.crud import CRUDOperation

@crud_model(
    table_name="users",
    admin_ui=True,
    soft_delete=True,
    auth={
        CRUDOperation.CREATE: AuthLevel.ADMIN,
        CRUDOperation.READ: AuthLevel.AUTHENTICATED,
        CRUDOperation.UPDATE: AuthLevel.OWNER,
        CRUDOperation.DELETE: AuthLevel.ADMIN,
        CRUDOperation.LIST: AuthLevel.ADMIN,
    },
    searchable_fields=["username", "email", "first_name", "last_name"],
    filterable_fields=["role", "email_verified", "is_active"],
    sortable_fields=["created_at", "username", "email"],
)
class User(BFFDocument):
    # ... fields
```

### Accéder à la vue détail

Une fois le modèle enregistré, vous pouvez accéder à la vue détail via:

```
GET /admin/User/{id}
```

Où `{id}` peut être:
- Le **public_id** (UUID) de l'objet
- L'**ObjectId** MongoDB de l'objet

**Exemples:**

```bash
# Avec public_id
curl http://localhost:8000/admin/User/550e8400-e29b-41d4-a716-446655440000

# Avec ObjectId
curl http://localhost:8000/admin/User/507f1f77bcf86cd799439011
```

### Route de liste des utilisateurs

Une route `/admin/users` a été créée pour afficher la liste avec liens vers les détails:

```python
# app/api/routes/admin_users.py
@router.get("")
async def list_users(request: Request, page: int = 1):
    # Affiche liste avec actions: Voir, Modifier, Supprimer
    # Le bouton "Voir" redirige vers /admin/User/{id}
```

**Accès:**
```
GET http://localhost:8000/admin/users
```

## 🎯 Actions en masse

### Sélection multiple

Dans la liste, cochez les utilisateurs que vous souhaitez traiter:

```html
<!-- Le composant table.html supporte selectable=True -->
<table>
  <thead>
    <th><input type="checkbox" x-model="selectAll"></th>
  </thead>
  <tbody>
    <tr>
      <td><input type="checkbox" x-model="selected" :value="user.id"></td>
    </tr>
  </tbody>
</table>
```

### Export CSV

Une fois des éléments sélectionnés, cliquez sur "Exporter CSV":

```
POST /admin/User/bulk-export
Body: { "ids": ["id1", "id2", "id3"] }
```

Le fichier CSV contient:
- Tous les champs du modèle
- Les métadonnées (created_at, updated_at, is_active)
- Nom du fichier: `User_export_2025-12-27.csv`

### Suppression groupée

Cliquez sur "Supprimer" pour ouvrir le modal de confirmation:

```
POST /admin/User/bulk-delete
Body: { "ids": ["id1", "id2", "id3"] }
```

- **Soft delete:** Les utilisateurs sont marqués `is_active=False`
- **Safe:** Utilise la méthode `safe_delete()` du modèle
- **Confirmation:** Modal demande confirmation avant suppression

## 🔒 Sécurité

### Middleware Admin

Toutes les routes `/admin/*` sont protégées:

```python
# Vérifie automatiquement:
# 1. User authentifié (401 si non)
# 2. Role ADMIN ou SUPER_ADMIN (403 si non)
# 3. Log toutes les actions
```

### Protection CSRF

Pour les formulaires admin, incluez le token CSRF:

```html
{% include 'components/csrf_field.html' %}
<!-- Génère: <input type="hidden" name="csrf_token" value="..."> -->
```

**Validation côté serveur:**

```python
from app.core.security.csrf import require_csrf_token

@router.post("/admin/users/create")
async def create_user(request: Request, csrf_token: str = Form(...)):
    require_csrf_token(request, csrf_token)
    # ... process form
```

### Logs des actions admin

Toutes les actions sont loggées automatiquement:

```python
# READ actions (GET): logger.info()
# WRITE actions (POST/PUT/DELETE): logger.warning()

# Inclut:
# - timestamp
# - user_email
# - user_role
# - method
# - path
# - query_params
# - client_host
```

## 🎨 Personnalisation

### Champs affichés dans la vue détail

Le système génère automatiquement les champs basés sur:

1. **Type annotations** du modèle Pydantic
2. **Format auto-détecté:**
   - `EmailStr` → format email (lien mailto)
   - `datetime` → format datetime (DD/MM/YYYY HH:MM:SS)
   - `bool` → format boolean (icônes ✓/✗)
   - `role`, `status` → format badge (pastille colorée)
   - `UUID` → format uuid (code monospace)

**Champs exclus automatiquement:**
- `hashed_password` (sécurité)
- `id`, `public_id` (dans métadonnées)
- `created_at`, `updated_at` (dans métadonnées)
- `owner_id`, `created_by` (dans métadonnées)

### Actions personnalisées

Modifiez les actions dans la route de liste:

```python
actions = [
    {
        "label": "Voir",
        "url": "/admin/User/{id}",
        "color": "blue",
    },
    {
        "label": "Archiver",
        "url": "/admin/users/{id}/archive",
        "color": "yellow",
        "confirm": "Archiver cet utilisateur ?",
    },
]
```

## 🧪 Tests

Les tests d'intégration sont disponibles:

```bash
# Tests vue détail
pytest tests/integration/api/test_admin_detail_route.py

# Tests actions en masse
pytest tests/integration/api/test_admin_bulk_actions.py

# Tests middleware et CSRF
pytest tests/unit/core/middleware/test_admin_middleware.py
pytest tests/unit/core/security/test_csrf.py
```

## 📊 Exemple complet

```python
# 1. Démarrer l'application
./scripts/docker-dev.sh up

# 2. Se connecter en tant qu'admin
# POST /auth/login
# { "email": "admin@example.com", "password": "..." }

# 3. Accéder à la liste des utilisateurs
# GET /admin/users

# 4. Voir le détail d'un utilisateur
# Cliquer sur "Voir" → /admin/User/{id}

# 5. Sélectionner plusieurs utilisateurs
# Cocher les checkboxes

# 6. Exporter en CSV
# Cliquer "Exporter CSV"

# 7. Supprimer en masse
# Cliquer "Supprimer" → Confirmer
```

## 🔗 Routes disponibles

| Route | Méthode | Description |
|-------|---------|-------------|
| `/admin/users` | GET | Liste des utilisateurs |
| `/admin/User/{id}` | GET | Détail d'un utilisateur |
| `/admin/User/bulk-export` | POST | Export CSV |
| `/admin/User/bulk-delete` | POST | Suppression groupée |

## 💡 Astuces

1. **Recherche flexible:** L'ID peut être UUID ou ObjectId
2. **Sélection rapide:** "Tout sélectionner" pour actions en masse
3. **Logs traçables:** Toutes les actions admin sont loggées
4. **Soft delete:** Les suppressions sont réversibles
5. **CSRF auto:** Protection automatique sur tous les formulaires

## 🚨 Restrictions

- ❌ Seuls les utilisateurs ADMIN/SUPER_ADMIN peuvent accéder
- ❌ Les actions de lecture (GET) nécessitent authentification
- ❌ Les actions d'écriture (POST/DELETE) nécessitent rôle admin
- ❌ Les tokens CSRF expirent après 1 heure
