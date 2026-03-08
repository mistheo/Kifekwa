# Composants Réutilisables - Guide d'utilisation

Ce guide explique comment utiliser les composants génériques de l'AdminUI kifekwa.

## Table des matières

1. [Table Component](#table-component)
2. [Form Component](#form-component)
3. [Pagination Component](#pagination-component)
4. [Alerts Component](#alerts-component)

---

## Table Component

Composant de table générique avec tri, sélection et actions.

### Fichier
`app/templates/components/table.html`

### Usage de base

```jinja
{% set columns = [
    {'key': 'id', 'label': 'ID', 'sortable': True},
    {'key': 'name', 'label': 'Nom', 'sortable': True},
    {'key': 'email', 'label': 'Email', 'sortable': False},
    {'key': 'is_active', 'label': 'Actif', 'format': 'boolean'},
    {'key': 'created_at', 'label': 'Créé le', 'format': 'date', 'sortable': True}
] %}

{% set actions = [
    {'label': 'Voir', 'url': '/admin/users/{id}', 'color': 'blue'},
    {'label': 'Modifier', 'url': '/admin/users/{id}/edit', 'color': 'yellow'},
    {'label': 'Supprimer', 'url': '/admin/users/{id}/delete', 'color': 'red', 'confirm': 'Êtes-vous sûr ?'}
] %}

{% include 'components/table.html' %}
```

### Paramètres

| Paramètre | Type | Obligatoire | Défaut | Description |
|-----------|------|-------------|--------|-------------|
| `items` | list | ✅ | - | Liste des items à afficher |
| `columns` | list | ✅ | - | Définition des colonnes |
| `table_id` | str | ❌ | 'data-table' | ID HTML de la table |
| `selectable` | bool | ❌ | False | Activer la sélection par checkbox |
| `actions` | list | ❌ | None | Boutons d'action pour chaque ligne |
| `empty_message` | str | ❌ | 'Aucun élément trouvé' | Message si liste vide |
| `sort_by` | str | ❌ | None | Champ de tri actuel |
| `sort_order` | str | ❌ | None | Ordre de tri ('asc'/'desc') |

### Formats de colonnes

- **`text`** (défaut): Texte simple
- **`badge`**: Badge coloré
- **`date`**: Formatage de date (JJ/MM/AAAA HH:MM)
- **`boolean`**: Icône ✓ ou ✗

### Exemple avec sélection

```jinja
<div x-data="{ selected: [], selectAll: false, toggleAll() { this.selected = this.selectAll ? {{ items | map(attribute='id') | list | tojson }} : [] } }">
    {% set selectable = True %}
    {% include 'components/table.html' %}

    <!-- Bulk actions -->
    <div x-show="selected.length > 0" class="mt-4">
        <button @click="console.log('Selected:', selected)" class="px-4 py-2 bg-blue-500 text-white rounded">
            Traiter <span x-text="selected.length"></span> sélectionnés
        </button>
    </div>
</div>
```

---

## Form Component

Composant de formulaire générique avec validation et états.

### Fichier
`app/templates/components/form.html`

### Usage de base

```jinja
{% set fields = [
    {
        'name': 'username',
        'label': 'Nom d\'utilisateur',
        'type': 'text',
        'required': True,
        'placeholder': 'john_doe',
        'help': 'Entre 3 et 50 caractères'
    },
    {
        'name': 'email',
        'label': 'Email',
        'type': 'email',
        'required': True
    },
    {
        'name': 'password',
        'label': 'Mot de passe',
        'type': 'password',
        'required': True
    },
    {
        'name': 'role',
        'label': 'Rôle',
        'type': 'select',
        'required': True,
        'options': [
            {'value': 'user', 'label': 'Utilisateur'},
            {'value': 'admin', 'label': 'Administrateur'}
        ]
    },
    {
        'name': 'bio',
        'label': 'Biographie',
        'type': 'textarea',
        'rows': 4,
        'placeholder': 'Parlez-nous de vous...'
    },
    {
        'name': 'is_active',
        'label': 'Compte actif',
        'type': 'checkbox',
        'value': True
    }
] %}

{% set form_action = '/admin/users/create' %}
{% set submit_label = 'Créer l\'utilisateur' %}
{% set cancel_url = '/admin/users' %}

{% include 'components/form.html' %}
```

### Paramètres

| Paramètre | Type | Obligatoire | Défaut | Description |
|-----------|------|-------------|--------|-------------|
| `fields` | list | ✅ | - | Définition des champs |
| `form_action` | str | ❌ | '' | URL de soumission |
| `form_method` | str | ❌ | 'POST' | Méthode HTTP |
| `form_id` | str | ❌ | 'generic-form' | ID HTML du formulaire |
| `submit_label` | str | ❌ | 'Enregistrer' | Texte du bouton submit |
| `cancel_url` | str | ❌ | None | URL du bouton annuler |
| `errors` | dict | ❌ | {} | Erreurs de validation |

### Types de champs

- **`text`**: Champ texte simple
- **`email`**: Champ email avec validation
- **`password`**: Champ mot de passe masqué
- **`number`**: Champ numérique
- **`date`**: Sélecteur de date
- **`textarea`**: Zone de texte multiligne
- **`select`**: Liste déroulante
- **`checkbox`**: Case à cocher
- **`radio`**: Boutons radio

### Exemple avec erreurs

```python
# Dans votre route FastAPI
errors = {
    'username': 'Ce nom d\'utilisateur est déjà pris',
    'email': 'Format d\'email invalide'
}

return templates.TemplateResponse(
    "admin/form.html",
    {
        "request": request,
        "fields": fields,
        "errors": errors
    }
)
```

---

## Pagination Component

Composant de pagination avec navigation et informations.

### Fichier
`app/templates/components/pagination.html`

### Usage de base

```jinja
{% set page = 2 %}
{% set pages = 10 %}
{% set total = 95 %}
{% set page_size = 10 %}

{% include 'components/pagination.html' %}
```

### Paramètres

| Paramètre | Type | Obligatoire | Défaut | Description |
|-----------|------|-------------|--------|-------------|
| `page` | int | ✅ | - | Page actuelle |
| `pages` | int | ✅ | - | Nombre total de pages |
| `total` | int | ✅ | - | Nombre total d'items |
| `page_size` | int | ❌ | 10 | Items par page |
| `show_info` | bool | ❌ | True | Afficher "X à Y sur Z" |

### Exemple complet avec table

```jinja
<div class="space-y-4">
    <!-- Table -->
    {% include 'components/table.html' %}

    <!-- Pagination -->
    {% include 'components/pagination.html' %}
</div>
```

### Calcul automatique

```python
# Dans votre route FastAPI
page = request.query_params.get('page', 1)
page_size = 10

total = await Model.count()
pages = (total + page_size - 1) // page_size if total > 0 else 1

items = await Model.find().skip((page - 1) * page_size).limit(page_size).to_list()

return templates.TemplateResponse(
    "admin/list.html",
    {
        "request": request,
        "items": items,
        "page": page,
        "pages": pages,
        "total": total,
        "page_size": page_size
    }
)
```

---

## Alerts Component

Composant d'alertes avec 4 types et fermeture automatique.

### Fichier
`app/templates/components/alerts.html`

### Usage de base

```jinja
<!-- Success Alert -->
{% set alert_type = 'success' %}
{% set alert_message = 'L\'utilisateur a été créé avec succès !' %}
{% set alert_title = 'Succès' %}
{% include 'components/alerts.html' %}

<!-- Error Alert -->
{% set alert_type = 'error' %}
{% set alert_message = 'Une erreur est survenue lors de la suppression.' %}
{% set alert_title = 'Erreur' %}
{% include 'components/alerts.html' %}

<!-- Warning Alert -->
{% set alert_type = 'warning' %}
{% set alert_message = 'Cette action ne peut pas être annulée.' %}
{% include 'components/alerts.html' %}

<!-- Info Alert -->
{% set alert_type = 'info' %}
{% set alert_message = 'Vos modifications ont été enregistrées.' %}
{% include 'components/alerts.html' %}
```

### Paramètres

| Paramètre | Type | Obligatoire | Défaut | Description |
|-----------|------|-------------|--------|-------------|
| `alert_message` | str | ✅ | - | Message de l'alerte |
| `alert_type` | str | ❌ | 'info' | Type: success/error/warning/info |
| `alert_title` | str | ❌ | None | Titre optionnel |
| `dismissible` | bool | ❌ | True | Bouton de fermeture |
| `icon` | bool | ❌ | True | Afficher l'icône |

### Types d'alertes

- **`success`**: Vert - Opération réussie
- **`error`**: Rouge - Erreur critique
- **`warning`**: Jaune - Avertissement
- **`info`**: Bleu - Information

### Exemple avec Flash Messages

```python
# Dans votre route FastAPI (après action)
from fastapi.responses import RedirectResponse

# Succès
response = RedirectResponse(url='/admin/users', status_code=303)
response.set_cookie(
    key='flash_message',
    value='L\'utilisateur a été créé !',
    max_age=5
)
response.set_cookie(key='flash_type', value='success', max_age=5)
return response
```

```jinja
<!-- Dans votre template -->
{% if request.cookies.get('flash_message') %}
    {% set alert_message = request.cookies.get('flash_message') %}
    {% set alert_type = request.cookies.get('flash_type', 'info') %}
    {% include 'components/alerts.html' %}
{% endif %}
```

---

## Exemple complet: Page de liste CRUD

```jinja
{% extends "base.html" %}

{% block title %}Liste des Utilisateurs{% endblock %}
{% block page_title %}Utilisateurs{% endblock %}

{% block content %}
<div class="max-w-7xl mx-auto space-y-6">
    <!-- Header avec actions -->
    <div class="flex justify-between items-center">
        <h2 class="text-2xl font-bold text-gray-900">Gestion des utilisateurs</h2>
        <a href="/admin/users/create" class="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700">
            Créer un utilisateur
        </a>
    </div>

    <!-- Alerts -->
    {% if success_message %}
        {% set alert_type = 'success' %}
        {% set alert_message = success_message %}
        {% include 'components/alerts.html' %}
    {% endif %}

    <!-- Search -->
    <div class="bg-white rounded-lg shadow-sm p-4">
        <form method="GET" class="flex gap-4">
            <input
                type="text"
                name="search"
                value="{{ search|default('') }}"
                placeholder="Rechercher..."
                class="flex-1 rounded-md border-gray-300 shadow-sm"
            >
            <button type="submit" class="px-4 py-2 bg-blue-600 text-white rounded-lg">
                Rechercher
            </button>
        </form>
    </div>

    <!-- Table with selection -->
    <div x-data="{ selected: [], selectAll: false, toggleAll() { this.selected = this.selectAll ? {{ items | map(attribute='id') | list | tojson }} : [] } }">
        {% set columns = [
            {'key': 'username', 'label': 'Utilisateur', 'sortable': True},
            {'key': 'email', 'label': 'Email', 'sortable': True},
            {'key': 'role', 'label': 'Rôle', 'format': 'badge'},
            {'key': 'is_active', 'label': 'Actif', 'format': 'boolean'},
            {'key': 'created_at', 'label': 'Créé le', 'format': 'date', 'sortable': True}
        ] %}

        {% set actions = [
            {'label': 'Voir', 'url': '/admin/users/{id}', 'color': 'blue'},
            {'label': 'Modifier', 'url': '/admin/users/{id}/edit', 'color': 'yellow'},
            {'label': 'Supprimer', 'url': '/admin/users/{id}/delete', 'color': 'red', 'confirm': 'Confirmer la suppression ?'}
        ] %}

        {% set selectable = True %}
        {% include 'components/table.html' %}

        <!-- Bulk actions -->
        <div x-show="selected.length > 0" class="mt-4 p-4 bg-blue-50 rounded-lg">
            <div class="flex items-center justify-between">
                <span class="text-sm text-blue-900">
                    <span x-text="selected.length"></span> élément(s) sélectionné(s)
                </span>
                <div class="space-x-2">
                    <button class="px-4 py-2 bg-red-600 text-white rounded-lg">
                        Supprimer la sélection
                    </button>
                </div>
            </div>
        </div>
    </div>

    <!-- Pagination -->
    {% include 'components/pagination.html' %}
</div>
{% endblock %}
```

---

## Bonnes pratiques

### 1. Réutilisabilité
Toujours définir les variables avant d'inclure le composant:
```jinja
{% set columns = [...] %}
{% include 'components/table.html' %}
```

### 2. Responsive
Les composants sont responsives par défaut (mobile-first avec TailwindCSS)

### 3. Accessibilité
- Les formulaires ont des labels associés
- Les boutons ont des attributs ARIA
- La navigation est accessible au clavier

### 4. Performance
- Utiliser `with context` seulement si nécessaire
- Limiter le nombre d'items affichés (pagination)
- Lazy load pour les images dans les tables

### 5. Customisation
Vous pouvez surcharger les classes TailwindCSS:
```jinja
{% set table_id = 'custom-table' %}
{# Ajoutez du CSS custom si besoin #}
<style>
    #custom-table tbody tr:hover {
        background-color: #f0f9ff;
    }
</style>
```

---

## Prochaines étapes

1. Créer vos propres variantes de composants
2. Ajouter des composants spécifiques métier
3. Intégrer avec l'AdminUIGenerator pour la génération automatique
