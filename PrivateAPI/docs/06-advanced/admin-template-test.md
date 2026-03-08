# Comment tester le template Admin UI

Ce guide explique comment lancer et visualiser le template admin avec TailwindCSS et Alpine.js.

## Méthode 1: Docker (Recommandé)

### 1. Lancer les services avec Docker

```bash
./scripts/docker-dev.sh up
```

Cela va démarrer:
- API FastAPI sur http://localhost:8000
- MongoDB Express sur http://localhost:8081
- Redis Commander sur http://localhost:8082

### 2. Accéder à la page de test

Ouvrez votre navigateur et allez sur:

```
http://localhost:8000/admin/test
```

### 3. Voir les logs

```bash
./scripts/docker-dev.sh logs api
```

### 4. Arrêter les services

```bash
./scripts/docker-dev.sh down
```

---

## Méthode 2: Développement local

### 1. Activer l'environnement virtuel

```bash
source .venv/bin/activate  # Linux/macOS
# OU
.venv\Scripts\activate  # Windows
```

### 2. Installer les dépendances

```bash
pip install -r requirements-dev.txt
```

### 3. Copier les variables d'environnement

```bash
cp .env.example .env
```

### 4. Démarrer MongoDB et Redis (requis)

#### Option A: Docker pour les services uniquement
```bash
docker-compose up -d mongodb redis
```

#### Option B: Services locaux
Assurez-vous que MongoDB et Redis sont en cours d'exécution sur votre machine.

### 5. Lancer l'application

```bash
# Avec uvicorn (recommandé pour le dev)
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# OU directement avec Python
python app/main.py
```

### 6. Accéder à la page de test

Ouvrez votre navigateur et allez sur:

```
http://localhost:8000/admin/test
```

---

## Fonctionnalités à tester

### 1. Layout Responsive
- **Mobile** (< 1024px):
  - Sidebar cachée par défaut
  - Bouton hamburger dans la navbar
  - Clic sur le bouton ouvre la sidebar avec overlay
  - Clic sur l'overlay ferme la sidebar

- **Desktop** (≥ 1024px):
  - Sidebar visible en permanence
  - Pas de bouton hamburger
  - Pas d'overlay

### 2. Composants Alpine.js

#### Sidebar Toggle
- Cliquez sur le bouton hamburger (mobile)
- La sidebar devrait glisser depuis la gauche
- Un overlay semi-transparent devrait apparaître
- Clic sur l'overlay ferme la sidebar

#### User Menu Dropdown
- Cliquez sur le bouton utilisateur en bas de la sidebar
- Le menu devrait s'ouvrir vers le haut avec animation
- Contient: Profile, Paramètres, Déconnexion
- Clic à l'extérieur ferme le menu

#### Notifications Dropdown
- Cliquez sur l'icône de notification dans la navbar
- Badge rouge avec point
- Dropdown s'ouvre en dessous avec animation
- Affiche une liste de notifications

#### Modal Demo
- Cliquez sur "Ouvrir Modal"
- Modal apparaît au centre avec overlay
- Boutons "Annuler" et "OK" ferment le modal
- Clic sur overlay ferme le modal

#### Tabs Demo
- Cliquez sur Tab 1, Tab 2, Tab 3
- Le contenu change instantanément
- La bordure bleue indique l'onglet actif

#### Counter Demo
- Cliquez sur "+" pour incrémenter
- Cliquez sur "-" pour décrémenter
- Le nombre change instantanément

#### Search Demo
- Tapez dans le champ de recherche
- Le texte s'affiche en temps réel en dessous

### 3. TailwindCSS
- Vérifiez que les couleurs, espacements et bordures s'affichent correctement
- Les hover states devraient fonctionner (changement de couleur au survol)
- Les transitions devraient être fluides

---

## Debug et Troubleshooting

### Le CSS ne se charge pas

1. Vérifiez que le fichier CSS existe:
```bash
ls -l app/static/css/output.css
```

2. Rebuild le CSS si nécessaire:
```bash
npm run build:css
```

3. Vérifiez les logs du serveur pour les erreurs de chargement de fichiers statiques

### Alpine.js ne fonctionne pas

1. Ouvrez la console du navigateur (F12)
2. Vérifiez qu'il n'y a pas d'erreurs JavaScript
3. Vérifiez que Alpine.js est chargé:
```javascript
// Dans la console
Alpine.version
// Devrait retourner "3.x.x"
```

### 404 sur /admin/test

1. Vérifiez que la route est bien enregistrée:
```bash
grep -r "admin_router" app/main.py
```

2. Vérifiez les logs du serveur au démarrage

3. Accédez à la documentation interactive:
```
http://localhost:8000/docs
```
Vous devriez voir l'endpoint `/admin/test`

### Les templates ne se rechargent pas

Si vous modifiez les templates et que les changements ne s'affichent pas:

1. **Avec uvicorn --reload**: Les changements Python sont détectés mais pas les templates
   - Solution: Rafraîchir le navigateur (Ctrl+R ou Cmd+R)
   - Pour les templates: Ctrl+Shift+R (hard refresh)

2. **Cache du navigateur**:
   - Ouvrez DevTools (F12)
   - Allez dans Network
   - Cochez "Disable cache"

---

## Endpoints disponibles

| Endpoint | Description |
|----------|-------------|
| `GET /admin/test` | Page de test du template admin |
| `GET /docs` | Documentation Swagger (mode DEBUG uniquement) |
| `GET /health` | Health check de l'API |
| `GET /ready` | Readiness check (DB + Redis) |

---

## Prochaines étapes

Une fois le template validé, vous pouvez:

1. Créer les templates pour les vues CRUD réelles:
   - `app/templates/admin/list.html` (liste avec pagination)
   - `app/templates/admin/form.html` (création/édition)
   - `app/templates/admin/detail.html` (détail d'un item)

2. Utiliser l'AdminUIGenerator pour générer automatiquement les routes

3. Ajouter les modèles avec `admin_ui=True` dans leur `ModelConfig`

4. Personnaliser les composants Alpine.js selon vos besoins
