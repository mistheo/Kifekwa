# Alpine.js - Exemples d'utilisation

Ce document présente des exemples d'utilisation d'Alpine.js dans les templates kifekwa Admin UI.

## Table des matières

1. [Directives de base](#directives-de-base)
2. [Composants interactifs](#composants-interactifs)
3. [Intégration avec Jinja2](#intégration-avec-jinja2)
4. [Bonnes pratiques](#bonnes-pratiques)

---

## Directives de base

### x-data
Définit un composant Alpine.js avec son état réactif.

```html
<div x-data="{ open: false }">
    <button @click="open = !open">Toggle</button>
    <div x-show="open">Contenu visible</div>
</div>
```

### x-show / x-if
Affichage conditionnel.

```html
<!-- x-show: CSS display toggle (l'élément reste dans le DOM) -->
<div x-data="{ visible: true }">
    <div x-show="visible">Je suis visible</div>
</div>

<!-- x-if: Suppression/ajout du DOM (template required) -->
<div x-data="{ exists: true }">
    <template x-if="exists">
        <div>Je suis dans le DOM</div>
    </template>
</div>
```

### x-text / x-html
Affichage de texte ou HTML.

```html
<div x-data="{ message: 'Hello World' }">
    <!-- UTILISER x-text au lieu de {{ }} pour éviter conflit avec Jinja2 -->
    <p x-text="message"></p>

    <!-- Pour du HTML -->
    <div x-html="'<strong>Bold text</strong>'"></div>
</div>
```

### x-bind (ou :)
Liaison d'attributs.

```html
<div x-data="{ isActive: true }">
    <!-- Syntaxe complète -->
    <div x-bind:class="isActive ? 'bg-blue-500' : 'bg-gray-500'"></div>

    <!-- Syntaxe courte -->
    <div :class="isActive ? 'bg-blue-500' : 'bg-gray-500'"></div>
</div>
```

### x-on (ou @)
Gestion des événements.

```html
<div x-data="{ count: 0 }">
    <!-- Syntaxe complète -->
    <button x-on:click="count++">Increment</button>

    <!-- Syntaxe courte -->
    <button @click="count++">Increment</button>

    <p x-text="count"></p>
</div>
```

### x-model
Liaison bidirectionnelle (two-way binding).

```html
<div x-data="{ search: '' }">
    <input type="text" x-model="search" placeholder="Rechercher...">
    <p>Vous cherchez: <span x-text="search"></span></p>
</div>
```

---

## Composants interactifs

### 1. Modal Dialog

```html
<div x-data="{ modalOpen: false }">
    <!-- Trigger Button -->
    <button
        @click="modalOpen = true"
        class="px-4 py-2 bg-blue-500 text-white rounded-lg"
    >
        Ouvrir Modal
    </button>

    <!-- Modal -->
    <div
        x-show="modalOpen"
        class="fixed inset-0 z-50 overflow-y-auto"
        style="display: none;"
    >
        <!-- Overlay -->
        <div
            class="fixed inset-0 bg-black bg-opacity-50"
            @click="modalOpen = false"
        ></div>

        <!-- Modal Content -->
        <div class="relative min-h-screen flex items-center justify-center p-4">
            <div
                @click.outside="modalOpen = false"
                class="relative bg-white rounded-lg shadow-xl max-w-md w-full p-6"
            >
                <h2 class="text-xl font-bold mb-4">Titre du Modal</h2>
                <p class="text-gray-600 mb-6">Contenu du modal...</p>

                <div class="flex justify-end space-x-2">
                    <button
                        @click="modalOpen = false"
                        class="px-4 py-2 bg-gray-200 text-gray-800 rounded-lg"
                    >
                        Annuler
                    </button>
                    <button
                        @click="modalOpen = false"
                        class="px-4 py-2 bg-blue-500 text-white rounded-lg"
                    >
                        Confirmer
                    </button>
                </div>
            </div>
        </div>
    </div>
</div>
```

### 2. Dropdown Menu

```html
<div x-data="{ dropdownOpen: false }" class="relative">
    <!-- Dropdown Button -->
    <button
        @click="dropdownOpen = !dropdownOpen"
        class="px-4 py-2 bg-white border border-gray-300 rounded-lg"
    >
        Options
        <svg class="w-4 h-4 inline-block ml-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 9l-7 7-7-7" />
        </svg>
    </button>

    <!-- Dropdown Menu -->
    <div
        x-show="dropdownOpen"
        @click.outside="dropdownOpen = false"
        x-transition:enter="transition ease-out duration-100"
        x-transition:enter-start="transform opacity-0 scale-95"
        x-transition:enter-end="transform opacity-100 scale-100"
        x-transition:leave="transition ease-in duration-75"
        x-transition:leave-start="transform opacity-100 scale-100"
        x-transition:leave-end="transform opacity-0 scale-95"
        class="absolute right-0 mt-2 w-48 bg-white rounded-lg shadow-lg z-10"
        style="display: none;"
    >
        <a href="#" class="block px-4 py-2 text-gray-800 hover:bg-gray-100">Option 1</a>
        <a href="#" class="block px-4 py-2 text-gray-800 hover:bg-gray-100">Option 2</a>
        <a href="#" class="block px-4 py-2 text-gray-800 hover:bg-gray-100">Option 3</a>
    </div>
</div>
```

### 3. Tabs

```html
<div x-data="{ activeTab: 'tab1' }">
    <!-- Tab Headers -->
    <div class="flex border-b border-gray-200">
        <button
            @click="activeTab = 'tab1'"
            :class="activeTab === 'tab1' ? 'border-blue-500 text-blue-600' : 'border-transparent text-gray-500'"
            class="px-4 py-2 border-b-2 font-medium"
        >
            Tab 1
        </button>
        <button
            @click="activeTab = 'tab2'"
            :class="activeTab === 'tab2' ? 'border-blue-500 text-blue-600' : 'border-transparent text-gray-500'"
            class="px-4 py-2 border-b-2 font-medium"
        >
            Tab 2
        </button>
        <button
            @click="activeTab = 'tab3'"
            :class="activeTab === 'tab3' ? 'border-blue-500 text-blue-600' : 'border-transparent text-gray-500'"
            class="px-4 py-2 border-b-2 font-medium"
        >
            Tab 3
        </button>
    </div>

    <!-- Tab Content -->
    <div class="mt-4">
        <div x-show="activeTab === 'tab1'">
            <p>Contenu du Tab 1</p>
        </div>
        <div x-show="activeTab === 'tab2'">
            <p>Contenu du Tab 2</p>
        </div>
        <div x-show="activeTab === 'tab3'">
            <p>Contenu du Tab 3</p>
        </div>
    </div>
</div>
```

### 4. Accordion

```html
<div x-data="{ activeAccordion: null }">
    <!-- Accordion Item 1 -->
    <div class="border-b border-gray-200">
        <button
            @click="activeAccordion = activeAccordion === 1 ? null : 1"
            class="w-full px-4 py-3 text-left flex justify-between items-center hover:bg-gray-50"
        >
            <span class="font-medium">Section 1</span>
            <svg
                class="w-5 h-5 transition-transform"
                :class="activeAccordion === 1 ? 'rotate-180' : ''"
                fill="none"
                stroke="currentColor"
                viewBox="0 0 24 24"
            >
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 9l-7 7-7-7" />
            </svg>
        </button>
        <div x-show="activeAccordion === 1" x-collapse>
            <div class="px-4 py-3 bg-gray-50">
                <p>Contenu de la section 1</p>
            </div>
        </div>
    </div>

    <!-- Accordion Item 2 -->
    <div class="border-b border-gray-200">
        <button
            @click="activeAccordion = activeAccordion === 2 ? null : 2"
            class="w-full px-4 py-3 text-left flex justify-between items-center hover:bg-gray-50"
        >
            <span class="font-medium">Section 2</span>
            <svg
                class="w-5 h-5 transition-transform"
                :class="activeAccordion === 2 ? 'rotate-180' : ''"
                fill="none"
                stroke="currentColor"
                viewBox="0 0 24 24"
            >
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 9l-7 7-7-7" />
            </svg>
        </button>
        <div x-show="activeAccordion === 2" x-collapse>
            <div class="px-4 py-3 bg-gray-50">
                <p>Contenu de la section 2</p>
            </div>
        </div>
    </div>
</div>
```

### 5. Toast Notifications

```html
<div x-data="{
    toasts: [],
    addToast(message, type = 'info') {
        const id = Date.now();
        this.toasts.push({ id, message, type });
        setTimeout(() => {
            this.toasts = this.toasts.filter(t => t.id !== id);
        }, 3000);
    }
}">
    <!-- Toast Container -->
    <div class="fixed top-4 right-4 z-50 space-y-2">
        <template x-for="toast in toasts" :key="toast.id">
            <div
                x-transition:enter="transition ease-out duration-300"
                x-transition:enter-start="transform translate-x-full opacity-0"
                x-transition:enter-end="transform translate-x-0 opacity-100"
                x-transition:leave="transition ease-in duration-200"
                x-transition:leave-start="transform translate-x-0 opacity-100"
                x-transition:leave-end="transform translate-x-full opacity-0"
                class="px-6 py-4 rounded-lg shadow-lg text-white max-w-sm"
                :class="{
                    'bg-blue-500': toast.type === 'info',
                    'bg-green-500': toast.type === 'success',
                    'bg-yellow-500': toast.type === 'warning',
                    'bg-red-500': toast.type === 'error'
                }"
            >
                <p x-text="toast.message"></p>
            </div>
        </template>
    </div>

    <!-- Example Buttons -->
    <div class="space-x-2">
        <button @click="addToast('Info message', 'info')" class="px-4 py-2 bg-blue-500 text-white rounded">
            Info
        </button>
        <button @click="addToast('Success!', 'success')" class="px-4 py-2 bg-green-500 text-white rounded">
            Success
        </button>
        <button @click="addToast('Warning!', 'warning')" class="px-4 py-2 bg-yellow-500 text-white rounded">
            Warning
        </button>
        <button @click="addToast('Error!', 'error')" class="px-4 py-2 bg-red-500 text-white rounded">
            Error
        </button>
    </div>
</div>
```

### 6. Search with Filter

```html
<div x-data="{
    search: '',
    items: [
        { id: 1, name: 'Item A', category: 'cat1' },
        { id: 2, name: 'Item B', category: 'cat2' },
        { id: 3, name: 'Item C', category: 'cat1' }
    ],
    get filteredItems() {
        return this.items.filter(item =>
            item.name.toLowerCase().includes(this.search.toLowerCase())
        );
    }
}">
    <!-- Search Input -->
    <input
        type="text"
        x-model="search"
        placeholder="Rechercher..."
        class="w-full px-4 py-2 border border-gray-300 rounded-lg"
    >

    <!-- Results -->
    <div class="mt-4 space-y-2">
        <template x-for="item in filteredItems" :key="item.id">
            <div class="p-4 bg-white border border-gray-200 rounded-lg">
                <h3 class="font-medium" x-text="item.name"></h3>
                <p class="text-sm text-gray-500" x-text="item.category"></p>
            </div>
        </template>

        <div x-show="filteredItems.length === 0" class="text-center text-gray-500 py-8">
            Aucun résultat trouvé
        </div>
    </div>
</div>
```

---

## Intégration avec Jinja2

### ⚠️ Éviter les conflits de syntaxe

**IMPORTANT**: Jinja2 et Alpine.js utilisent tous deux `{{ }}` pour les variables. Pour éviter les conflits:

#### ❌ NE PAS FAIRE
```html
<!-- CONFLIT: Jinja2 va interpréter {{ count }} côté serveur -->
<div x-data="{ count: 0 }">
    <p>{{ count }}</p>  <!-- ❌ ERREUR -->
</div>
```

#### ✅ À FAIRE
```html
<!-- Utiliser x-text pour Alpine.js -->
<div x-data="{ count: 0 }">
    <p x-text="count"></p>  <!-- ✅ CORRECT -->
</div>
```

### Passer des données Jinja2 à Alpine.js

```html
<div x-data="{
    userName: '{{ current_user.username }}',
    userRole: '{{ current_user.role }}',
    items: {{ items | tojson }}
}">
    <p>Bienvenue, <span x-text="userName"></span></p>
    <p>Rôle: <span x-text="userRole"></span></p>

    <template x-for="item in items" :key="item.id">
        <div x-text="item.name"></div>
    </template>
</div>
```

### Utiliser Jinja2 pour les boucles statiques, Alpine.js pour l'interactivité

```html
<!-- Boucle Jinja2 pour générer le HTML initial -->
{% for model in models %}
<div x-data="{ expanded: false }">
    <button @click="expanded = !expanded">
        {{ model.name }}
    </button>
    <div x-show="expanded">
        <p>{{ model.description }}</p>
    </div>
</div>
{% endfor %}
```

---

## Bonnes pratiques

### 1. Utiliser x-text au lieu de {{ }}
```html
<!-- ✅ Bon -->
<p x-text="message"></p>

<!-- ❌ Éviter (conflit avec Jinja2) -->
<p>{{ message }}</p>
```

### 2. Grouper l'état dans x-data
```html
<!-- ✅ Bon -->
<div x-data="{
    isOpen: false,
    count: 0,
    items: []
}">
    <!-- ... -->
</div>
```

### 3. Utiliser @click.prevent pour les formulaires
```html
<form @submit.prevent="handleSubmit">
    <button type="submit">Soumettre</button>
</form>
```

### 4. Ajouter style="display: none;" pour x-show
```html
<!-- Évite le flash de contenu avant l'initialisation d'Alpine -->
<div x-show="open" style="display: none;">
    Contenu
</div>
```

### 5. Utiliser x-cloak pour cacher avant initialisation
```html
<!-- Dans votre CSS -->
<style>
    [x-cloak] { display: none !important; }
</style>

<!-- Dans votre HTML -->
<div x-data="{ loading: true }" x-cloak>
    <div x-show="loading">Chargement...</div>
</div>
```

### 6. Extraire la logique complexe dans des fonctions
```html
<div x-data="{
    items: [],
    async fetchItems() {
        const response = await fetch('/api/items');
        this.items = await response.json();
    },
    init() {
        this.fetchItems();
    }
}">
    <!-- ... -->
</div>
```

---

## Ressources

- [Documentation officielle Alpine.js](https://alpinejs.dev/)
- [TailwindCSS Documentation](https://tailwindcss.com/)
- [Jinja2 Documentation](https://jinja.palletsprojects.com/)
