# Admin Setup Guide

Ce guide explique comment configurer et utiliser le système d'administration de kifekwa.

## Initialisation du Super Admin par défaut

### Méthode 1 : Via le script d'installation

Exécutez le script d'installation pour créer automatiquement le compte super admin :

```bash
python setup/admin_setup.py
```

Cela créera un compte avec les identifiants suivants :

- **Username**: `iamsuperadmin`
- **Password**: `default1234@superadmin`
- **Email**: `superadmin@kifekwa.local`
- **Role**: `SUPER_ADMIN`

### Méthode 2 : Via Docker

Si vous utilisez Docker, ajoutez cette commande au démarrage :

```bash
./scripts/docker-dev.sh shell
python setup/admin_setup.py
```

## Accès à l'interface d'administration

### Connexion

1. Accédez à l'URL : `http://localhost:8000/admin`
2. Vous serez redirigé vers la page de login : `http://localhost:8000/admin/login`
3. Entrez vos identifiants :
   - Username: `iamsuperadmin`
   - Password: `default1234@superadmin`
4. Après connexion, vous serez redirigé vers le dashboard : `http://localhost:8000/admin/dashboard`

### Routes disponibles

- `GET /admin` - Redirection vers dashboard ou login selon l'authentification
- `GET /admin/login` - Page de connexion
- `POST /admin/login` - Authentification
- `GET /admin/logout` - Déconnexion
- `GET /admin/dashboard` - Dashboard principal avec onglets
- `GET /admin/dashboard/api` - API JSON pour le dashboard

## Permissions

### Qui peut accéder à l'admin ?

Seuls les utilisateurs avec les rôles suivants peuvent accéder à l'interface admin :

- `ADMIN` - Administrateur avec privilèges élevés
- `SUPER_ADMIN` - Super administrateur avec tous les privilèges

### Création d'autres administrateurs

Une fois connecté en tant que super admin, vous pouvez créer d'autres comptes admin via l'API :

```python
from app.models.user import User, UserRole
from app.utils.security import hash_password

admin_user = User(
    username="new_admin",
    email="admin@example.com",
    hashed_password=hash_password("secure_password"),
    role=UserRole.ADMIN,
    email_verified=True,
    is_active=True,
)
await admin_user.insert()
```

## Fonctionnalités du Dashboard

### Onglet "Vue d'ensemble"

- 4 cartes statistiques :
  - Nombre total de modèles
  - Total de documents
  - Statistiques hebdomadaires
  - Statistiques mensuelles
- Graphique d'activité (7 derniers jours)
- Graphique de distribution par modèle (donut)

### Onglet "Métriques détaillées"

- Tableau complet avec toutes les métriques par modèle :
  - Total, Actifs, Supprimés
  - Créés aujourd'hui/semaine/mois
  - Dernière création

### Onglet "Activité"

- Graphique d'activité en pleine largeur
- Cartes individuelles par modèle avec statistiques détaillées

## Sécurité

### Changement du mot de passe par défaut

⚠️ **IMPORTANT** : Changez le mot de passe par défaut en production !

```python
from app.models.user import User
from app.utils.security import hash_password

# Récupérer le super admin
super_admin = await User.find_by_username("iamsuperadmin")

# Changer le mot de passe
super_admin.hashed_password = hash_password("nouveau_mot_de_passe_securise")
await super_admin.save()
```

### Session et cookies

- Les sessions admin utilisent des cookies HTTP-only
- Durée de session : 30 minutes
- Les cookies sont automatiquement supprimés lors de la déconnexion

### Bonnes pratiques

1. **Changez toujours le mot de passe par défaut**
2. Utilisez des mots de passe forts (minimum 12 caractères)
3. Activez l'authentification à deux facteurs (à implémenter)
4. Limitez le nombre de comptes super admin
5. Auditez régulièrement les connexions admin

## Dépannage

### Impossible de se connecter

1. Vérifiez que le compte existe :
   ```python
   user = await User.find_by_username("iamsuperadmin")
   print(f"User exists: {user is not None}")
   print(f"Role: {user.role if user else 'N/A'}")
   print(f"Is active: {user.is_active if user else 'N/A'}")
   ```

2. Vérifiez que le mot de passe est correct :
   ```python
   from app.utils.security import verify_password
   is_valid = verify_password("default1234@superadmin", user.hashed_password)
   print(f"Password valid: {is_valid}")
   ```

3. Vérifiez les logs d'application pour plus de détails

### Le compte a été désactivé

Réactivez le compte :

```python
user = await User.find_by_username("iamsuperadmin")
user.is_active = True
await user.save()
```

### Réinitialiser complètement le super admin

Supprimez et recréez le compte :

```bash
python setup/admin_setup.py
```

Le script détectera si le compte existe déjà et ne le recréera que s'il a été supprimé.

## API d'administration

### Utilisation de l'API JSON

Pour accéder aux données du dashboard via API :

```bash
# Récupérer le token d'authentification
TOKEN=$(curl -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username": "iamsuperadmin", "password": "default1234@superadmin"}' \
  | jq -r '.access_token')

# Accéder au dashboard via API
curl http://localhost:8000/admin/dashboard/api \
  -H "Authorization: Bearer $TOKEN"
```

## Personnalisation

### Modifier le template de login

Le template de login se trouve dans : `app/templates/admin/login.html`

### Modifier le dashboard

Les templates du dashboard se trouvent dans :
- `app/templates/admin/dashboard.html` - Template principal
- `app/templates/components/detail.html` - Template de détail

### Ajouter des modèles au dashboard

Les modèles sont automatiquement détectés via le `ModelRegistry`. Il suffit d'enregistrer un modèle avec `admin_ui=True` :

```python
@crud_model(
    table_name="my_model",
    admin_ui=True,  # Active l'affichage dans l'admin
    # ...
)
class MyModel(BaseFastForgeDocument):
    # ...
    pass
```
