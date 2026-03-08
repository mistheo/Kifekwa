# Tests des Templates Admin UI

Ce document explique comment tester les templates et composants de l'AdminUI kifekwa.

## Structure des tests

Les tests des templates se trouvent dans: `tests/unit/templates/test_admin_templates.py`

## Lancer les tests

### Avec Docker (Recommandé)

```bash
./scripts/docker-dev.sh shell
pytest tests/unit/templates/test_admin_templates.py -v
```

### En local

```bash
source .venv/bin/activate
pytest tests/unit/templates/test_admin_templates.py -v
```

### Tous les tests de templates

```bash
pytest tests/unit/templates/ -v
```

### Avec couverture de code

```bash
pytest tests/unit/templates/ --cov=app/templates --cov-report=html
```

## Classes de tests

### 1. TestBaseTemplate

Tests du template de base (`base.html`).

**Tests:**
- ✅ Rendu sans erreur
- ✅ Inclusion de TailwindCSS
- ✅ Inclusion d'Alpine.js
- ✅ Rendu avec contexte utilisateur
- ✅ Structure de la sidebar

**Exemple:**
```python
def test_base_template_renders(templates, mock_request):
    """Test that base template renders without errors."""
    response = templates.TemplateResponse(
        "base.html",
        {"request": mock_request},
    )
    assert response.status_code == 200
```

### 2. TestTableComponent

Tests du composant table (`components/table.html`).

**Tests:**
- ✅ Rendu avec liste vide
- ✅ Rendu avec items
- ✅ Colonnes triables
- ✅ Boutons d'action
- ✅ Formatage de dates
- ✅ Format boolean (icônes)
- ✅ Format badge

**Cas testés:**
```python
# Empty state
items = []
columns = [{"key": "id", "label": "ID"}]
# Expected: "Aucun élément trouvé"

# With data
items = [{"id": "1", "name": "Item 1"}]
columns = [{"key": "name", "label": "Name", "sortable": True}]
# Expected: "Item 1" visible, sort links present

# With actions
actions = [
    {"label": "View", "url": "/items/{id}", "color": "blue"}
]
# Expected: Action buttons rendered
```

### 3. TestFormComponent

Tests du composant formulaire (`components/form.html`).

**Tests:**
- ✅ Champs basiques (text, email)
- ✅ Textarea avec rows
- ✅ Select avec options
- ✅ Affichage des erreurs
- ✅ Checkbox
- ✅ Radio buttons
- ✅ Champs requis
- ✅ Textes d'aide

**Cas testés:**
```python
# Basic fields
fields = [
    {"name": "username", "label": "Username", "type": "text", "required": True}
]
# Expected: Input field with required attribute

# With errors
errors = {"email": "Invalid format"}
# Expected: Error message in red, border-red-300 class

# Select field
fields = [{
    "name": "role",
    "type": "select",
    "options": [
        {"value": "user", "label": "User"},
        {"value": "admin", "label": "Admin"}
    ]
}]
# Expected: Select dropdown with options
```

### 4. TestPaginationComponent

Tests du composant pagination (`components/pagination.html`).

**Tests:**
- ✅ Page unique (pas de pagination)
- ✅ Pages multiples
- ✅ Première page (Previous disabled)
- ✅ Dernière page (Next disabled)
- ✅ Affichage "X à Y sur Z"
- ✅ Navigation responsive

**Cas testés:**
```python
# Multiple pages
context = {
    "page": 2,
    "pages": 5,
    "total": 50,
    "page_size": 10
}
# Expected: "11 à 20 sur 50 résultats"

# First page
context = {"page": 1, "pages": 5, "total": 50}
# Expected: Previous button disabled (cursor-not-allowed)

# Last page
context = {"page": 5, "pages": 5, "total": 50}
# Expected: Next button disabled
```

### 5. TestAlertsComponent

Tests du composant alertes (`components/alerts.html`).

**Tests:**
- ✅ Type success (vert)
- ✅ Type error (rouge)
- ✅ Type warning (jaune)
- ✅ Type info (bleu)
- ✅ Avec titre
- ✅ Sans message (ne rend rien)
- ✅ Bouton fermeture

**Cas testés:**
```python
# Success alert
context = {
    "alert_type": "success",
    "alert_message": "Operation successful!",
    "alert_title": "Success"
}
# Expected: Green background (bg-green-50), success icon

# Error alert
context = {
    "alert_type": "error",
    "alert_message": "An error occurred"
}
# Expected: Red background (bg-red-50), error icon

# No message
context = {}
# Expected: Empty or minimal output
```

### 6. TestAdminTestTemplate

Tests du template de test admin (`admin/test.html`).

**Tests:**
- ✅ Rendu de la page
- ✅ Cartes de statistiques
- ✅ Composants de démo (Modal, Tabs, Counter, Search)

## Fixtures utilisées

### templates

Fixture qui retourne une instance `Jinja2Templates`.

```python
@pytest.fixture
def templates() -> Jinja2Templates:
    """Get Jinja2 templates instance."""
    return Jinja2Templates(directory="app/templates")
```

### mock_request

Fixture qui crée une requête HTTP factice.

```python
@pytest.fixture
def mock_request() -> Request:
    """Create a mock request for template rendering."""
    app = create_application()
    client = TestClient(app)
    with client:
        response = client.get("/admin/test")
        return response.request
```

### mock_user

Fixture qui crée un contexte utilisateur factice.

```python
@pytest.fixture
def mock_user() -> UserContext:
    """Create a mock user context."""
    return UserContext(
        id="user123",
        email="test@example.com",
        role=UserRole.ADMIN,
        username="testuser",
    )
```

## Bonnes pratiques

### 1. Tester le rendu de base

Toujours vérifier que le template rend sans erreur:

```python
def test_component_renders(templates, mock_request):
    response = templates.TemplateResponse("component.html", {"request": mock_request})
    assert response.status_code == 200
```

### 2. Tester le contenu

Vérifier que les données attendues sont présentes:

```python
def test_content_is_present(templates, mock_request):
    context = {"items": [{"name": "Item 1"}]}
    response = templates.TemplateResponse("table.html", context)
    content = response.body.decode()
    assert "Item 1" in content
```

### 3. Tester les classes CSS

Vérifier que les classes TailwindCSS sont appliquées:

```python
def test_css_classes(templates, mock_request):
    context = {"alert_type": "success"}
    response = templates.TemplateResponse("alert.html", context)
    content = response.body.decode()
    assert "bg-green-50" in content
```

### 4. Tester les cas limites

Toujours tester les edge cases:

```python
# Liste vide
items = []
# Valeur None
value = None
# Chaîne vide
text = ""
# Page unique pour pagination
pages = 1
```

### 5. Tester les comportements conditionnels

Tester les branches if/else:

```python
# Avec actions
context = {"actions": [...]}
# Sans actions
context = {}

# Avec erreurs
context = {"errors": {"field": "error"}}
# Sans erreurs
context = {"errors": {}}
```

## Validation HTML

Pour valider le HTML généré, vous pouvez utiliser `html5lib`:

```bash
pip install html5lib
```

```python
import html5lib

def test_valid_html(templates, mock_request):
    response = templates.TemplateResponse("base.html", {"request": mock_request})
    content = response.body.decode()

    # Parse HTML
    parser = html5lib.HTMLParser(strict=True)
    try:
        parser.parse(content)
    except Exception as e:
        pytest.fail(f"Invalid HTML: {e}")
```

## Métriques de couverture

Objectif: **80% de couverture** pour les templates.

Commandes:

```bash
# Générer le rapport de couverture
pytest tests/unit/templates/ --cov=app/templates --cov-report=term-missing

# Rapport HTML
pytest tests/unit/templates/ --cov=app/templates --cov-report=html

# Ouvrir le rapport
open htmlcov/index.html  # macOS
xdg-open htmlcov/index.html  # Linux
```

## Debugging

### Afficher le HTML rendu

```python
def test_debug_output(templates, mock_request):
    response = templates.TemplateResponse("component.html", {"request": mock_request})
    content = response.body.decode()
    print("\n" + "="*80)
    print(content)
    print("="*80 + "\n")
```

### Utiliser pytest -s

Pour voir les prints:

```bash
pytest tests/unit/templates/test_admin_templates.py -v -s
```

### Breakpoint

Utiliser `breakpoint()` pour déboguer:

```python
def test_with_breakpoint(templates, mock_request):
    response = templates.TemplateResponse("component.html", {"request": mock_request})
    breakpoint()  # Pause ici
    assert response.status_code == 200
```

## Tests d'intégration

Pour tester les templates avec de vraies données:

```python
@pytest.mark.integration
async def test_template_with_real_data(templates, mock_request):
    # Créer des données réelles en DB
    from app.models.user import User
    user = User(username="test", email="test@example.com")
    await user.save()

    # Render template
    response = templates.TemplateResponse(
        "admin/users.html",
        {"request": mock_request, "users": [user]}
    )
    content = response.body.decode()
    assert "test@example.com" in content

    # Cleanup
    await user.delete()
```

## Résumé des commandes

```bash
# Lancer tous les tests de templates
pytest tests/unit/templates/ -v

# Avec couverture
pytest tests/unit/templates/ --cov --cov-report=html

# Tests spécifiques
pytest tests/unit/templates/test_admin_templates.py::TestTableComponent -v

# Avec output
pytest tests/unit/templates/ -v -s

# Marqueurs
pytest -m unit  # Seulement tests unitaires
pytest -m integration  # Seulement tests d'intégration
```

## Prochaines étapes

1. Ajouter des tests E2E avec Playwright/Selenium
2. Tests de performance de rendu
3. Tests d'accessibilité (ARIA, keyboard navigation)
4. Tests de responsive design
5. Tests visuels (screenshot regression)
