## 1. Vue d'ensemble du projet

### 1.1. Contexte et Enjeux

Développement d'une API web modulaire et extensible basée sur un **système de décorateurs intelligents** servant de socle technique pour futurs projets d'application. Cette solution vise à réduire drastiquement le time-to-market des nouveaux projets en fournissant une base robuste, sécurisée et scalable avec génération automatique des endpoints CRUD.

**Cas d'usage initiaux identifiés :**

- Bibliothèque partagée collaborative
- Site web d'entreprise avec backend complet

### 1.2. Objectifs Stratégiques

- **Rapidité de développement** : Génération automatique d'API complètes via décorateurs
- **Flexibilité maximale** : Architecture hybride permettant décorateurs (dev) ou config externe (production)
- **Réutilisabilité** : Framework permettant de démarrer rapidement de nouveaux projets
- **Maintenabilité** : Code modulaire, auto-documenté et testé
- **Évolutivité** : Architecture permettant l'ajout facile de nouvelles fonctionnalités
- **Performance** : API optimisée pour la production avec objectif long terme de 1000+ req/s

### 1.3. Philosophie Architecturale : "Convention over Configuration"

Le système repose sur une approche **déclarative par décorateurs** avec surcharge optionnelle :

- **Par défaut** : Les développeurs utilisent des décorateurs Python pour configurer rapidement les modèles
- **Override optionnel** : Configuration externe (YAML/JSON) pour ajustements en production
- **Auto-génération** : Routes, DTOs, documentation et admin UI générés automatiquement
- **Hot reload** : Rechargement à chaud en développement pour itération rapide

### 1.4. Livrables Attendus

- Code source de l'API avec système de décorateurs complet
- Documentation technique complète (architecture, décorateurs, patterns)
- Documentation utilisateur (endpoints, authentification, exemples)
- Suite de tests automatisés avec couverture > 80%
- Configuration Docker et docker-compose
- Templates de projets réutilisables (blog, bibliothèque, site entreprise)
- Guide de déploiement et bonnes pratiques



## 2. Architecture Technique Fondamentale

### 2.1. Stack Technologique

#### 2.1.1. Backend Core

- **Framework** : FastAPI 0.110+ (support natif Pydantic v2)
- **Langage** : Python 3.12+ (performances optimisées, pattern matching)
- **ODM** : Beanie (ODM moderne pour MongoDB, intégration native FastAPI)
- **Base de données** : MongoDB (flexibilité des schémas, scalabilité horizontale)

**Justification du choix Beanie plutôt qu'ODMantic :**

- Décorateurs natifs plus élégants et pythoniques
- Meilleure intégration avec FastAPI (développé par la même équipe)
- Gestion des relations plus intuitive
- Support natif des hooks d'événements (before/after insert, update, delete)
- Communauté active et développement continu
- Performance optimisée pour les opérations asynchrones
- Système d'index déclaratif intégré

#### 2.1.2. Sécurité et Validation

- **JWT** : PyJWT avec RSA256
- **Validation** : Pydantic v2 (validation par défaut, surcharge custom possible)
- **Hachage** : passlib avec bcrypt
- **Rate limiting** : slowapi

#### 2.1.3. Frontend (Templating)

- **Moteur de templates** : Jinja2
- **Framework CSS** : TailwindCSS
- **JavaScript** : Alpine.js (interactivité légère)
- **Librairies complémentaires** : Selon besoins (Chart.js, etc.)

#### 2.1.4. Tests et Qualité

- **Tests** : pytest + httpx + mongomock
- **Couverture** : pytest-cov
- **Linting** : ruff + black
- **Type checking** : mypy

### 2.2. Système Hybride : Décorateurs + Configuration Externe

#### 2.2.1. Principe de Fonctionnement

Le système repose sur un **mécanisme de résolution par priorité** permettant de combiner plusieurs sources de configuration :

**Sources de configuration (par ordre de priorité croissante) :**

1. **Valeurs par défaut du décorateur** : Configuration de base définie dans le code
2. **Configuration externe (YAML/JSON)** : Fichiers de configuration pour surcharge
3. **Variables d'environnement** : Override pour déploiement spécifique
4. **Runtime override** : Modifications dynamiques via admin UI (future évolution)

**Fonctionnement de la résolution :**

Lorsqu'une valeur est demandée (ex: niveau d'authentification pour l'opération "create"), le système :

1. Vérifie si un override runtime existe
2. Vérifie si une variable d'environnement est définie
3. Vérifie si un fichier de config externe existe
4. Utilise la valeur du décorateur par défaut

**Activation/désactivation de la config externe :**

Chaque modèle peut décider individuellement s'il accepte ou non les surcharges externes via le paramètre `enable_external_config` du décorateur. Cela permet :

- De verrouiller certains modèles critiques (ex: User)
- De rendre d'autres modèles configurables en production (ex: Article)

#### 2.2.2. Configuration par Décorateurs (Mode par Défaut)

**Décorateur principal : `@crud_model`**

Ce décorateur s'applique sur une classe de modèle et configure automatiquement :

- **Table name** : Nom de la collection MongoDB
- **Authentification** : Niveau requis pour chaque opération CRUD
- **Permissions** : Champs sensibles avec accès restreint
- **Display** : Configuration d'affichage (tri, pagination)
- **Rate limiting** : Limitation du nombre de requêtes
- **Admin UI** : Activation/désactivation du dashboard admin
- **Searchable** : Activation de la recherche full-text
- **Soft delete** : Suppression logique (is_active)
- **External config** : Autorisation des surcharges externes

**Exemple conceptuel d'utilisation :**

Un développeur décore sa classe Article avec :

- Lecture publique pour tous
- Création réservée aux utilisateurs connectés
- Modification/suppression par le propriétaire uniquement
- Certains champs visibles uniquement par le propriétaire
- Admin UI désactivé par défaut
- Accepte les surcharges de configuration externe

**Décorateurs de champs : Contrôle d'accès granulaire**

Des décorateurs peuvent être appliqués sur les champs individuels pour définir leur niveau de visibilité :

- `@public_field` : Visible par tous
- `@field_permission(AuthLevel.OWNER)` : Visible uniquement par le propriétaire
- `@field_permission(AuthLevel.ADMIN)` : Visible uniquement par les administrateurs
- `@owner_or_admin` : Visible par le propriétaire ou les admins

**Décorateurs de validation : Flexibilité du contrôle**

Le système supporte deux modes de validation :

1. **Validation Pydantic (par défaut)** : Validation automatique via schémas Pydantic v2
2. **Validation custom** : Décorateurs personnalisés pour logiques métier spécifiques

Exemples de décorateurs de validation :

- `@validate_unique("email", "username")` : Vérifie l'unicité en base
- `@validate_with_pydantic(SchemaClass)` : Validation via schéma Pydantic
- `@custom_validator(function)` : Fonction de validation personnalisée

**Décorateurs de permissions personnalisées**

Pour des logiques d'accès complexes, des fonctions de vérification peuvent être enregistrées :

- `@permission_checker("team_member")` : Enregistre une fonction vérifiant l'appartenance à l'équipe
- `@permission_checker("manager_or_owner")` : Vérifie si manager ou propriétaire
- `@permission_checker("department_access")` : Logique départementale

Ces fonctions peuvent ensuite être référencées dans les décorateurs de modèles.

#### 2.2.3. Configuration Externe (Override Optionnel)

**Formats supportés :**

- **YAML** : Format privilégié pour lisibilité humaine
- **JSON** : Format pour intégration programmatique

**Organisation des fichiers de configuration :**

Les configurations externes sont stockées dans un dossier dédié (par défaut `config/models/`) avec plusieurs approches possibles :

1. **Fichier unique global** : `config/models.yaml` contenant tous les modèles
2. **Fichiers par modèle** : `config/models/article.yaml`, `config/models/user.yaml`
3. **Fichiers par environnement** : `config/models.production.yaml`, `config/models.staging.yaml`

**Structure d'une configuration externe :**

Une configuration externe reprend la même structure que les décorateurs mais sous forme de dictionnaire :

```yaml
models:
  Article:
    auth:
      create: "admin"           # Override plus restrictif
      delete: "admin"
    rate_limit:
      create: "5/minute"        # Limitation plus stricte
    admin_ui: true              # Activation en production
    search:
      fields: ["title", "content"]
      weights:
        title: 3
        content: 1
```

**Cas d'usage typiques de la config externe :**

- **Production** : Renforcer la sécurité (auth plus restrictive)
- **Staging** : Activer l'admin UI pour tests
- **Développement multi-environnement** : Adapter comportements selon contexte
- **Configuration client** : Personnaliser sans modifier le code

**Désactivation de la config externe :**

Un modèle peut refuser toute surcharge externe en incluant :

```yaml
models:
  User:
    _external_config_disabled: true
```

Ou directement dans le décorateur avec `enable_external_config=False`.

### 2.3. Système de Génération Automatique

#### 2.3.1. Principe de la Génération

Le système analyse les modèles décorés au démarrage de l'application et génère automatiquement :

1. **DTOs (Data Transfer Objects)** : Schémas Pydantic pour validation
2. **Routes CRUD** : Endpoints REST complets
3. **Documentation OpenAPI** : Swagger UI enrichie
4. **Admin UI** : Dashboard d'administration (si activé)

**Phase de démarrage (startup event) :**

Au lancement de l'application FastAPI :

1. **Scan des modèles** : Parcours de tous les modèles décorés avec `@crud_model`
2. **Résolution des configs** : Merge des décorateurs + configs externes + env vars
3. **Génération des DTOs** : Création automatique des schémas (Create, Update, Response, List)
4. **Génération des routes** : Création des endpoints CRUD pour chaque modèle
5. **Enregistrement des routes** : Injection dans l'application FastAPI
6. **Génération de la doc** : Enrichissement de OpenAPI avec métadonnées

#### 2.3.2. Génération des DTOs (Schémas Pydantic)

Pour chaque modèle, quatre schémas sont générés automatiquement :

1. **CreateSchema** : Validation à la création
    
    - Tous les champs requis selon le modèle
    - Exclusion des champs auto-générés (`internal_id`, `public_id`, timestamps)
    - Exclusion des champs `owner_id` et `created_by` (définis automatiquement)
2. **UpdateSchema** : Validation à la mise à jour
    
    - Tous les champs optionnels (mise à jour partielle)
    - Exclusion des champs non modifiables (timestamps, ownership)
    - Validation des champs modifiés uniquement
3. **ResponseSchema** : Sérialisation pour réponses API
    
    - Inclut `public_id` (jamais `internal_id`)
    - Inclut timestamps (`created_at`, `updated_at`)
    - Filtrage des champs selon permissions (voir détails ci-dessous)
4. **ListResponseSchema** : Réponse paginée
    
    - Liste de `ResponseSchema`
    - Métadonnées : `total`, `page`, `limit`, `pages`
    - Links de pagination (next, previous)

**Adaptation dynamique selon permissions :**

Les schémas de réponse (`ResponseSchema`) sont générés dynamiquement selon le contexte d'accès de l'utilisateur effectuant la requête :

**Exemple avec un modèle Article :**

```
Champs du modèle Article :
- title (public)
- content (public)
- draft (owner_only)
- notes (owner_only)
- featured (admin_only)
- owner_id (owner_only)
```

**Sérialisation pour différents utilisateurs :**

1. **Utilisateur non authentifié** :
    
    - Reçoit : `title`, `content`
    - Exclus : `draft`, `notes`, `featured`, `owner_id`
2. **Utilisateur authentifié (pas propriétaire)** :
    
    - Reçoit : `title`, `content`
    - Exclus : `draft`, `notes`, `featured`, `owner_id`
3. **Propriétaire de l'article** :
    
    - Reçoit : `title`, `content`, `draft`, `notes`, `owner_id`
    - Exclus : `featured` (réservé admin)
4. **Administrateur** :
    
    - Reçoit : TOUS les champs
    - Rien n'est exclu

**Mécanisme de filtrage :**

Le filtrage s'effectue au niveau de la sérialisation Pydantic via :

- Utilisation de `model_dump(exclude={...})` selon le contexte
- Ou génération de schémas dynamiques avec `create_model()` de Pydantic
- Décision prise lors de la requête en fonction du `current_user`

#### 2.3.3. Génération des Routes CRUD

Pour chaque modèle configuré, les endpoints suivants sont générés :

- `GET /api/{model}` : Liste paginée avec filtres
- `POST /api/{model}` : Création d'un enregistrement
- `GET /api/{model}/{public_id}` : Détail d'un enregistrement
- `PUT /api/{model}/{public_id}` : Modification complète
- `PATCH /api/{model}/{public_id}` : Modification partielle
- `DELETE /api/{model}/{public_id}` : Suppression (soft ou hard selon config)

**Configuration granulaire :**

Chaque endpoint peut être :

- **Activé/désactivé** : Génération conditionnelle via config
- **Protégé par authentification** : Selon niveau configuré (public, users, owner, custom)
- **Rate-limité** : Limitation spécifique par endpoint
- **Filtré** : Filtres d'accès automatiques (ex: ownership automatique)

**Injection des dépendances FastAPI :**

Les routes générées intègrent automatiquement les dépendances nécessaires :

- `Depends(get_current_user)` si authentification requise
- `Depends(verify_ownership)` si auth level = "owner"
- `Depends(rate_limiter)` si rate limiting configuré
- `Depends(custom_auth_func)` si auth level = "custom"

#### 2.3.4. Admin UI Conditionnel

**Principe de génération :**

L'admin UI n'est généré que pour les modèles ayant `admin_ui: true` dans leur configuration (décorateur ou config externe).

**Composants générés automatiquement :**

Pour chaque modèle avec admin UI activé :

1. **Vue liste** : Table HTML avec :
    
    - Pagination automatique
    - Tri sur colonnes cliquables
    - Recherche full-text (si `searchable=True`)
    - Actions en masse (export, suppression)
    - Filtres rapides (statut, date, etc.)
2. **Vue création** : Formulaire HTML avec :
    
    - Champs générés automatiquement depuis le modèle
    - Validation côté client (Alpine.js)
    - Validation côté serveur (Pydantic)
    - Upload de fichiers si champs concernés
3. **Vue édition** : Formulaire de modification
    
    - Pré-rempli avec données existantes
    - Modification partielle supportée
    - Historique des modifications (si audit activé)
4. **Vue détail** : Affichage complet
    
    - Tous les champs (selon permissions admin)
    - Relations avec autres modèles
    - Métadonnées (créé par, modifié par, dates)
5. **Actions en masse** :
    
    - Export CSV/JSON/Excel
    - Suppression groupée
    - Modification groupée d'un champ

**Personnalisation via templates :**

L'admin UI utilise des templates Jinja2 personnalisables :

- `admin/base.html` : Template de base avec menu et navbar
- `admin/list.html` : Template de liste générique
- `admin/form.html` : Template de formulaire générique
- Composants Alpine.js pour interactivité
- Styling TailwindCSS responsive
- Injection automatique des métadonnées du modèle

**Contrôle d'accès :**

L'accès à l'admin UI est contrôlé par :

- Rôle minimum requis (par défaut : `admin`)
- Vérification à chaque requête via middleware
- Logs d'audit de toutes les actions administratives
- Protection CSRF sur tous les formulaires

### 2.4. Hot Reload en Développement

#### 2.4.1. Principe du Hot Reload

En mode développement, le système surveille les fichiers sources et recharge automatiquement les configurations modifiées **sans redémarrer le serveur**.

**Fichiers surveillés :**

- Fichiers de modèles (`.py` dans `app/models/`)
- Fichiers de configuration externe (`.yaml`, `.json` dans `config/`)
- Templates (`.html` dans `app/templates/`)
- Fichiers de décorateurs (`.py` dans `app/core/decorators/`)

**Technologie utilisée :**

- **Watchdog** : Bibliothèque Python de surveillance du filesystem
- Détection des événements : modification, création, suppression
- Filtrage par extension et dossier

#### 2.4.2. Processus de Rechargement

Lorsqu'un changement est détecté :

1. **Détection** : Watchdog détecte la modification du fichier
2. **Validation** : Vérification que le fichier modifié est pertinent (pas de `.pyc`, `__pycache__`, etc.)
3. **Debouncing** : Attente de 500ms pour éviter les rechargements multiples
4. **Rechargement des configs** : Re-parse des fichiers de configuration externes
5. **Mise à jour du registre** : Mise à jour du registre des modèles avec nouvelles configs
6. **Régénération sélective** :
    - Si modèle modifié : Régénération des DTOs et routes pour ce modèle uniquement
    - Si config externe modifiée : Régénération des modèles affectés uniquement
    - Si template modifié : Vidage du cache de templates uniquement
7. **Mise à jour des routes** : Remplacement à chaud des routes dans le router FastAPI
8. **Cache clearing** : Vidage des caches (templates, query results si applicable)
9. **Notification** : Log console détaillé du rechargement effectué

**Exemple de log :**

```
🔄 Hot reload triggered: app/models/article.py
📝 Reloading model configuration: Article
🔨 Regenerating DTOs: ArticleCreate, ArticleUpdate, ArticleResponse
🛣️  Regenerating routes: 5 endpoints updated
✅ Hot reload completed in 234ms
```

**Limitations techniques :**

- **Pas de rechargement de code Python** : Seules les configurations sont rechargées, pas la logique métier
- **Pas de rechargement des imports** : Les changements d'imports nécessitent un redémarrage
- **Sessions en cours** : Les sessions utilisateurs actives continuent avec l'ancienne config jusqu'à leur prochaine requête

#### 2.4.3. Sécurité en Production

Le hot reload est strictement désactivé en production :

**Vérification au démarrage :**

```python
if settings.ENVIRONMENT == "production" and settings.ENABLE_HOT_RELOAD:
    raise RuntimeError("Hot reload cannot be enabled in production")
```

**Raisons de la désactivation :**

- **Sécurité** : Évite modifications non contrôlées en production
- **Stabilité** : Garantit la cohérence du service
- **Performance** : Watchdog consomme des ressources inutilement
- **Audit** : Les changements en production doivent passer par CI/CD

**Alternative en production :**

- Déploiement blue-green pour zéro downtime
- Rolling updates Kubernetes
- Feature flags pour activation/désactivation de fonctionnalités

### 2.5. Système de Mixins Réutilisables

#### 2.5.1. Principe des Mixins

Les mixins sont des classes Python fournissant des fonctionnalités réutilisables que les modèles peuvent hériter pour éviter la duplication de code et garantir la cohérence.

**Avantages des mixins :**

- ✅ **DRY (Don't Repeat Yourself)** : Code écrit une seule fois
- ✅ **Cohérence** : Comportement identique dans tous les modèles
- ✅ **Maintenabilité** : Modification centralisée
- ✅ **Composition flexible** : Mixez les mixins selon besoins

**Héritage multiple en Python :**

Les mixins exploitent l'héritage multiple de Python :

```
class Article(BaseFastForgeDocument, TimestampMixin, SearchableMixin):
    # Article hérite de :
    # - BaseFastForgeDocument (classe principale)
    # - TimestampMixin (fonctionnalité timestamps)
    # - SearchableMixin (fonctionnalité recherche)
    pass
```

**Ordre d'héritage (MRO - Method Resolution Order) :**

Python résout les conflits via l'algorithme C3 :

- De gauche à droite
- En profondeur d'abord
- Respecte l'ordre de déclaration

#### 2.5.2. Mixins Standards Fournis

**1. TimestampMixin : Horodatage automatique**

**Champs ajoutés :**

```
created_at: datetime     # Date/heure de création (auto)
updated_at: datetime     # Date/heure de modification (auto)
```

**Fonctionnement :**

- `created_at` défini automatiquement lors de la création (hook `before_event("insert")`)
- `updated_at` mis à jour automatiquement lors de chaque modification (hook `before_event("save")` et `before_event("update")`)
- Gestion automatique sans intervention du développeur

**Cas d'usage :**

- Traçabilité des enregistrements
- Tri chronologique
- Affichage "il y a X heures"
- Audit des modifications



**2. OwnershipMixin : Système de propriété**

**Champs ajoutés :**

```
owner_id: PydanticObjectId      # Propriétaire actuel
created_by: PydanticObjectId    # Créateur initial
```

**Fonctionnement :**

- `created_by` défini automatiquement lors de la création (hook avec `current_user`)
- `owner_id` initialisé à `created_by` par défaut
- `owner_id` peut être transféré si `allow_ownership_transfer=True` dans config

**Méthodes fournies :**

```
is_owner(user) -> bool          # Vérifie si user est propriétaire
can_transfer(user) -> bool      # Vérifie si user peut transférer
transfer_to(new_owner) -> None  # Transfère la propriété
```

**Cas d'usage :**

- Documents personnels
- Articles de blog (auteur)
- Fichiers uploadés
- Contrôle d'accès basé sur propriété



**3. SoftDeleteMixin : Suppression logique**

**Champs ajoutés :**

```
is_active: bool = True              # True = actif, False = supprimé
deleted_at: Optional[datetime]      # Date de suppression
deleted_by: Optional[PydanticObjectId]  # Qui a supprimé
```

**Fonctionnement :**

- Les enregistrements "supprimés" restent en base
- `is_active=False` les marque comme supprimés
- Filtrage automatique dans les requêtes (query modifier)
- Récupération possible via méthode `restore()`

**Méthodes fournies :**

```
soft_delete(user) -> None       # Marque comme supprimé
restore() -> None               # Restaure l'enregistrement
is_deleted() -> bool            # Vérifie si supprimé
permanently_delete() -> None    # Suppression définitive
```

**Query modifier automatique :**

```
# Par défaut, les requêtes filtrent is_active=True
Article.find()  # Retourne uniquement les actifs

# Pour inclure les supprimés :
Article.find(fetch_links=True, ignore_cache=True)  # Avec option spéciale
```

**Cas d'usage :**

- Récupération possible d'erreurs
- Archivage sans perte de données
- Conformité légale (conservation des données)
- Audit trail complet



**4. SearchableMixin : Recherche full-text**

**Méthodes ajoutées :**

```
@classmethod
def search_fields() -> List[str]
    # Retourne les champs recherchables
    # À override dans chaque modèle

@classmethod  
async def search(query: str, limit: int = 20) -> List[Self]
    # Effectue une recherche full-text
```

**Configuration :**

```
# Dans le modèle
class Article(BaseFastForgeDocument, SearchableMixin):
    @classmethod
    def search_fields(cls):
        return ["title", "content", "tags"]
    
    @classmethod
    def search_weights(cls):
        return {"title": 3, "content": 1, "tags": 2}
```

**Fonctionnement :**

- Utilise les index full-text MongoDB
- Support de la pondération des champs
- Recherche multi-langue (stemming, stop words)
- Score de pertinence automatique

**Cas d'usage :**

- Moteur de recherche interne
- Autocomplete
- Recherche de contenus



**5. AuditMixin : Traçabilité complète**

**Champs ajoutés :**

```
audit_trail: List[AuditEntry]   # Historique complet
version: int                    # Numéro de version
```

**Structure AuditEntry :**

```
timestamp: datetime         # Quand
user_id: ObjectId          # Qui
action: str                # Quoi (create, update, delete)
changes: Dict              # Détails des modifications
ip_address: str            # D'où
user_agent: str            # Avec quoi (navigateur)
```

**Fonctionnement :**

- Enregistrement automatique de chaque modification (hook `after_event`)
- Comparaison avant/après pour détecter changements
- Stockage des métadonnées de contexte (IP, user-agent)

**Méthodes fournies :**

```
get_history() -> List[AuditEntry]       # Historique complet
get_version(version: int) -> Self       # Récupère une version
rollback(version: int) -> None          # Retour arrière
```

**Cas d'usage :**

- Conformité RGPD (traçabilité)
- Debugging (qui a modifié quoi ?)
- Récupération de versions antérieures
- Analyse de l'activité



**6. GeolocationMixin : Géolocalisation**

**Champs ajoutés :**

```
location: Dict = {
    "type": "Point",
    "coordinates": [longitude, latitude]
}
address: Optional[str]
country: Optional[str]
city: Optional[str]
```

**Méthodes fournies :**

```
@classmethod
async def find_nearby(lat, lng, radius_km) -> List[Self]
    # Trouve les enregistrements à proximité

distance_to(lat, lng) -> float
    # Calcule la distance en km
```

**Cas d'usage :**

- Applications mobiles avec localisation
- Recherche par proximité (restaurants, magasins)
- Analytique géographique



**7. MultiLanguageMixin : Multi-langue**

**Champs ajoutés :**

```
translations: Dict[str, Dict[str, Any]] = {
    "en": {"title": "...", "content": "..."},
    "fr": {"title": "...", "content": "..."}
}
default_language: str = "en"
```

**Méthodes fournies :**

```
get_translation(lang: str) -> Dict
    # Récupère la traduction dans une langue

set_translation(lang: str, data: Dict) -> None
    # Définit une traduction
```

**Cas d'usage :**

- Sites multilingues
- CMS internationaux
- Applications globales



**8. VersioningMixin : Versioning de documents**

**Champs ajoutés :**

```
version_number: int = 1
is_latest: bool = True
previous_version_id: Optional[ObjectId]
```

**Méthodes fournies :**

```
create_new_version() -> Self
    # Crée une nouvelle version

get_all_versions() -> List[Self]
    # Récupère toutes les versions

get_latest_version() -> Self
    # Récupère la dernière version
```

**Cas d'usage :**

- Gestion de versions de documents
- Workflows d'approbation
- Historique détaillé

#### 2.5.3. Création de Mixins Personnalisés

**Template de création d'un mixin :**

```python
# Convention de nommage : SuffixeMixin
class CustomMixin:
    """Description du mixin"""
    
    # 1. Définir les champs additionnels
    custom_field: str = Field(default="...")
    
    # 2. Définir les méthodes utilitaires
    def custom_method(self):
        # Logique métier
        pass
    
    # 3. Définir les hooks si nécessaire
    @before_event(Insert)
    async def before_insert(self):
        # Logique avant insertion
        pass
```

**Exemples de mixins métier personnalisés :**

- **ApprovalWorkflowMixin** : Workflow d'approbation (draft, pending, approved)
- **TaggableMixin** : Système de tags
- **CommentableMixin** : Système de commentaires
- **RatableMixin** : Système de notation (ratings)
- **FavoritableMixin** : Système de favoris
- **ShareableMixin** : Partage avec permissions

#### 2.5.4. Composition de Mixins

**Recommandations de composition :**

```python
# ✅ BONNE pratique : Ordre logique
class Article(
    BaseFastForgeDocument,  # Base (toujours en premier)
    TimestampMixin,         # Horodatage
    OwnershipMixin,         # Propriété
    SoftDeleteMixin,        # Suppression logique
    SearchableMixin,        # Recherche
    AuditMixin             # Audit (en dernier car utilise hooks)
):
    # Champs spécifiques à Article
    title: str
    content: str
```

**Ordre recommandé :**

1. **BaseFastForgeDocument** (toujours en premier)
2. **Mixins de données** (Timestamp, Ownership, etc.)
3. **Mixins comportementaux** (Searchable, Geolocatable, etc.)
4. **Mixins d'audit** (AuditMixin en dernier car enregistre tout)

**Conflits de noms :**

Si deux mixins définissent le même champ ou méthode :

- Le premier dans l'ordre d'héritage prévaut (MRO)
- Préférer renommer ou créer un mixin dédié
- Documenter explicitement les choix

### 2.6. BaseFastForgeDocument : Le Modèle de Base Universel

#### 2.6.1. Vue d'Ensemble et Philosophie

**`BaseFastForgeDocument`** est la **pierre angulaire** de toute l'architecture des modèles. C'est la classe de base dont héritent tous les modèles métier de l'application.

**Nom justifié :**

- **Base** : Classe de base pour tous les modèles
- **kifekwa** : Nom du framework (forge = fabrique/fonderie, évoquant la génération automatique)
- **Document** : Hérite de `Document` de Beanie (représente un document MongoDB)

**Responsabilités :**

1. **Gestion des identifiants** : IDs interne (MongoDB) et public (UUID)
2. **Horodatage automatique** : Création et modification
3. **Système d'ownership** : Propriétaire et créateur
4. **Soft delete** : Suppression logique
5. **Hooks d'événements** : Automatisation des comportements
6. **Intégration décorateurs** : Support du système de configuration

**Position dans la hiérarchie :**

```
Document (Beanie)
    └── BaseFastForgeDocument
            ├── User
            ├── Article
            ├── Book
            ├── Project
            └── ... (tous les modèles métier)
```

#### 2.6.2. Structure Détaillée du Modèle de Base

**Champs standards :**

```python
class BaseFastForgeDocument(Document):
    """
    Modèle de base pour tous les documents MongoDB.
    Fournit les fonctionnalités communes : IDs, timestamps, ownership, soft delete.
    """
    
    # === IDENTIFIANTS ===
    # internal_id : ObjectId MongoDB (géré automatiquement par Beanie via .id)
    # Accessible via self.id, JAMAIS exposé en API
    
    public_id: UUID = Field(
        default_factory=uuid4,
        description="Identifiant public exposé en API",
        unique=True
    )
    # UUID v4 généré automatiquement
    # C'est celui-ci qui est utilisé dans les URLs : /api/articles/{public_id}
    
    # === HORODATAGE ===
    created_at: datetime = Field(
        default_factory=datetime.utcnow,
        description="Date et heure de création"
    )
    
    updated_at: datetime = Field(
        default_factory=datetime.utcnow,
        description="Date et heure de dernière modification"
    )
    
    # === OWNERSHIP (Propriété) ===
    created_by: PydanticObjectId = Field(
        description="ID de l'utilisateur créateur"
    )
    # Défini automatiquement lors de la création via hook
    
    owner_id: PydanticObjectId = Field(
        description="ID du propriétaire actuel de l'enregistrement"
    )
    # Initialisé à created_by, peut être transféré selon config
    
    # === SOFT DELETE ===
    is_active: bool = Field(
        default=True,
        description="Indicateur de suppression logique (True=actif, False=supprimé)"
    )
    # Utilisé pour le soft delete : les enregistrements "supprimés" ont is_active=False
```

**Type des IDs :**

- **`internal_id` (via `.id`)** : Type `ObjectId` de MongoDB
    
    - Généré automatiquement par MongoDB
    - 12 bytes (24 caractères hex)
    - Exemple : `507f1f77bcf86cd799439011`
    - Utilisé pour relations internes et requêtes MongoDB
- **`public_id`** : Type `UUID` (version 4)
    
    - Généré automatiquement par Python (`uuid.uuid4()`)
    - 128 bits (36 caractères avec tirets)
    - Exemple : `550e8400-e29b-41d4-a716-446655440000`
    - Exposé dans l'API et les URLs

**Pourquoi deux IDs ?**

1. **Sécurité** : L'ObjectId MongoDB est prédictible (contient timestamp), UUID est aléatoire
2. **Énumération** : Impossible de deviner les UUIDs suivants (vs ObjectIds séquentiels)
3. **Exposition** : UUID plus propre dans URLs que ObjectId
4. **Compatibilité** : UUID standard universel, ObjectId spécifique MongoDB

#### 2.6.3. Hooks d'Événements et Héritage

**Les hooks Beanie sont HÉRÉDITAIRES !**

C'est un point crucial : tous les hooks définis dans `BaseFastForgeDocument` sont **automatiquement hérités** par tous les modèles enfants (Article, User, etc.).

**Principe de l'héritage des hooks :**

Lorsque vous définissez un hook dans `BaseFastForgeDocument` :

```python
class BaseFastForgeDocument(Document):
    @before_event(Insert)
    async def before_insert(self):
        # Ce code s'exécute AVANT chaque insertion
        # de TOUS les modèles héritant de BaseFastForgeDocument
        self.created_at = datetime.utcnow()
```

Et qu'un modèle hérite :

```python
class Article(BaseFastForgeDocument):
    title: str
    content: str
```

Alors **automatiquement** :

```python
article = Article(title="Test", content="...")
await article.insert()

# ✨ Le hook before_insert de BaseFastForgeDocument s'exécute automatiquement
# created_at est défini sans que le développeur n'ait à y penser
```

**C'est le comportement standard de l'héritage Python !**

#### 2.6.4. Hooks Automatiques Implémentés

**1. Hook `before_event(Insert)` : Avant chaque insertion**

**Déclenchement :** Avant l'insertion d'un nouveau document dans MongoDB

**Actions automatiques :**

```python
@before_event(Insert)
async def generate_on_insert(self):
    # 1. Génération du public_id (si pas déjà défini)
    if not self.public_id:
        self.public_id = uuid4()
    
    # 2. Horodatage de création
    self.created_at = datetime.utcnow()
    self.updated_at = datetime.utcnow()
    
    # 3. Attribution de l'ownership (si contexte utilisateur disponible)
    current_user = get_current_user_from_context()  # Via context variable
    if current_user and not self.created_by:
        self.created_by = current_user.id
        self.owner_id = current_user.id  # Owner = créateur par défaut
```

**Résultat :** Tous ces champs sont définis automatiquement sans intervention du développeur.



**2. Hook `before_event(Replace, Save, Update)` : Avant chaque modification**

**Déclenchement :** Avant toute modification d'un document existant

**Actions automatiques :**

```python
@before_event(Replace, Save, Update)
async def update_timestamp(self):
    # Mise à jour automatique du timestamp
    self.updated_at = datetime.utcnow()
```

**Exemple concret :**

```python
# Récupération d'un article
article = await Article.find_one(Article.public_id == some_uuid)

# Modification
article.title = "Nouveau titre"

# Sauvegarde
await article.save()

# ✨ updated_at est automatiquement mis à jour par le hook
# Le développeur n'a rien à faire !
```

**C'est l'héritage qui rend cela magique :**

- Le hook est défini dans `BaseFastForgeDocument`
- `Article` hérite de `BaseFastForgeDocument`
- Donc le hook s'applique automatiquement à `Article`



**3. Hook `before_event(Delete)` : Avant suppression (soft delete)**

**Déclenchement :** Avant la suppression d'un document

**Actions automatiques (si soft delete activé) :**

```python
@before_event(Delete)
async def soft_delete_check(self):
    # Vérifier si soft delete est activé pour ce modèle
    config = self.get_config()  # Via système de décorateurs
    
    if config.get("soft_delete", True):
        # Au lieu de supprimer, on marque comme inactif
        self.is_active = False
        self.deleted_at = datetime.utcnow()
        
        # Annuler la suppression et faire une mise à jour à la place
        await self.save()
        raise PreventDelete()  # Exception spéciale pour annuler delete
```

**Résultat :** La suppression devient logique par défaut, récupération possible.



**4. Hook `after_event(Insert, Update)` : Après modification (optionnel)**

**Déclenchement :** Après insertion ou modification réussie

**Actions possibles :**

```python
@after_event(Insert, Update)
async def post_modification_actions(self):
    # Actions post-modification :
    # - Invalidation de cache
    # - Notification (webhooks, emails)
    # - Indexation pour recherche
    # - Audit logging
    pass
```

#### 2.6.5. Méthodes Utilitaires Fournies

**1. Récupération par public_id**

```python
@classmethod
async def find_by_public_id(cls, public_id: UUID) -> Optional[Self]:
    """Trouve un document par son public_id"""
    return await cls.find_one(cls.public_id == public_id)
```

**Usage :**

```python
article = await Article.find_by_public_id(uuid.UUID("..."))
```



**2. Vérification d'ownership**

```python
def is_owned_by(self, user_id: ObjectId) -> bool:
    """Vérifie si l'utilisateur est propriétaire"""
    return self.owner_id == user_id

def is_created_by(self, user_id: ObjectId) -> bool:
    """Vérifie si l'utilisateur est le créateur"""
    return self.created_by == user_id
```

**Usage :**

```python
if article.is_owned_by(current_user.id):
    # L'utilisateur peut modifier
    pass
```



**3. Soft delete et restauration**

```python
async def soft_delete(self) -> None:
    """Supprime logiquement le document"""
    self.is_active = False
    self.deleted_at = datetime.utcnow()
    await self.save()

async def restore(self) -> None:
    """Restaure un document supprimé logiquement"""
    self.is_active = True
    self.deleted_at = None
    await self.save()

def is_deleted(self) -> bool:
    """Vérifie si le document est supprimé logiquement"""
    return not self.is_active
```

**Usage :**

```python
await article.soft_delete()  # Suppression logique
await article.restore()       # Restauration
```



**4. Conversion pour API**

```python
def to_public_dict(self, user: Optional[User] = None) -> Dict[str, Any]:
    """
    Convertit le document en dictionnaire pour API.
    Filtre les champs selon les permissions de l'utilisateur.
    """
    # Utilise public_id, pas internal_id
    # Exclut les champs sensibles selon permissions
    pass
```

#### 2.6.6. Configuration Beanie (Settings)

**Classe Settings imbriquée :**

```python
class BaseFastForgeDocument(Document):
    # ... champs ...
    
    class Settings:
        """Configuration Beanie pour la classe de base"""
        
        # Pas de collection MongoDB pour cette classe
        # (elle n'est jamais instanciée directement)
        use_state_management = True
        
        # Validation Pydantic stricte
        validate_on_save = True
        
        # Options d'index (définis dans les sous-classes)
        indexes = [
            IndexModel([("public_id", 1)], unique=True),
            IndexModel([("owner_id", 1)]),
            IndexModel([("created_at", -1)]),
            IndexModel([("is_active", 1)]),
        ]
```

**Note :** Les index définis dans `BaseFastForgeDocument` sont hérités par toutes les sous-classes mais peuvent être étendus.

#### 2.6.7. Intégration avec le Système de Décorateurs

**Méthode d'accès à la configuration :**

```python
@classmethod
def get_config(cls, key: Optional[str] = None) -> Any:
    """
    Récupère la configuration du modèle.
    Implémenté par le décorateur @crud_model.
    """
    # Implémentation fournie par le décorateur
    pass
```

**Usage dans les hooks :**

```python
@before_event(Delete)
async def check_soft_delete(self):
    config = self.get_config()
    if config.get("soft_delete", True):
        # Logique soft delete
        pass
```

#### 2.6.8. Exemple Complet d'Utilisation

**Définition d'un modèle Article :**

```python
@crud_model(
    auth={
        "get_all": AuthLevel.PUBLIC,
        "create": AuthLevel.USERS,
        "update": AuthLevel.OWNER,
        "delete": AuthLevel.OWNER
    },
    admin_ui=True
)
class Article(BaseFastForgeDocument):
    """
    Modèle Article héritant de BaseFastForgeDocument.
    Bénéficie automatiquement de :
    - Gestion des IDs (internal_id, public_id)
    - Timestamps (created_at, updated_at)
    - Ownership (owner_id, created_by)
    - Soft delete (is_active)
    - Tous les hooks automatiques
    """
    
    title: str = Field(max_length=200)
    slug: str = Field(unique=True)
    content: str
    is_published: bool = Field(default=False)
    
    class Settings:
        name = "articles"  # Nom de la collection MongoDB
        
        # Index additionnels (en plus de ceux hérités)
        indexes = [
            IndexModel([("slug", 1)], unique=True),
            IndexModel([("is_published", 1), ("created_at", -1)]),
        ]
```

**Utilisation dans l'API :**

```python
# 1. CRÉATION
article = Article(
    title="Mon Article",
    slug="mon-article",
    content="Contenu..."
)

await article.insert()

# ✨ Automatiquement défini par les hooks :
# - article.public_id = UUID généré
# - article.created_at = datetime.utcnow()
# - article.updated_at = datetime.utcnow()
# - article.created_by = current_user.id
# - article.owner_id = current_user.id
# - article.is_active = True

# 2. MODIFICATION
article.title = "Nouveau titre"
await article.save()

# ✨ Automatiquement mis à jour :
# - article.updated_at = datetime.utcnow()

# 3. RÉCUPÉRATION PAR PUBLIC_ID
article = await Article.find_by_public_id(some_uuid)

# 4. VÉRIFICATION D'OWNERSHIP
if article.is_owned_by(current_user.id):
    # Modification autorisée
    pass

# 5. SOFT DELETE
await article.soft_delete()
# ✨ is_active = False, deleted_at défini

# 6. RESTAURATION
await article.restore()
# ✨ is_active = True, deleted_at = None
```

**Ce que le développeur N'A PAS à faire :**

- ❌ Générer manuellement les UUIDs
- ❌ Définir les timestamps
- ❌ Gérer l'ownership
- ❌ Implémenter le soft delete
- ❌ Écrire les hooks

**Tout est automatique grâce à l'héritage de `BaseFastForgeDocument` !**

#### 2.6.9. Relation avec les Autres Composants

**Interaction avec le système de décorateurs :**

```
@crud_model décorateur
    ↓
Enregistre la config dans ModelRegistry
    ↓
BaseFastForgeDocument.get_config() lit cette config
    ↓
Hooks utilisent la config pour comportements conditionnels
```

**Interaction avec la génération de DTOs :**

```
DTOGenerator analyse BaseFastForgeDocument
    ↓
Détecte les champs standards (public_id, timestamps, etc.)
    ↓
Exclut automatiquement internal_id des schémas publics
    ↓
Génère CreateSchema sans timestamps (auto)
    ↓
Génère ResponseSchema avec public_id (pas internal_id)
```

**Interaction avec le système de permissions :**

```
BaseFastForgeDocument.owner_id
    ↓
Utilisé par verify_ownership() dependency
    ↓
Vérifié automatiquement pour auth_level="owner"
    ↓
Erreur 403 si current_user.id ≠ owner_id
```

### 2.7. Hooks d'Événements Beanie : Automatisation et Héritage

#### 2.7.1. Qu'est-ce qu'un Hook d'Événement ?

Un **hook** (crochet en français) est une fonction qui s'exécute automatiquement **avant ou après** certains événements sur vos documents MongoDB. C'est un mécanisme d'interception qui permet d'exécuter du code personnalisé à des moments précis du cycle de vie d'un document.

**Analogie :** Imaginez une alarme qui se déclenche automatiquement quand vous ouvrez une porte. Le hook, c'est pareil : une action automatique déclenchée par un événement.

**Dans Beanie :**

- Les hooks sont des méthodes décorées avec `@before_event` ou `@after_event`
- Ils interceptent les opérations CRUD (Create, Read, Update, Delete)
- Ils s'exécutent de manière asynchrone (async/await)

#### 2.7.2. Types de Hooks et Événements

**Événements disponibles dans Beanie :**

|Événement|Classe Beanie|Description|Quand ?|
|||||
|**Insert**|`Insert`|Insertion nouveau document|`await document.insert()`|
|**Replace**|`Replace`|Remplacement complet|`await document.replace()`|
|**Save**|`Save`|Sauvegarde (insert OU update)|`await document.save()`|
|**Update**|`Update`|Mise à jour partielle|`await document.update(...)`|
|**Delete**|`Delete`|Suppression|`await document.delete()`|
|**ValidateOnSave**|`ValidateOnSave`|Validation avant sauvegarde|Avant insert/save|

**Types de hooks :**

1. **`@before_event`** : S'exécute **AVANT** l'opération
    
    - Permet de modifier le document avant sauvegarde
    - Peut annuler l'opération (en levant une exception)
    - Idéal pour : génération d'IDs, timestamps, validation, transformations
2. **`@after_event`** : S'exécute **APRÈS** l'opération
    
    - Le document est déjà sauvegardé en base
    - Idéal pour : notifications, cache, indexation, webhooks

#### 2.7.3. Héritage des Hooks : Le Mécanisme Clé

**🎯 Point Crucial : Les hooks sont HÉRÉDITAIRES !**

C'est la fonctionnalité la plus importante du système. Lorsque vous définissez un hook dans une classe parent, **tous les modèles enfants héritent automatiquement de ce hook**.

**Fonctionnement de l'héritage :**

```
BaseFastForgeDocument définit :
    @before_event(Insert)
    async def update_timestamp(self):
        self.created_at = datetime.utcnow()

Article hérite de BaseFastForgeDocument
    ↓
Le hook est AUTOMATIQUEMENT actif pour Article
    ↓
Lors de article.insert(), le hook s'exécute
    ↓
created_at est défini automatiquement
```

**C'est le comportement standard de l'héritage Python :**

- Les méthodes des classes parentes sont héritées par les classes enfants
- Les décorateurs (@before_event) sont préservés lors de l'héritage
- Beanie respecte la Method Resolution Order (MRO) de Python

**Exemple concret :**

```python
# Dans BaseFastForgeDocument
class BaseFastForgeDocument(Document):
    updated_at: datetime
    
    @before_event(Save, Update)
    async def update_timestamp_on_save(self):
        """Ce hook sera hérité par TOUS les modèles"""
        self.updated_at = datetime.utcnow()

# Dans votre modèle Article
class Article(BaseFastForgeDocument):
    title: str
    content: str
    # Aucun hook défini ici !

# Utilisation
article = await Article.find_one(...)
article.title = "Nouveau titre"
await article.save()

# ✨ Le hook de BaseFastForgeDocument s'exécute automatiquement
# article.updated_at est mis à jour SANS que vous n'ayez rien fait !
```

**Pourquoi c'est magique ?**

1. **Code écrit une seule fois** : Le hook est dans `BaseFastForgeDocument`
2. **Fonctionne partout** : Tous les modèles (Article, User, Book, etc.) en bénéficient
3. **Maintenance centralisée** : Modifier le hook une fois = effet sur tous les modèles
4. **Zéro duplication** : Pas besoin de répéter le code dans chaque modèle

#### 2.7.4. Hooks Implémentés dans BaseFastForgeDocument

**1. Génération Automatique à l'Insertion**

**Hook :** `before_event(Insert)`

**Déclenché lors de :** `await document.insert()` ou première sauvegarde

**Actions automatiques :**

```python
@before_event(Insert)
async def generate_on_insert(self):
    """
    Exécuté automatiquement AVANT l'insertion en base.
    Génère les champs requis automatiquement.
    """
    
    # 1. Génération du public_id si pas déjà défini
    if not self.public_id:
        self.public_id = uuid4()
        # UUID v4 : 128 bits aléatoires
        # Exemple : 550e8400-e29b-41d4-a716-446655440000
    
    # 2. Horodatage de création
    now = datetime.utcnow()
    if not self.created_at:
        self.created_at = now
    self.updated_at = now
    
    # 3. Attribution de l'ownership (si contexte utilisateur disponible)
    current_user = get_current_user_from_context()
    if current_user:
        if not self.created_by:
            self.created_by = current_user.id
        if not self.owner_id:
            self.owner_id = current_user.id  # Propriétaire = créateur par défaut
```

**Exemple de fonctionnement :**

```python
# Création d'un article
article = Article(
    title="Mon premier article",
    content="Contenu de l'article"
)
# À ce stade : aucun public_id, pas de timestamps, pas d'owner

await article.insert()
# ✨ Le hook before_event(Insert) s'exécute AVANT l'insertion

# Résultat APRÈS insertion :
print(article.public_id)      # UUID généré : 550e8400-...
print(article.created_at)     # 2024-01-15 10:30:00
print(article.updated_at)     # 2024-01-15 10:30:00
print(article.created_by)     # ObjectId du user actuel
print(article.owner_id)       # ObjectId du user actuel
```

**Bénéfices :**

- ✅ Développeur n'a pas à penser à générer l'UUID
- ✅ Timestamps automatiques et cohérents
- ✅ Ownership défini automatiquement si utilisateur connecté
- ✅ Impossible d'oublier ces champs



**2. Mise à Jour Automatique du Timestamp**

**Hook :** `before_event(Replace, Save, Update)`

**Déclenché lors de :**

- `await document.save()` (sur document existant)
- `await document.replace()`
- `await document.update(...)`

**Action automatique :**

```python
@before_event(Replace, Save, Update)
async def update_timestamp_on_modification(self):
    """
    Exécuté automatiquement AVANT chaque modification.
    Met à jour le timestamp updated_at.
    """
    self.updated_at = datetime.utcnow()
```

**Exemple de fonctionnement :**

```python
# Récupération d'un article existant
article = await Article.find_by_public_id(some_uuid)
print(article.updated_at)  # 2024-01-15 10:30:00

# Modification du titre
article.title = "Titre modifié"

# Sauvegarde
await article.save()
# ✨ Le hook before_event(Save) s'exécute AVANT la sauvegarde

# Résultat :
print(article.updated_at)  # 2024-01-15 14:25:10 (mis à jour automatiquement !)
```

**Cas d'usage multiples :**

```python
# 1. Sauvegarde complète
await article.save()
# → updated_at mis à jour

# 2. Mise à jour partielle
await Article.find_one(Article.id == some_id).update(
    Set({Article.title: "Nouveau titre"})
)
# → updated_at mis à jour

# 3. Remplacement complet
new_article = Article(...)
await article.replace_with(new_article)
# → updated_at mis à jour
```

**Pourquoi c'est important ?**

- Traçabilité : On sait toujours quand un document a été modifié pour la dernière fois
- Audit : Permet de détecter les modifications récentes
- Cache : Permet d'invalider le cache basé sur updated_at
- UI : Affichage "modifié il y a X minutes"



**3. Soft Delete Automatique**

**Hook :** `before_event(Delete)`

**Déclenché lors de :** `await document.delete()`

**Action automatique :**

```python
@before_event(Delete)
async def handle_soft_delete(self):
    """
    Exécuté automatiquement AVANT la suppression.
    Si soft delete activé, transforme la suppression en désactivation.
    """
    
    # Récupérer la config du modèle (via décorateur)
    config = self.get_config()
    soft_delete_enabled = config.get("soft_delete", True)
    
    if soft_delete_enabled:
        # Au lieu de supprimer, on désactive
        self.is_active = False
        self.deleted_at = datetime.utcnow()
        
        # Obtenir l'utilisateur actuel si disponible
        current_user = get_current_user_from_context()
        if current_user:
            self.deleted_by = current_user.id
        
        # Sauvegarder les modifications
        await self.save()
        
        # ANNULER la suppression réelle
        raise PreventDelete()
        # Cette exception spéciale annule la suppression MongoDB
```

**Exemple de fonctionnement :**

```python
# Récupération d'un article
article = await Article.find_by_public_id(some_uuid)
print(article.is_active)  # True

# Tentative de suppression
await article.delete()
# ✨ Le hook before_event(Delete) intercepte

# Résultat : Document PAS supprimé de MongoDB
article_check = await Article.find_by_public_id(some_uuid)
print(article_check.is_active)    # False (désactivé)
print(article_check.deleted_at)   # 2024-01-15 14:30:00
print(article_check.deleted_by)   # ObjectId du user actuel

# Le document existe toujours en base, juste marqué comme inactif !
```

**Avantages du soft delete :**

- ✅ Récupération possible d'erreurs (via `restore()`)
- ✅ Conformité légale (conservation des données)
- ✅ Audit trail complet
- ✅ Relations préservées (pas de clés étrangères cassées)



**4. Contexte Utilisateur pour Ownership**

**Problème :** Comment les hooks connaissent-ils l'utilisateur actuel ?

**Solution :** Context variables de Python (asyncio)

```python
from contextvars import ContextVar

# Variable de contexte globale
current_user_context: ContextVar[Optional[User]] = ContextVar(
    "current_user",
    default=None
)

def set_current_user(user: User):
    """Définit l'utilisateur actuel dans le contexte"""
    current_user_context.set(user)

def get_current_user_from_context() -> Optional[User]:
    """Récupère l'utilisateur actuel depuis le contexte"""
    return current_user_context.get()
```

**Usage dans les hooks :**

```python
@before_event(Insert)
async def set_creator(self):
    current_user = get_current_user_from_context()
    if current_user and not self.created_by:
        self.created_by = current_user.id
```

**Intégration avec FastAPI :**

```python
# Middleware FastAPI
@app.middleware("http")
async def set_user_context(request: Request, call_next):
    user = await get_current_user(request)  # Depuis JWT
    if user:
        set_current_user(user)
    
    response = await call_next(request)
    return response
```

**Flux complet :**

```
1. Requête API avec JWT
    ↓
2. Middleware extrait user du JWT
    ↓
3. Middleware appelle set_current_user(user)
    ↓
4. User stocké dans context variable
    ↓
5. Route API crée un document et appelle insert()
    ↓
6. Hook before_event(Insert) s'exécute
    ↓
7. Hook appelle get_current_user_from_context()
    ↓
8. Hook récupère le user et définit created_by / owner_id
```

#### 2.7.5. Héritage Multi-Niveaux

Les hooks supportent l'héritage à plusieurs niveaux :

```python
Document (Beanie)
    └── BaseFastForgeDocument
            @before_event(Insert) → Hook 1
            └── TimestampMixin
                    @before_event(Save) → Hook 2
                    └── Article
                            @before_event(Insert) → Hook 3
```

**Ordre d'exécution :**

Lors de `article.insert()`, les hooks s'exécutent dans l'ordre du MRO (Method Resolution Order) :

1. Hook 3 de `Article` (si défini)
2. Hook 2 de `TimestampMixin` (si applicable à Insert)
3. Hook 1 de `BaseFastForgeDocument`

**Tous les hooks compatibles s'exécutent en cascade !**

#### 2.7.6. Override et Extension de Hooks

**Surcharge d'un hook (override) :**

```python
class Article(BaseFastForgeDocument):
    @before_event(Insert)
    async def custom_insert_logic(self):
        """Override le hook parent"""
        # Appel explicite du parent si nécessaire
        await super().generate_on_insert()
        
        # Logique additionnelle
        self.slug = slugify(self.title)
```

**Extension d'un hook (ajout) :**

```python
class Article(BaseFastForgeDocument):
    @before_event(Save)
    async def additional_save_logic(self):
        """Hook additionnel qui s'ajoute aux hooks parents"""
        # Logique spécifique aux articles
        if self.is_published and not self.published_at:
            self.published_at = datetime.utcnow()
```

**Les deux hooks s'exécutent :**

1. Hook de `BaseFastForgeDocument` (mise à jour `updated_at`)
2. Hook de `Article` (définition `published_at`)

#### 2.7.7. Debugging des Hooks

**Logging des hooks :**

```python
import logging
logger = logging.getLogger(__name__)

@before_event(Insert)
async def logged_insert_hook(self):
    logger.debug(f"Before insert: {self.__class__.__name__}")
    # ... logique du hook ...
    logger.debug(f"After insert logic: {self.__class__.__name__}")
```

**Désactivation temporaire d'un hook (tests) :**

```python
# Dans les tests
with patch.object(BaseFastForgeDocument, 'generate_on_insert'):
    article = Article(...)
    await article.insert()
    # Hook désactivé pour ce test
```

#### 2.7.8. Résumé : Hooks et Héritage

**Ce qu'il faut retenir :**

1. ✅ **Les hooks sont héréditaires** : Un hook dans la classe parent s'applique à tous les enfants
2. ✅ **Automatisation totale** : Les timestamps, ownership, soft delete sont gérés automatiquement
3. ✅ **Zéro code en double** : Logique centralisée dans `BaseFastForgeDocument`
4. ✅ **Extension possible** : Les modèles enfants peuvent ajouter leurs propres hooks
5. ✅ **Surcharge possible** : Les modèles enfants peuvent override les hooks parents
6. ✅ **Ordre d'exécution prévisible** : Suit le MRO de Python

**Exemple récapitulatif complet :**

```python
# DÉFINITION (une seule fois dans BaseFastForgeDocument)
class BaseFastForgeDocument(Document):
    updated_at: datetime
    
    @before_event(Save, Update)
    async def update_timestamp(self):
        self.updated_at = datetime.utcnow()

# UTILISATION (dans tous les modèles)
class Article(BaseFastForgeDocument):
    title: str
    # Pas besoin de redéfinir le hook !

class User(BaseFastForgeDocument):
    email: str
    # Pas besoin de redéfinir le hook !

class Book(BaseFastForgeDocument):
    isbn: str
    # Pas besoin de redéfinir le hook !

# RÉSULTAT
article = await Article.find_one(...)
article.title = "Nouveau"
await article.save()
# ✨ updated_at mis à jour automatiquement

user = await User.find_one(...)
user.email = "new@example.com"
await user.save()
# ✨ updated_at mis à jour automatiquement

book = await Book.find_one(...)
book.isbn = "123"
await book.save()
# ✨ updated_at mis à jour automatiquement
```

**Un hook défini = tous les modèles en bénéficient !**

### 2.8. Système d'Index MongoDB : Performance et Optimisation

#### 2.8.1. Qu'est-ce qu'un Index ?

Un **index** est une structure de données qui améliore la vitesse des opérations de requête sur une base de données. C'est l'équivalent de l'index d'un livre ou d'un répertoire alphabétique.

**Analogie du dictionnaire :**

Imaginez que vous cherchez le mot "zèbre" dans un dictionnaire de 2000 pages :

- **Sans index** : Vous devez lire toutes les pages une par une jusqu'à trouver "zèbre"
    
    - Temps : ~10 minutes pour 2000 pages
    - Méthode : Scan complet (full scan)
- **Avec index** : Vous utilisez l'index alphabétique
    
    - Vous allez directement à la lettre "Z"
    - Puis vous cherchez dans quelques pages seulement
    - Temps : ~10 secondes
    - Méthode : Recherche directe (index lookup)

**Gain de performance : 60x plus rapide !**

#### 2.8.2. Comment Fonctionnent les Index MongoDB ?

**Structure interne d'un index :**

MongoDB utilise des **B-trees** (arbres équilibrés) pour stocker les index. C'est une structure de données optimisée pour les recherches rapides.

**Exemple avec un index sur `public_id` :**

```
Index B-tree sur public_id :

                  [m]
                 /   \
          [d]              [t]
         /   \            /   \
    [a-c]  [e-l]    [n-s]  [u-z]
      |      |        |       |
   Documents Documents Documents Documents

Recherche de public_id = "p123..." :
1. Commence à la racine : "p" > "m" → branche droite
2. Compare avec "t" : "p" < "t" → branche gauche
3. Arrive à [n-s] : "p" est dans cette plage
4. Lit directement les quelques documents correspondants

Temps : O(log n) = très rapide même avec millions de documents
```

**Sans index (full scan) :**

```
Collection articles avec 1 000 000 de documents

Requête : find({public_id: "abc-123"})

MongoDB doit :
1. Lire document 1 → vérifier public_id → non
2. Lire document 2 → vérifier public_id → non
3. ...
4. Lire document 500 000 → vérifier public_id → oui !

Temps : ~500ms (dépend du volume)
Documents scannés : 500 000 en moyenne
```

**Avec index :**

```
Collection articles avec 1 000 000 de documents
Index B-tree sur public_id

Requête : find({public_id: "abc-123"})

MongoDB :
1. Consulte l'index B-tree (très rapide)
2. Trouve "abc-123" → pointe vers document #500000
3. Lit directement ce document

Temps : ~5ms
Documents scannés : 1 seul
```

**Gain : 100x plus rapide !**

#### 2.8.3. Types d'Index et Cas d'Usage

**1. Index Simple (Single Field Index)**

Index sur un seul champ.

**Syntaxe Beanie :**

```python
IndexModel([("field_name", 1)])  # 1 = ascendant, -1 = descendant
```

**Cas d'usage dans le projet :**

|Champ|Justification|Type de requête accélérée|
||||
|`public_id`|Recherche par UUID (très fréquent en API)|`find({public_id: "..."})`|
|`owner_id`|Filtrer par propriétaire (permissions)|`find({owner_id: user_id})`|
|`created_at`|Tri chronologique des listes|`find().sort({created_at: -1})`|
|`is_active`|Filtrer documents actifs (soft delete)|`find({is_active: true})`|
|`email`|Login utilisateur|`find({email: "..."})`|
|`slug`|URL-friendly (articles)|`find({slug: "mon-article"})`|

**Exemple Article :**

```python
class Article(BaseFastForgeDocument):
    class Settings:
        indexes = [
            IndexModel([("slug", 1)], unique=True),
        ]
```

**Requête accélérée :**

```python
article = await Article.find_one(Article.slug == "mon-premier-article")
# Très rapide grâce à l'index sur slug
```



**2. Index Unique (Unique Index)**

Index garantissant l'unicité d'une valeur dans la collection.

**Syntaxe Beanie :**

```python
IndexModel([("field_name", 1)], unique=True)
```

**Cas d'usage :**

|Champ|Modèle|Justification|
||||
|`public_id`|Tous|Garantit unicité des UUIDs|
|`email`|User|Un utilisateur par email|
|`username`|User|Pas de doublons de pseudos|
|`slug`|Article|URLs uniques|

**Comportement :**

```python
# Tentative d'insertion avec email existant
user1 = User(email="test@example.com", ...)
await user1.insert()  # ✅ Succès

user2 = User(email="test@example.com", ...)
await user2.insert()  # ❌ Erreur DuplicateKeyError
```

**Bénéfices :**

- Intégrité des données garantie au niveau base
- Pas besoin de vérifier manuellement l'unicité
- Erreur explicite en cas de conflit



**3. Index Composé (Compound Index)**

Index sur plusieurs champs combinés. **L'ordre des champs est crucial !**

**Syntaxe Beanie :**

```python
IndexModel([("field1", 1), ("field2", -1)])
```

**Règle du "prefix matching" :**

Un index composé `[A, B, C]` accélère :

- ✅ Requêtes sur `A`
- ✅ Requêtes sur `A, B`
- ✅ Requêtes sur `A, B, C`
- ❌ Requêtes sur `B` seul
- ❌ Requêtes sur `C` seul
- ❌ Requêtes sur `B, C`

**Exemple dans le projet :**

```python
# Index composé sur owner_id et is_active
IndexModel([("owner_id", 1), ("is_active", 1)])
```

**Requêtes accélérées :**

```python
# ✅ Accéléré : utilise les deux champs de l'index
articles = await Article.find(
    Article.owner_id == user_id,
    Article.is_active == True
).to_list()

# ✅ Accéléré : utilise le premier champ de l'index
articles = await Article.find(
    Article.owner_id == user_id
).to_list()

# ❌ PAS accéléré : commence par is_active (pas le premier champ)
articles = await Article.find(
    Article.is_active == True
).to_list()
```

**Cas d'usage :**

|Index|Requête accélérée|Cas d'usage|
||||
|`[owner_id, is_active]`|Documents actifs d'un user|Liste mes articles actifs|
|`[is_published, date_published]`|Articles publiés triés|Blog public chronologique|
|`[owner_id, created_at]`|Documents d'un user triés|Mon historique personnel|
|`[team_id, is_active]`|Documents actifs d'une équipe|Projets actifs de l'équipe|



**4. Index Full-Text (Text Index)**

Index spécialisé pour la recherche textuelle.

**Syntaxe Beanie :**

```python
IndexModel([("field", "text")])  # Note : "text" pas 1 ou -1
```

**Fonctionnalités :**

- **Stemming** : "cheval" trouve "chevaux", "chevaline"
- **Stop words** : Ignore mots courants ("le", "la", "de", "un")
- **Score de pertinence** : Tri par pertinence automatique
- **Multi-langue** : Support de 15+ langues
- **Pondération** : Certains champs plus importants

**Exemple :**

```python
class Article(BaseFastForgeDocument):
    class Settings:
        indexes = [
            IndexModel(
                [
                    ("title", "text"),
                    ("content", "text"),
                    ("tags", "text")
                ],
                name="article_text_index",
                weights={
                    "title": 10,      # Titre 10x plus important
                    "tags": 5,        # Tags 5x plus importants
                    "content": 1      # Contenu poids normal
                }
            )
        ]
```

**Requête full-text :**

```python
# Recherche de "mongodb fastapi"
results = await Article.find(
    {
        "$text": {
            "$search": "mongodb fastapi",
            "$language": "french",
            "$caseSensitive": False
        }
    },
    sort=[("$meta", TextScore)]  # Tri par pertinence
).to_list()

# Trouve tous les articles contenant "mongodb" OU "fastapi"
# Tri par score de pertinence (titre > tags > content)
```

**Avantages :**

- Recherche intelligente (pas juste LIKE SQL)
- Performance optimisée (index spécialisé)
- Score de pertinence automatique

**Limitations :**

- Un seul index text par collection
- Consomme plus d'espace disque
- Pas de recherche de phrases exactes par défaut



**5. Index Géospatial (Geospatial Index)**

Index pour requêtes de proximité géographique.

**Syntaxe Beanie :**

```python
IndexModel([("location", "2dsphere")])
```

**Cas d'usage :**

- Trouver les restaurants à proximité
- Magasins dans un rayon de X km
- Livraisons dans une zone

**Exemple :**

```python
class Store(BaseFastForgeDocument):
    location: Dict = {
        "type": "Point",
        "coordinates": [longitude, latitude]  # Attention : lng PUIS lat
    }
    
    class Settings:
        indexes = [
            IndexModel([("location", "2dsphere")])
        ]
```

**Requête de proximité :**

```python
# Magasins dans un rayon de 5 km de Paris (2.35, 48.85)
stores = await Store.find({
    "location": {
        "$near": {
            "$geometry": {
                "type": "Point",
                "coordinates": [2.35, 48.85]
            },
            "$maxDistance": 5000  # mètres
        }
    }
}).to_list()
```



**6. Index TTL (Time To Live)**

Index qui supprime automatiquement les documents après expiration.

**Syntaxe Beanie :**

```python
IndexModel([("expires_at", 1)], expireAfterSeconds=0)
```

**Cas d'usage :**

- Tokens temporaires (reset password, email verification)
- Sessions utilisateur
- Cache temporaire
- Logs avec rétention limitée

**Exemple :**

```python
class PasswordResetToken(BaseFastForgeDocument):
    token: str
    user_id: ObjectId
    expires_at: datetime  # Ce champ détermine l'expiration
    
    class Settings:
        indexes = [
            IndexModel([("expires_at", 1)], expireAfterSeconds=0)
        ]
```

**Fonctionnement :**

```python
# Création d'un token valable 1 heure
token = PasswordResetToken(
    token=generate_token(),
    user_id=user.id,
    expires_at=datetime.utcnow() + timedelta(hours=1)
)
await token.insert()

# MongoDB supprime automatiquement le document après 1 heure
# Pas besoin de job de nettoyage !
```

**Note :** MongoDB vérifie les expirations toutes les 60 secondes, donc la suppression peut être décalée de quelques secondes.

#### 2.8.4. Index Recommandés pour le Projet

**Sur `BaseFastForgeDocument` :**

```python
class BaseFastForgeDocument(Document):
    class Settings:
        indexes = [
            # Index unique sur public_id (recherche API fréquente)
            IndexModel([("public_id", 1)], unique=True),
            
            # Index sur owner_id (filtrage par propriétaire)
            IndexModel([("owner_id", 1)]),
            
            # Index sur created_at (tri chronologique)
            IndexModel([("created_at", -1)]),
            
            # Index sur is_active (soft delete)
            IndexModel([("is_active", 1)]),
            
            # Index composé : documents actifs d'un propriétaire (très fréquent)
            IndexModel([("owner_id", 1), ("is_active", 1)]),
            
            # Index composé : ownership + tri chronologique
            IndexModel([("owner_id", 1), ("created_at", -1)]),
        ]
```

**Sur `User` :**

```python
class User(BaseFastForgeDocument):
    class Settings:
        name = "users"
        indexes = [
            # Index unique sur email (login)
            IndexModel([("email", 1)], unique=True),
            
            # Index unique sur username si utilisé
            IndexModel([("username", 1)], unique=True, sparse=True),
            
            # Index sur role (filtrage admin)
            IndexModel([("role", 1)]),
        ]
```

**Sur `Article` :**

```python
class Article(BaseFastForgeDocument):
    class Settings:
        name = "articles"
        indexes = [
            # Index unique sur slug (URLs)
            IndexModel([("slug", 1)], unique=True),
            
            # Index composé : articles publiés triés
            IndexModel([("is_published", 1), ("date_published", -1)]),
            
            # Index full-text pour recherche
            IndexModel(
                [("title", "text"), ("content", "text"), ("tags", "text")],
                weights={"title": 3, "tags": 2, "content": 1}
            ),
        ]
```

**Sur `PasswordResetToken` (exemple TTL) :**

```python
class PasswordResetToken(BaseFastForgeDocument):
    class Settings:
        indexes = [
            # Index unique sur token
            IndexModel([("token", 1)], unique=True),
            
            # Index TTL pour suppression automatique
            IndexModel([("expires_at", 1)], expireAfterSeconds=0),
        ]
```

#### 2.8.5. Coûts et Compromis des Index

**Avantages :**

- ✅ **Requêtes rapides** : 10x à 1000x plus rapide selon volume
- ✅ **Tri optimisé** : Tri utilisant l'index (évite tri en mémoire)
- ✅ **Contraintes d'intégrité** : Index unique garantit unicité

**Coûts :**

- ❌ **Espace disque** : Chaque index consomme de l'espace (~10-20% de la taille de la collection)
- ❌ **Écritures plus lentes** : À chaque insertion/modification, tous les index doivent être mis à jour
- ❌ **Mémoire RAM** : Index chargés en RAM pour performance (working set)

**Règles d'or :**

1. **Créez des index sur les champs fréquemment recherchés/triés**
    
    - Champs utilisés dans `find()`, `sort()`, `aggregate()`
    - Champs utilisés dans les jointures (`lookup`)
2. **Ne créez PAS d'index sur des champs rarement utilisés**
    
    - Gaspillage d'espace et ralentissement des écritures
3. **Privilégiez les index composés aux multiples index simples**
    
    - Un index `[A, B]` est souvent meilleur que deux index `[A]` et `[B]`
4. **Surveillez l'utilisation des index**
    
    - MongoDB fournit `explain()` pour voir si l'index est utilisé
    - Supprimez les index inutilisés

#### 2.8.6. Monitoring et Optimisation des Index

**1. Vérifier si un index est utilisé (explain) :**

```python
# Requête avec explain
result = await Article.find(
    Article.is_published == True
).explain()

print(result["executionStats"]["executionStages"])
# Si "stage": "IXSCAN" → Index utilisé ✅
# Si "stage": "COLLSCAN" → Full scan, pas d'index ❌
```

**2. Statistiques d'utilisation des index :**

```python
# Via MongoDB shell
db.articles.aggregate([
    {$indexStats: {}}
])

# Retourne :
# - name: nom de l'index
# - accesses: nombre d'utilisations
# - since: date de création
```

**3. Index inutilisés à supprimer :**

Si un index a `accesses: 0` depuis longtemps → le supprimer pour économiser ressources.

**4. Slow query log :**

MongoDB log automatiquement les requêtes lentes (> 100ms par défaut).

```python
# Configurer le threshold
db.setProfilingLevel(1, {slowms: 50})  # Log si > 50ms
```

**5. Métriques importantes :**

- **Index Hit Rate** : % de requêtes utilisant un index (objectif > 95%)
- **Scan vs Index** : Ratio documents scannés / documents retournés (objectif ≈ 1)
- **Working Set** : Taille des index en RAM (doit tenir en mémoire)

#### 2.8.7. Création Automatique des Index avec Beanie

**Beanie crée automatiquement les index au démarrage :**

```python
# Dans main.py (startup)
@app.on_event("startup")
async def initialize_database():
    # Connexion MongoDB
    client = AsyncIOMotorClient(settings.MONGODB_URL)
    database = client[settings.DATABASE_NAME]
    
    # Initialisation Beanie avec tous les modèles
    await init_beanie(
        database=database,
        document_models=[
            User,
            Article,
            Book,
            # ... autres modèles
        ]
    )
    
    # ✨ Beanie crée automatiquement TOUS les index définis dans Settings
    # Pas besoin de commandes manuelles !
```

**Beanie gère :**

- Création des index manquants
- Détection des index existants (pas de duplication)
- Logs de création

**Logs typiques :**

```
INFO: Creating indexes for collection 'users'
INFO: Index 'email_1' created
INFO: Index 'username_1' created
INFO: Creating indexes for collection 'articles'
INFO: Index 'slug_1' created
INFO: Index 'article_text_index' created
```

#### 2.8.8. Migrations d'Index

**Problème :** Modification d'un index existant nécessite le recréer.

**Solution :** Scripts de migration

```python
# scripts/migrations/001_add_article_indexes.py
async def upgrade():
    """Ajoute de nouveaux index"""
    db = get_database()
    
    # Création d'un nouvel index
    await db.articles.create_index(
        [("category", 1), ("created_at", -1)]
    )
    
    print("Index created: category + created_at")

async def downgrade():
    """Rollback de la migration"""
    db = get_database()
    
    # Suppression de l'index
    await db.articles.drop_index("category_1_created_at_-1")
    
    print("Index dropped: category + created_at")
```

**Bonne pratique :** Versioner les migrations d'index avec le code.

#### 2.8.9. Résumé : Index MongoDB

**Points clés à retenir :**

1. ✅ **Les index accélèrent les requêtes de 10x à 1000x**
2. ✅ **Index unique garantit l'intégrité des données**
3. ✅ **Index composés pour requêtes multi-champs**
4. ✅ **Index full-text pour recherche intelligente**
5. ✅ **Beanie crée les index automatiquement**
6. ⚠️ **Les index ont un coût (espace, écritures plus lentes)**
7. 📊 **Surveillez l'utilisation avec explain()**

**Index recommandés pour le projet :**

|Modèle|Index|Type|Justification|
|||||
|Tous|`public_id`|Unique|Recherche API|
|Tous|`owner_id`|Simple|Filtrage ownership|
|Tous|`[owner_id, is_active]`|Composé|Documents actifs du user|
|User|`email`|Unique|Login|
|Article|`slug`|Unique|URLs|
|Article|`[is_published, date_published]`|Composé|Blog public|
|Article|`[title, content, tags]`|Full-text|Recherche|

**Création automatique via Beanie :**

```python
class MyModel(BaseFastForgeDocument):
    class Settings:
        indexes = [
            IndexModel([("field", 1)], unique=True),
            # ...
        ]
```

**Beanie s'occupe du reste au démarrage !**

### 2.9. Système de Soft Delete : Suppression Logique vs Physique

#### 2.9.1. Principe du Soft Delete

Le **soft delete** (suppression logique) est une technique où, au lieu de supprimer physiquement un enregistrement de la base de données, on le **marque simplement comme supprimé** via un champ booléen `is_active`.

**Comparaison :**

|Aspect|Hard Delete (physique)|Soft Delete (logique)|
||||
|Action|Suppression définitive de la BDD|Marquage comme inactif|
|Récupération|❌ Impossible|✅ Possible via `restore()`|
|Relations|⚠️ Clés étrangères cassées|✅ Préservées|
|Audit|❌ Perte de traçabilité|✅ Historique complet|
|Espace disque|✅ Libéré immédiatement|❌ Consommé (archivage)|
|Conformité RGPD|⚠️ Compliqué|✅ Facilité|

#### 2.9.2. Implémentation dans BaseFastForgeDocument

**Champs impliqués :**

```python
class BaseFastForgeDocument(Document):
    is_active: bool = Field(
        default=True,
        description="True = actif, False = supprimé logiquement"
    )
    
    deleted_at: Optional[datetime] = Field(
        default=None,
        description="Date et heure de la suppression logique"
    )
    
    deleted_by: Optional[PydanticObjectId] = Field(
        default=None,
        description="ID de l'utilisateur ayant supprimé"
    )
```

**Hook interceptant la suppression :**

```python
@before_event(Delete)
async def handle_soft_delete(self):
    """
    Intercepte la suppression et la transforme en désactivation
    si soft delete est activé dans la config du modèle.
    """
    
    # Récupérer la config du modèle (via décorateur @crud_model)
    config = self.get_config()
    soft_delete_enabled = config.get("soft_delete", True)
    
    if soft_delete_enabled:
        # Marquer comme supprimé au lieu de supprimer
        self.is_active = False
        self.deleted_at = datetime.utcnow()
        
        # Obtenir l'utilisateur actuel (si disponible)
        current_user = get_current_user_from_context()
        if current_user:
            self.deleted_by = current_user.id
        
        # Sauvegarder les modifications
        await self.save()
        
        # ANNULER la suppression physique de MongoDB
        raise PreventDelete()
        # PreventDelete est une exception spéciale qui stoppe l'événement Delete
```

**Flux complet :**

```
1. Utilisateur appelle : await article.delete()
    ↓
2. Beanie déclenche : before_event(Delete)
    ↓
3. Hook handle_soft_delete s'exécute
    ↓
4. Vérifie si soft_delete=True dans config
    ↓
5. Si oui :
   - Définit is_active = False
   - Définit deleted_at = maintenant
   - Définit deleted_by = user actuel
   - Sauvegarde les modifications (save)
   - Lève PreventDelete() → annule la suppression MongoDB
    ↓
6. Document toujours en base, juste marqué inactif
```

#### 2.9.3. Query Modifier : Filtrage Automatique

**Problème :** Comment s'assurer que les documents supprimés logiquement ne s'affichent pas dans les requêtes normales ?

**Solution :** Query modifier automatique

Beanie ne fournit pas de query modifier built-in pour soft delete, mais on peut l'implémenter via :

**Option 1 : Méthode find personnalisée**

```python
class BaseFastForgeDocument(Document):
    @classmethod
    async def find_active(cls, *args, **kwargs):
        """Trouve uniquement les documents actifs"""
        return cls.find(cls.is_active == True, *args, **kwargs)
    
    @classmethod
    async def find_all(cls, *args, **kwargs):
        """Trouve TOUS les documents (actifs et supprimés)"""
        return cls.find(*args, **kwargs)
```

**Usage :**

```python
# Par défaut, utiliser find_active() pour éviter les supprimés
articles = await Article.find_active().to_list()

# Si besoin de TOUS (y compris supprimés) :
all_articles = await Article.find_all().to_list()
```

**Option 2 : Middleware de requête (plus avancé)**

Créer un wrapper qui ajoute automatiquement le filtre `is_active=True` :

```python
from contextlib import asynccontextmanager

@asynccontextmanager
async def active_only_filter():
    """Context manager ajoutant le filtre is_active=True"""
    # Implémentation via monkey patching ou proxy
    pass
```

#### 2.9.4. Méthodes Utilitaires de Soft Delete

**1. Suppression logique**

```python
async def soft_delete(self, user: Optional[User] = None) -> None:
    """
    Supprime logiquement le document.
    
    Args:
        user: Utilisateur effectuant la suppression (optionnel)
    """
    self.is_active = False
    self.deleted_at = datetime.utcnow()
    
    if user:
        self.deleted_by = user.id
    else:
        current_user = get_current_user_from_context()
        if current_user:
            self.deleted_by = current_user.id
    
    await self.save()
```

**Usage :**

```python
article = await Article.find_one(...)
await article.soft_delete()
```



**2. Restauration**

```python
async def restore(self) -> None:
    """
    Restaure un document supprimé logiquement.
    Remet is_active à True et efface les métadonnées de suppression.
    """
    self.is_active = True
    self.deleted_at = None
    self.deleted_by = None
    await self.save()
```

**Usage :**

```python
article = await Article.find_one(Article.public_id == some_uuid)
if article and article.is_deleted():
    await article.restore()
```



**3. Vérification**

```python
def is_deleted(self) -> bool:
    """Vérifie si le document est supprimé logiquement"""
    return not self.is_active

def is_active_document(self) -> bool:
    """Vérifie si le document est actif"""
    return self.is_active
```



**4. Suppression définitive (hard delete)**

```python
async def permanently_delete(self) -> None:
    """
    Supprime DÉFINITIVEMENT le document de la base de données.
    ⚠️ Action irréversible !
    """
    # Bypass le soft delete hook en appelant directement MongoDB
    await self.delete()
```

**Usage restreint :**

- Réservé aux administrateurs
- Nécessite confirmation explicite
- Logué dans l'audit trail

#### 2.9.5. Configuration du Soft Delete

**Activation/désactivation par modèle :**

Via le décorateur `@crud_model` :

```python
# Soft delete activé (par défaut)
@crud_model(soft_delete=True)
class Article(BaseFastForgeDocument):
    pass

# Soft delete désactivé (suppression physique)
@crud_model(soft_delete=False)
class TemporaryFile(BaseFastForgeDocument):
    pass
```

**Via configuration externe :**

```yaml
# config/models/article.yaml
models:
  Article:
    soft_delete: true  # Peut être override en production
```

**Récupération de la config dans les hooks :**

```python
config = self.get_config()
soft_delete_enabled = config.get("soft_delete", True)  # True par défaut
```

#### 2.9.6. Cas d'Usage et Bonnes Pratiques

**Quand utiliser le soft delete :**

✅ **Documents avec relations complexes**

- Articles avec commentaires
- Utilisateurs avec historique d'actions
- Commandes avec transactions financières

✅ **Besoins de récupération**

- Erreurs utilisateur fréquentes
- Workflows d'approbation avec rejet/restauration

✅ **Conformité légale**

- RGPD : conservation des données pendant X années
- Audit trail requis par la loi

✅ **Analyse et reporting**

- Statistiques incluant données archivées
- Analyse de churn (utilisateurs partis)

**Quand NE PAS utiliser le soft delete :**

❌ **Données temporaires**

- Sessions utilisateur
- Tokens de vérification
- Cache temporaire

❌ **Données volumineuses**

- Logs (mieux : TTL index)
- Fichiers uploadés (mieux : archivage S3)

❌ **Données sensibles**

- Mots de passe (hashs)
- Données de paiement

#### 2.9.7. Interface Admin pour Soft Delete

**Vue "Corbeille" :**

Dans l'admin UI, une section dédiée aux documents supprimés :

```python
# Route admin
@router.get("/admin/trash/{model}")
async def trash_view(model: str):
    """Affiche les documents supprimés logiquement"""
    model_class = get_model_by_name(model)
    
    deleted_docs = await model_class.find(
        model_class.is_active == False
    ).sort(-model_class.deleted_at).to_list()
    
    return templates.TemplateResponse("admin/trash.html", {
        "model": model,
        "documents": deleted_docs
    })
```

**Actions disponibles :**

- 👁️ Visualiser le document supprimé
- ♻️ Restaurer
- 🗑️ Supprimer définitivement (confirmation requise)
- 📊 Voir qui a supprimé et quand

#### 2.9.8. Nettoyage Périodique (Garbage Collection)

**Problème :** Les documents supprimés logiquement s'accumulent et consomment de l'espace.

**Solution :** Job de nettoyage périodique

```python
# Job exécuté quotidiennement
async def cleanup_old_soft_deleted():
    """
    Supprime définitivement les documents supprimés logiquement
    depuis plus de X jours (défini par config).
    """
    retention_days = settings.SOFT_DELETE_RETENTION_DAYS  # Ex: 30 jours
    cutoff_date = datetime.utcnow() - timedelta(days=retention_days)
    
    for model_class in [Article, User, Book]:  # Tous les modèles
        # Trouver les documents supprimés depuis > retention_days
        old_deleted = await model_class.find(
            model_class.is_active == False,
            model_class.deleted_at < cutoff_date
        ).to_list()
        
        # Suppression définitive
        for doc in old_deleted:
            await doc.permanently_delete()
            logger.info(f"Permanently deleted {model_class.__name__} {doc.public_id}")
```

**Configuration recommandée :**

- Documents standards : 30 jours de rétention
- Documents importants : 90 jours
- Documents légaux : selon obligations légales

#### 2.9.9. Résumé : Soft Delete

**Points clés :**

1. ✅ **Soft delete = marquage comme inactif** (is_active=False)
2. ✅ **Hook intercepte delete() automatiquement**
3. ✅ **Récupération possible via restore()**
4. ✅ **Configuration par modèle** (peut être désactivé)
5. ✅ **Traçabilité complète** (qui, quand)
6. ⚠️ **Nécessite filtrage explicite** (find_active vs find_all)
7. 🗑️ **Nettoyage périodique recommandé**

**Champs du soft delete :**

```python
is_active: bool = True          # État actif/supprimé
deleted_at: Optional[datetime]  # Quand
deleted_by: Optional[ObjectId]  # Qui
```

**Méthodes principales :**

```python
await doc.soft_delete()      # Suppression logique
await doc.restore()          # Restauration
doc.is_deleted()             # Vérification
await doc.permanently_delete()  # Suppression définitive
```

**Le soft delete est activé par défaut pour tous les modèles héritant de `BaseFastForgeDocument` !**



### 2.10. Système de Références entre Modèles

#### 2.10.1. Types de Références dans Beanie

Beanie offre deux approches pour gérer les relations entre documents :

**1. Link (Référence Forte)**

`Link` est une classe spéciale de Beanie qui permet de référencer un autre document et de le charger automatiquement.

**Avantages :**

- ✅ Chargement automatique du document lié (fetch)
- ✅ Type-safe (IDE autocomplétion)
- ✅ Support lazy et eager loading
- ✅ Validation de l'existence du document

**Inconvénients :**

- ❌ Overhead de performance (requête supplémentaire)
- ❌ Complexité accrue
- ❌ Nécessite gestion explicite du fetch

**Syntaxe :**

```python
from beanie import Link

class Article(BaseFastForgeDocument):
    title: str
    author: Link[User]  # Référence forte vers User
```

**Usage :**

```python
# Création avec référence
user = await User.find_one(...)
article = Article(
    title="Mon article",
    author=user  # On passe directement l'objet User
)
await article.insert()

# Récupération avec fetch
article = await Article.find_one(Article.public_id == uuid)
await article.fetch_link(Article.author)  # Charge l'auteur
print(article.author.email)  # Accès direct aux données de l'auteur

# Ou fetch automatique lors de la requête
article = await Article.find_one(
    Article.public_id == uuid,
    fetch_links=True  # Charge tous les Links automatiquement
)
print(article.author.email)
```



**2. PydanticObjectId (Référence Simple)**

Simple champ contenant l'ID MongoDB du document lié.

**Avantages :**

- ✅ Performance optimale (une seule requête)
- ✅ Simplicité
- ✅ Contrôle total sur le chargement
- ✅ Pas d'overhead

**Inconvénients :**

- ❌ Pas de chargement automatique
- ❌ Nécessite requête manuelle pour accéder aux données
- ❌ Moins de type-safety

**Syntaxe :**

```python
from beanie import PydanticObjectId

class Article(BaseFastForgeDocument):
    title: str
    author_id: PydanticObjectId  # Simple référence par ID
```

**Usage :**

```python
# Création avec référence
user = await User.find_one(...)
article = Article(
    title="Mon article",
    author_id=user.id  # On passe uniquement l'ID
)
await article.insert()

# Récupération : chargement manuel de l'auteur
article = await Article.find_one(Article.public_id == uuid)
author = await User.get(article.author_id)  # Requête manuelle
print(author.email)
```

#### 2.10.2. Recommandations pour le Projet

**Pour `owner_id` et `created_by` dans BaseFastForgeDocument :**

**✅ Recommandation : PydanticObjectId**

Raisons :

1. **Performance** : Ces champs sont utilisés principalement pour vérification (ownership check), pas pour afficher les données complètes de l'utilisateur
2. **Fréquence** : Vérifiés sur chaque requête nécessitant ownership
3. **Simplicité** : Pas besoin de fetch systématique

```python
class BaseFastForgeDocument(Document):
    owner_id: PydanticObjectId
    created_by: PydanticObjectId
```

**Usage typique :**

```python
# Vérification d'ownership (pas besoin de charger le user complet)
def verify_ownership(article: Article, current_user: User):
    if article.owner_id != current_user.id:
        raise PermissionError("Not owner")
```



**Pour les relations métier (ex: Article.author) :**

**⚡ Option 1 : Link (si besoin d'afficher les données liées)**

Utilisez `Link` si vous avez besoin d'afficher les données complètes du document lié dans les réponses API.

```python
class Article(BaseFastForgeDocument):
    title: str
    author: Link[User]  # Pour afficher nom, avatar, etc. dans la liste d'articles
```

**Avantage :** Response API enrichie sans requête supplémentaire dans le code métier

```python
# Route API
@router.get("/articles")
async def list_articles():
    articles = await Article.find_all(fetch_links=True).to_list()
    # Chaque article a son author chargé automatiquement
    return [
        {
            "title": a.title,
            "author": {
                "name": a.author.username,
                "avatar": a.author.avatar_url
            }
        }
        for a in articles
    ]
```



**⚡ Option 2 : PydanticObjectId + chargement explicite (si performance critique)**

Utilisez `PydanticObjectId` si les données liées ne sont pas toujours nécessaires.

```python
class Article(BaseFastForgeDocument):
    title: str
    author_id: PydanticObjectId
```

**Avantage :** Chargement conditionnel selon besoin

```python
# Route liste : pas besoin de l'auteur complet
@router.get("/articles")
async def list_articles():
    articles = await Article.find_all().to_list()
    return [{"title": a.title, "author_id": str(a.author_id)} for a in articles]

# Route détail : chargement de l'auteur uniquement pour ce cas
@router.get("/articles/{id}")
async def get_article(id: UUID):
    article = await Article.find_by_public_id(id)
    author = await User.get(article.author_id)  # Chargement explicite
    return {
        "title": article.title,
        "author": author.dict()
    }
```

#### 2.10.3. Relations Complexes

**One-to-Many avec BackLink :**

Beanie supporte les relations inverses avec `BackLink`.

```python
class User(BaseFastForgeDocument):
    username: str
    articles: BackLink[Article] = []  # Relation inverse

class Article(BaseFastForgeDocument):
    title: str
    author: Link[User]
```

**Usage :**

```python
user = await User.find_one(User.username == "john")
await user.fetch_all_links()  # Charge tous les articles de l'auteur
print([a.title for a in user.articles])
```

**⚠️ Attention :** Les BackLinks ajoutent de la complexité. À utiliser seulement si vraiment nécessaire.



**Many-to-Many :**

Pour des relations many-to-many, utilisez une liste de références.

```python
class Article(BaseFastForgeDocument):
    title: str
    tags: List[Link[Tag]]  # Plusieurs tags par article

class Tag(BaseFastForgeDocument):
    name: str
    articles: BackLink[Article] = []  # Articles ayant ce tag
```

#### 2.10.4. Performance et Optimisation

**Problème N+1 :**

Si vous récupérez 100 articles et que chacun a un auteur Link sans `fetch_links=True` :

- Requête 1 : Récupération des 100 articles
- Requêtes 2-101 : Une requête par article pour charger l'auteur
- **Total : 101 requêtes ! ❌**

**Solution :**

```python
# ✅ Bonne pratique : fetch_links=True
articles = await Article.find_all(fetch_links=True).to_list()
# Total : 2 requêtes (articles + tous les auteurs en bulk)
```

Ou utilisez PydanticObjectId et chargez manuellement en bulk :

```python
articles = await Article.find_all().to_list()
author_ids = [a.author_id for a in articles]
authors = await User.find(In(User.id, author_ids)).to_list()
authors_dict = {a.id: a for a in authors}

# Reconstruction
for article in articles:
    article.author = authors_dict[article.author_id]
```

#### 2.10.5. Décision Finale pour le Projet

**Implémentation recommandée dans `BaseFastForgeDocument` :**

```python
class BaseFastForgeDocument(Document):
    # IDs
    public_id: UUID = Field(default_factory=uuid4, unique=True)
    
    # Timestamps
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    
    # Ownership : PydanticObjectId pour performance
    created_by: PydanticObjectId  # Simple ID, pas Link
    owner_id: PydanticObjectId     # Simple ID, pas Link
    
    # Soft delete
    is_active: bool = True
    deleted_at: Optional[datetime] = None
    deleted_by: Optional[PydanticObjectId] = None  # ID aussi
```

**Pour les modèles métier, le choix reste flexible :**

```python
# Option A : Link si besoin d'afficher les données liées souvent
class Article(BaseFastForgeDocument):
    author: Link[User]

# Option B : PydanticObjectId si performance critique
class Article(BaseFastForgeDocument):
    author_id: PydanticObjectId
```

**Laisser le choix au développeur selon les besoins spécifiques de chaque modèle !**



## Conclusion de la Section 2

Cette section architecture technique détaille tous les aspects fondamentaux du système :

✅ **Stack moderne** : FastAPI + Beanie + MongoDB  
✅ **Configuration hybride** : Décorateurs + configs externes  
✅ **Génération automatique** : DTOs, routes, admin UI  
✅ **Hot reload** : Itération rapide en développement  
✅ **Mixins réutilisables** : Composition flexible  
✅ **BaseFastForgeDocument** : Fondation solide avec tous les champs standards  
✅ **Hooks héréditaires** : Automatisation complète  
✅ **Index MongoDB** : Performance optimisée  
✅ **Soft delete** : Récupération et traçabilité  
✅ **Références flexibles** : Link ou PydanticObjectId selon besoins

**Tous ces composants travaillent ensemble pour créer une architecture robuste, performante et maintenable !**



## 2.11. Système de Gestion des Erreurs : Architecture Modulaire

### 2.11.1. Philosophie et Objectifs

Le système de gestion des erreurs est conçu pour fournir :

- **Erreurs typées** : Exceptions personnalisées par module
- **Codes d'erreur standardisés** : Format uniforme pour le frontend
- **Messages localisables** : Support multilingue (i18n)
- **Contexte riche** : Métadonnées pour debugging
- **Logging automatique** : Traçabilité complète
- **Réponses HTTP cohérentes** : Format JSON standardisé

### 2.11.2. Architecture Hiérarchique des Exceptions

**Hiérarchie des exceptions personnalisées :**

```
Exception (Python standard)
    └── FastForgeException (base de toutes nos exceptions)
            ├── AuthenticationException (module auth)
            │   ├── InvalidCredentialsException
            │   ├── TokenExpiredException
            │   ├── TokenInvalidException
            │   ├── EmailNotVerifiedException
            │   └── AccountLockedException
            │
            ├── AuthorizationException (module permissions)
            │   ├── InsufficientPermissionsException
            │   ├── OwnershipViolationException
            │   ├── RoleRequiredException
            │   └── ResourceAccessDeniedException
            │
            ├── ValidationException (module validation)
            │   ├── DataValidationException
            │   ├── UniqueConstraintException
            │   ├── ForeignKeyException
            │   ├── InvalidFormatException
            │   └── MissingRequiredFieldException
            │
            ├── ResourceException (module CRUD)
            │   ├── ResourceNotFoundException
            │   ├── ResourceAlreadyExistsException
            │   ├── ResourceConflictException
            │   └── ResourceGoneException (soft deleted)
            │
            ├── FileException (module files)
            │   ├── FileUploadException
            │   ├── FileSizeExceededException
            │   ├── InvalidFileTypeException
            │   ├── FileNotFoundExce Exception
            │   └── StorageException
            │
            ├── DatabaseException (module database)
            │   ├── ConnectionException
            │   ├── QueryException
            │   ├── TransactionException
            │   └── IndexException
            │
            ├── ConfigurationException (module config)
            │   ├── InvalidConfigException
            │   ├── MissingConfigException
            │   └── ConfigConflictException
            │
            ├── RateLimitException (module rate limiting)
            │   ├── TooManyRequestsException
            │   └── QuotaExceededException
            │
            └── BusinessLogicException (module métier)
                ├── WorkflowException
                ├── StateTransitionException
                └── BusinessRuleException
```

### 2.11.3. Structure d'une Exception Personnalisée

**Classe de base `FastForgeException` :**

Toutes les exceptions héritent de cette classe de base qui fournit :

```python
Attributs standards :
- error_code: str           # Code d'erreur unique (ex: "AUTH_001")
- message: str              # Message d'erreur par défaut
- status_code: int          # Code HTTP (400, 401, 403, 404, etc.)
- module: str               # Module concerné ("auth", "crud", "files", etc.)
- details: Dict[str, Any]   # Contexte additionnel
- translatable: bool        # Si le message peut être traduit
- log_level: str           # Niveau de log ("ERROR", "WARNING", "INFO")

Méthodes :
- to_dict() -> Dict         # Sérialisation pour réponse HTTP
- get_localized_message(lang: str) -> str  # Message traduit
- log()                     # Log automatique avec contexte
```

**Exemple d'exception personnalisée :**

```python
Classe : InvalidCredentialsException

Hérite de : AuthenticationException → FastForgeException

Configuration :
- error_code = "AUTH_001"
- message = "Invalid email or password"
- status_code = 401
- module = "auth"
- translatable = True
- log_level = "WARNING"

Usage :
raise InvalidCredentialsException(
    details={"email": user_email, "attempt": attempt_count}
)

Résultat HTTP :
{
    "error": {
        "code": "AUTH_001",
        "message": "Invalid email or password",
        "module": "auth",
        "details": {
            "email": "user@example.com",
            "attempt": 3
        }
    },
    "timestamp": "2024-01-15T10:30:00Z",
    "request_id": "req_abc123"
}
```

### 2.11.4. Codes d'Erreur Standardisés

**Format des codes d'erreur :** `MODULE_XXX`

|Module|Préfixe|Plage|Exemples|
|||||
|Authentication|AUTH_|001-099|AUTH_001 (credentials), AUTH_002 (token)|
|Authorization|PERM_|100-199|PERM_100 (insufficient), PERM_101 (ownership)|
|Validation|VAL_|200-299|VAL_200 (format), VAL_201 (unique)|
|Resources|RES_|300-399|RES_300 (not found), RES_301 (conflict)|
|Files|FILE_|400-499|FILE_400 (size), FILE_401 (type)|
|Database|DB_|500-599|DB_500 (connection), DB_501 (query)|
|Configuration|CFG_|600-699|CFG_600 (invalid), CFG_601 (missing)|
|Rate Limit|RATE_|700-799|RATE_700 (too many), RATE_701 (quota)|
|Business|BIZ_|800-899|BIZ_800 (workflow), BIZ_801 (state)|
|Groups|GRP_|900-999|GRP_900 (not found), GRP_901 (full)|

**Catalogue complet des erreurs :**

**Module Authentication (AUTH_001 à AUTH_099) :**

- `AUTH_001` : Invalid credentials
- `AUTH_002` : Token expired
- `AUTH_003` : Token invalid or malformed
- `AUTH_004` : Email not verified
- `AUTH_005` : Account locked
- `AUTH_006` : Account disabled
- `AUTH_007` : Password reset required
- `AUTH_008` : Two-factor authentication required
- `AUTH_009` : Invalid refresh token
- `AUTH_010` : Session expired

**Module Authorization (PERM_100 à PERM_199) :**

- `PERM_100` : Insufficient permissions
- `PERM_101` : Ownership violation
- `PERM_102` : Role required
- `PERM_103` : Resource access denied
- `PERM_104` : Admin privileges required
- `PERM_105` : Group membership required
- `PERM_106` : Custom permission check failed

**Module Validation (VAL_200 à VAL_299) :**

- `VAL_200` : Data validation failed
- `VAL_201` : Unique constraint violation
- `VAL_202` : Foreign key constraint violation
- `VAL_203` : Invalid format
- `VAL_204` : Missing required field
- `VAL_205` : Value out of range
- `VAL_206` : Invalid enum value
- `VAL_207` : Invalid email format
- `VAL_208` : Password too weak
- `VAL_209` : Invalid UUID format

**Module Resources (RES_300 à RES_399) :**

- `RES_300` : Resource not found
- `RES_301` : Resource already exists
- `RES_302` : Resource conflict
- `RES_303` : Resource gone (soft deleted)
- `RES_304` : Resource locked
- `RES_305` : Circular reference detected

**Module Files (FILE_400 à FILE_499) :**

- `FILE_400` : File size exceeded
- `FILE_401` : Invalid file type
- `FILE_402` : File upload failed
- `FILE_403` : File not found
- `FILE_404` : Storage error
- `FILE_405` : Virus detected
- `FILE_406` : Image processing failed

**Module Database (DB_500 à DB_599) :**

- `DB_500` : Connection failed
- `DB_501` : Query execution failed
- `DB_502` : Transaction failed
- `DB_503` : Index creation failed
- `DB_504` : Timeout
- `DB_505` : Duplicate key error

**Module Configuration (CFG_600 à CFG_699) :**

- `CFG_600` : Invalid configuration
- `CFG_601` : Missing configuration
- `CFG_602` : Configuration conflict
- `CFG_603` : Invalid decorator usage
- `CFG_604` : Missing custom function

**Module Rate Limit (RATE_700 à RATE_799) :**

- `RATE_700` : Too many requests
- `RATE_701` : Quota exceeded
- `RATE_702` : Concurrent requests limit

**Module Business (BIZ_800 à BIZ_899) :**

- `BIZ_800` : Workflow error
- `BIZ_801` : Invalid state transition
- `BIZ_802` : Business rule violation
- `BIZ_803` : Insufficient balance
- `BIZ_804` : Deadline passed

**Module Groups (GRP_900 à GRP_999) :**

- `GRP_900` : Group not found
- `GRP_901` : Group full (max members)
- `GRP_902` : Already member
- `GRP_903` : Not a member
- `GRP_904` : Cannot leave (last admin)
- `GRP_905` : Invalid group role

### 2.11.5. Middleware de Gestion des Erreurs

**ExceptionHandlerMiddleware :**

Middleware global qui intercepte toutes les exceptions et les transforme en réponses HTTP standardisées.

**Fonctionnement :**

```
1. Une exception est levée dans n'importe quel endpoint
    ↓
2. Le middleware intercepte l'exception
    ↓
3. Vérification du type d'exception
    ↓
4. Si FastForgeException :
   - Extraction des métadonnées (code, message, status, etc.)
   - Log automatique selon log_level
   - Génération réponse JSON standardisée
    ↓
5. Si exception Python standard :
   - Conversion en FastForgeException générique
   - Log ERROR
   - Réponse 500 Internal Server Error
    ↓
6. Ajout des headers de contexte :
   - X-Request-ID : Identifiant unique de requête
   - X-Error-Code : Code d'erreur
   - X-Error-Module : Module concerné
    ↓
7. Retour de la réponse HTTP au client
```

**Format de réponse standardisé :**

```json
{
    "error": {
        "code": "AUTH_001",
        "message": "Invalid credentials",
        "module": "auth",
        "details": {
            "email": "user@example.com",
            "field": "password"
        }
    },
    "timestamp": "2024-01-15T10:30:00Z",
    "request_id": "req_abc123",
    "path": "/api/auth/login"
}
```

**Comportement selon l'environnement :**

|Environnement|Stack trace|Details|Messages techniques|
|||||
|Development|✅ Inclus|✅ Complets|✅ Visibles|
|Staging|⚠️ Optionnel|✅ Complets|⚠️ Limités|
|Production|❌ Masqué|⚠️ Filtrés|❌ Masqués|

### 2.11.6. Internationalisation (i18n) des Messages

**Support multilingue :**

Les messages d'erreur peuvent être traduits automatiquement selon la langue de l'utilisateur.

**Détection de la langue :**

1. Header HTTP `Accept-Language`
2. Paramètre query `?lang=fr`
3. Préférence utilisateur (en base)
4. Langue par défaut (anglais)

**Structure des traductions :**

```yaml
# locales/fr.yaml
errors:
  AUTH_001:
    message: "Email ou mot de passe invalide"
    hint: "Vérifiez vos identifiants et réessayez"
  
  AUTH_002:
    message: "Votre session a expiré"
    hint: "Veuillez vous reconnecter"
  
  PERM_100:
    message: "Permissions insuffisantes"
    hint: "Vous n'avez pas les droits nécessaires pour cette action"
  
  RES_300:
    message: "Ressource non trouvée"
    hint: "La ressource demandée n'existe pas ou a été supprimée"
```

**Réponse localisée :**

```json
{
    "error": {
        "code": "AUTH_001",
        "message": "Email ou mot de passe invalide",
        "hint": "Vérifiez vos identifiants et réessayez",
        "module": "auth"
    },
    "lang": "fr"
}
```

### 2.11.7. Logging et Traçabilité

**Logging automatique des erreurs :**

Chaque exception loggée contient :

- **Timestamp** : Date/heure précise
- **Error code** : Code d'erreur
- **Module** : Module concerné
- **Request ID** : Identifiant de requête (traçabilité)
- **User ID** : Utilisateur concerné (si connecté)
- **IP Address** : Adresse IP du client
- **Endpoint** : Route API appelée
- **Stack trace** : Pile d'appels (si pertinent)
- **Context** : Données additionnelles

**Niveaux de log selon erreur :**

|Niveau|Erreurs concernées|Action|
||||
|DEBUG|Validation mineure|Log uniquement|
|INFO|Ressource non trouvée|Log + métrique|
|WARNING|Tentative accès non autorisé|Log + alerte si répété|
|ERROR|Erreur serveur, DB|Log + notification admin|
|CRITICAL|Panne système|Log + alerte immédiate|

**Exemple de log structuré (JSON) :**

```json
{
    "timestamp": "2024-01-15T10:30:00Z",
    "level": "WARNING",
    "logger": "kifekwa.exceptions",
    "error_code": "AUTH_001",
    "module": "auth",
    "message": "Invalid credentials",
    "request_id": "req_abc123",
    "user_id": null,
    "ip_address": "192.168.1.100",
    "endpoint": "/api/auth/login",
    "method": "POST",
    "details": {
        "email": "user@example.com",
        "attempt": 3
    }
}
```

### 2.11.8. Gestion des Erreurs dans les Hooks

**Exceptions dans les hooks Beanie :**

Les hooks peuvent également lever des exceptions personnalisées.

**Exemple :**

```python
Hook dans BaseFastForgeDocument :

@before_event(Insert)
async def validate_before_insert(self):
    # Validation métier
    if not self.owner_id:
        raise ValidationException(
            error_code="VAL_204",
            message="Owner ID is required",
            details={"model": self.__class__.__name__}
        )
    
    # Vérification de permissions custom
    if not await self.check_custom_permission():
        raise AuthorizationException(
            error_code="PERM_106",
            message="Custom permission check failed"
        )
```

**Gestion :**

- Les exceptions levées dans les hooks sont propagées jusqu'au middleware
- Transformation automatique en réponse HTTP
- Rollback automatique de la transaction

### 2.11.9. Erreurs et Admin UI

**Affichage des erreurs dans l'interface admin :**

- **Logs d'erreurs** : Vue dédiée avec filtrage par module, code, niveau
- **Statistiques** : Dashboard avec graphiques des erreurs fréquentes
- **Alertes** : Notifications pour erreurs critiques
- **Export** : Export CSV/JSON des logs pour analyse

**Gestion proactive :**

- Détection des patterns d'erreurs répétées
- Suggestions de corrections
- Documentation contextuelle

### 2.11.10. Tests des Exceptions

**Stratégie de tests :**

Chaque exception doit être testée :

- Levée dans le bon contexte
- Code d'erreur correct
- Status HTTP approprié
- Message localisé
- Logging effectif

**Exemple de test :**

```python
Test : test_invalid_credentials_exception

Setup :
- Mock d'un utilisateur avec mauvais mot de passe
- Tentative de login

Assert :
- Exception InvalidCredentialsException levée
- Status code = 401
- Error code = "AUTH_001"
- Log WARNING créé
- Request ID présent dans réponse
```

### 2.11.11. Documentation des Erreurs

**Documentation OpenAPI enrichie :**

Chaque endpoint documente les erreurs possibles dans Swagger UI :

```yaml
/api/articles/{id}:
  get:
    responses:
      200:
        description: Success
      401:
        description: Unauthorized
        content:
          application/json:
            example:
              error:
                code: "AUTH_002"
                message: "Token expired"
      403:
        description: Forbidden
        content:
          application/json:
            example:
              error:
                code: "PERM_101"
                message: "Ownership violation"
      404:
        description: Not Found
        content:
          application/json:
            example:
              error:
                code: "RES_300"
                message: "Resource not found"
```

**Guide des erreurs :**

Documentation utilisateur listant toutes les erreurs avec :

- Code et description
- Causes possibles
- Solutions recommandées
- Exemples de réponse

### 2.11.12. Résumé : Système de Gestion des Erreurs

**Points clés :**

1. ✅ **Hiérarchie claire** : Exceptions organisées par module
2. ✅ **Codes standardisés** : Format MODULE_XXX unique
3. ✅ **Multilingue** : Messages traduits automatiquement
4. ✅ **Contexte riche** : Métadonnées pour debugging
5. ✅ **Logging automatique** : Traçabilité complète
6. ✅ **Réponses uniformes** : Format JSON cohérent
7. ✅ **Documentation** : Swagger UI + guide utilisateur
8. ✅ **Testabilité** : Chaque exception testée

**Structure des fichiers :**

```
app/
├── core/
│   ├── exceptions/
│   │   ├── __init__.py
│   │   ├── base.py              # FastForgeException
│   │   ├── auth.py              # Exceptions auth
│   │   ├── authorization.py     # Exceptions permissions
│   │   ├── validation.py        # Exceptions validation
│   │   ├── resources.py         # Exceptions CRUD
│   │   ├── files.py            # Exceptions files
│   │   ├── database.py         # Exceptions DB
│   │   ├── config.py           # Exceptions config
│   │   ├── rate_limit.py       # Exceptions rate limit
│   │   ├── business.py         # Exceptions métier
│   │   └── groups.py           # Exceptions groupes
│   │
│   ├── middleware/
│   │   └── error_handler.py    # Middleware global
│   │
│   └── locales/
│       ├── en.yaml             # Traductions anglais
│       ├── fr.yaml             # Traductions français
│       └── es.yaml             # Traductions espagnol
```



## 2.12. Système de Gestion des Groupes : Collaboration et Permissions

### 2.12.1. Vue d'Ensemble et Objectifs

Le système de groupes permet :

- **Organisation en équipes** : Regroupement d'utilisateurs
- **Permissions collectives** : Droits partagés au sein d'un groupe
- **Hiérarchie de rôles** : Admin, membre, invité au sein des groupes
- **Gestion de projets** : Documents et ressources partagés par groupe
- **Ownership collective** : Ressources appartenant à un groupe

**Cas d'usage :**

- Équipes de projet
- Départements d'entreprise
- Classes d'étudiants
- Communautés d'intérêt

### 2.12.2. Modèle de Données Group

**Classe `Group` héritant de `BaseFastForgeDocument` :**

```python
Champs du modèle Group :

# Informations de base (héritées de BaseFastForgeDocument)
- internal_id : ObjectId          # ID MongoDB
- public_id : UUID                # ID public exposé
- created_at : datetime           # Date création
- updated_at : datetime           # Date modification
- is_active : bool                # Soft delete
- created_by : PydanticObjectId   # Créateur du groupe
- owner_id : PydanticObjectId     # Propriétaire actuel

# Informations spécifiques au groupe
- name : str                      # Nom du groupe (unique)
- slug : str                      # URL-friendly slug (unique)
- description : Optional[str]     # Description du groupe
- avatar_url : Optional[str]      # Avatar du groupe
- color : str                     # Couleur d'identification (hex)

# Configuration
- is_public : bool = False        # Groupe public ou privé
- max_members : Optional[int]     # Limite de membres (None = illimité)
- allow_invitations : bool = True # Membres peuvent inviter
- require_approval : bool = False # Adhésions nécessitent approbation

# Statistiques
- member_count : int = 0          # Nombre de membres
- resource_count : int = 0        # Nombre de ressources partagées

# Métadonnées
- tags : List[str] = []           # Tags du groupe
- settings : Dict = {}            # Paramètres personnalisés
```

**Index MongoDB sur Group :**

```python
Indexes :
- Index unique sur "name"
- Index unique sur "slug"
- Index sur "is_public" (filtrage public/privé)
- Index sur "created_by" (groupes créés par user)
- Index composé sur ["is_public", "created_at"] (liste chronologique)
- Index full-text sur ["name", "description", "tags"]
```

### 2.12.3. Modèle de Relation GroupMembership

**Association User ↔ Group avec rôle :**

La relation many-to-many entre User et Group est gérée via un modèle intermédiaire `GroupMembership`.

```python
Classe GroupMembership (hérite de BaseFastForgeDocument) :

# Relations
- user_id : PydanticObjectId       # Utilisateur membre
- group_id : PydanticObjectId      # Groupe
- user : Link[User]                # Référence forte (optionnel)
- group : Link[Group]              # Référence forte (optionnel)

# Rôle dans le groupe
- role : GroupRole                 # Enum: OWNER, ADMIN, MEMBER, GUEST

# Statut
- status : MembershipStatus        # Enum: ACTIVE, PENDING, SUSPENDED
- joined_at : datetime             # Date d'adhésion
- invited_by : Optional[PydanticObjectId]  # Qui a invité

# Permissions spécifiques (override du rôle)
- can_invite : Optional[bool]      # Permission custom
- can_edit_resources : Optional[bool]
- can_delete_resources : Optional[bool]

# Métadonnées
- custom_title : Optional[str]     # Titre personnalisé dans le groupe
- notes : Optional[str]            # Notes internes
```

**Enum GroupRole :**

```python
GroupRole (Énumération) :
- OWNER = "owner"           # Propriétaire, tous les droits
- ADMIN = "admin"           # Administrateur, gestion membres et ressources
- MEMBER = "member"         # Membre standard, accès ressources
- GUEST = "guest"           # Invité, accès lecture seule
```

**Enum MembershipStatus :**

```python
MembershipStatus (Énumération) :
- ACTIVE = "active"         # Membre actif
- PENDING = "pending"       # En attente d'approbation
- SUSPENDED = "suspended"   # Suspendu temporairement
```

**Index MongoDB sur GroupMembership :**

```python
Indexes :
- Index composé unique sur ["user_id", "group_id"] (pas de doublons)
- Index sur "group_id" (membres d'un groupe)
- Index sur "user_id" (groupes d'un utilisateur)
- Index sur "role" (filtrage par rôle)
- Index sur "status" (filtrage par statut)
- Index composé sur ["group_id", "status", "role"] (requêtes fréquentes)
```

### 2.12.4. Hiérarchie des Rôles et Permissions

**Matrice des permissions par rôle :**

|Action|OWNER|ADMIN|MEMBER|GUEST|
||||||
|**Gestion du groupe**|||||
|Modifier infos groupe|✅|✅|❌|❌|
|Supprimer groupe|✅|❌|❌|❌|
|Transférer propriété|✅|❌|❌|❌|
|**Gestion des membres**|||||
|Inviter membres|✅|✅|⚠️|❌|
|Approuver demandes|✅|✅|❌|❌|
|Retirer membres|✅|✅|❌|❌|
|Changer rôles|✅|⚠️|❌|❌|
|Suspendre membres|✅|✅|❌|❌|
|**Gestion des ressources**|||||
|Créer ressources|✅|✅|✅|❌|
|Modifier propres ressources|✅|✅|✅|❌|
|Modifier toutes ressources|✅|✅|❌|❌|
|Supprimer propres ressources|✅|✅|✅|❌|
|Supprimer toutes ressources|✅|✅|❌|❌|
|Voir ressources|✅|✅|✅|⚠️|

**Légende :**

- ✅ : Autorisé par défaut
- ❌ : Interdit par défaut
- ⚠️ : Configurable selon paramètres du groupe

**Permissions configurables :**

Certaines permissions peuvent être activées/désactivées dans les settings du groupe :

- `allow_member_invitations` : Membres peuvent inviter
- `allow_guest_view` : Invités peuvent voir les ressources
- `allow_member_resource_delete` : Membres peuvent supprimer leurs ressources
- etc.

### 2.12.5. Ownership : Utilisateur vs Groupe

**Deux types d'ownership :**

1. **Ownership utilisateur** : La ressource appartient à un utilisateur spécifique
    
    - `owner_id` = user.id
    - `group_id` = None
2. **Ownership groupe** : La ressource appartient au groupe
    
    - `owner_id` = group.owner_id (owner du groupe)
    - `group_id` = group.id

**Champs additionnels dans `BaseFastForgeDocument` :**

```python
Extension de BaseFastForgeDocument pour support des groupes :

# Ownership existant
- owner_id : PydanticObjectId      # Propriétaire (user ou owner du groupe)
- created_by : PydanticObjectId    # Créateur (toujours un user)

# Ownership de groupe (nouveaux champs)
- group_id : Optional[PydanticObjectId]  # Groupe propriétaire (si applicable)
- group_role_required : Optional[GroupRole]  # Rôle minimum requis dans le groupe
```

**Logique de vérification d'accès :**

```
Pour accéder à une ressource :

SI resource.group_id existe :
    # Ressource appartient à un groupe
    1. Vérifier que user est membre du groupe
    2. Vérifier le statut (ACTIVE requis)
    3. Vérifier le rôle (>= group_role_required si défini)
    4. Vérifier les permissions custom de l'utilisateur dans le groupe
    
SINON :
    # Ressource personnelle
    1. Vérifier ownership classique (resource.owner_id == user.id)
```

### 2.12.6. Intégration avec le Système de Décorateurs

**Décorateur `@crud_model` étendu avec support groupes :**

```python
Extension du décorateur pour groupes :

@crud_model(
    auth={
        "get_all": AuthLevel.USERS,
        "get_one": AuthLevel.PUBLIC,
        "create": AuthLevel.USERS,
        "update": AuthLevel.OWNER_OR_GROUP_ADMIN,  # 🆕
        "delete": AuthLevel.OWNER_OR_GROUP_ADMIN   # 🆕
    },
    group_support=True,                    # 🆕 Active support groupes
    group_role_required="member",          # 🆕 Rôle minimum pour accès
    allow_group_ownership=True             # 🆕 Ressource peut appartenir à groupe
)
class Document(BaseFastForgeDocument):
    title: str
    content: str
```

**Nouveaux niveaux d'authentification :**

| Auth Level              | Description                       |
| ----------------------- | --------------------------------- |
| `OWNER_OR_GROUP_ADMIN`  | Propriétaire OU admin du groupe   |
| `OWNER_OR_GROUP_MEMBER` | Propriétaire OU membre du groupe  |
| `GROUP_OWNER`           | Propriétaire du groupe uniquement |
| `GROUP_ADMIN`           | Admin du groupe (ou owner)        |
| `GROUP_MEMBER`          | Membre du groupe (tous rôles)     |

**Permission checker personnalisé pour groupes :**

```python
Décorateur de permission pour groupes :

@permission_checker("group_admin_or_document_owner")
async def check_group_admin_or_owner(
    user: User,
    resource: Document
) -> bool:
    # Cas 1 : Propriétaire direct
    if resource.owner_id == user.id:
        return True
    
    # Cas 2 : Document de groupe
    if resource.group_id:
        membership = await GroupMembership.find_one(
            GroupMembership.user_id == user.id,
            GroupMembership.group_id == resource.group_id,
            GroupMembership.status == MembershipStatus.ACTIVE
        )
        
        if membership and membership.role in [GroupRole.OWNER, GroupRole.ADMIN]:
            return True
    
    return False
```

### 2.12.7. Endpoints API pour les Groupes

**Gestion des groupes :**

| Méthode | Endpoint           | Description                               | Auth         |
| ------- | ------------------ | ----------------------------------------- | ------------ |
| GET     | `/api/groups`      | Liste des groupes (publics + mes groupes) | users        |
| POST    | `/api/groups`      | Créer un groupe                           | users        |
| GET     | `/api/groups/{id}` | Détails d'un groupe                       | public/users |
| PUT     | `/api/groups/{id}` | Modifier un groupe                        | owner/admin  |
| DELETE  | `/api/groups/{id}` | Supprimer un groupe                       | owner        |
| GET     | `/api/groups/my`   | Mes groupes                               | users        |

**Gestion des membres :**

| Méthode | Endpoint                             | Description               | Auth   |
| ------- | ------------------------------------ | ------------------------- | ------ |
| GET     | `/api/groups/{id}/members`           | Liste des membres         | member |
| POST    | `/api/groups/{id}/members`           | Inviter un membre         | admin  |
| GET     | `/api/groups/{id}/members/{user_id}` | Détails membership        | member |
| PUT     | `/api/groups/{id}/members/{user_id}` | Modifier rôle/permissions | admin  |
| DELETE  | `/api/groups/{id}/members/{user_id}` | Retirer un membre         | admin  |
| POST    | `/api/groups/{id}/join`              | Demander à rejoindre      | users  |
| POST    | `/api/groups/{id}/leave`             | Quitter le groupe         | member |
| POST    | `/api/groups/{id}/accept/{user_id}`  | Accepter demande          | admin  |
| POST    | `/api/groups/{id}/reject/{user_id}`  | Rejeter demande           | admin  |

**Gestion des ressources de groupe :**

| Méthode | Endpoint                            | Description          | Auth   |
| ------- | ----------------------------------- | -------------------- | ------ |
| GET     | `/api/groups/{id}/resources`        | Ressources du groupe | member |
| GET     | `/api/groups/{id}/resources/{type}` | Ressources par type  | member |

### 2.12.8. Workflows de Gestion de Groupe

**1. Création d'un groupe :**

```
1. User crée un groupe via POST /api/groups
    ↓
2. Groupe créé avec :
   - created_by = user.id
   - owner_id = user.id
    ↓
3. GroupMembership automatique créé :
   - user_id = user.id
   - group_id = group.id
   - role = OWNER
   - status = ACTIVE
    ↓
4. User devient propriétaire et premier membre du groupe
```

**2. Invitation d'un membre :**

```
1. Admin/Owner invite via POST /api/groups/{id}/members
    ↓
2. GroupMembership créé avec :
   - status = PENDING
   - invited_by = inviter.id
   - role = MEMBER (par défaut)
    ↓
3. Notification envoyée à l'invité
    ↓
4. Invité accepte via POST /api/groups/{id}/accept
    ↓
5. Status change à ACTIVE
    ↓
6. Invité devient membre actif du groupe
```

**3. Demande d'adhésion (groupe public) :**

```
1. User demande via POST /api/groups/{id}/join
    ↓
2. SI require_approval = False :
   - Membership ACTIVE créé immédiatement
    ↓
3. SI require_approval = True :
   - Membership PENDING créé
   - Notification aux admins
   - Admin accepte/rejette via endpoints dédiés
```

**4. Transfert de propriété :**

```
1. Owner actuel via PUT /api/groups/{id}/transfer
    ↓
2. Vérifications :
   - User cible est membre ACTIVE
   - User cible accepte le transfert
    ↓
3. Mise à jour :
   - group.owner_id = new_owner.id
   - Membership ancien owner : role = ADMIN
   - Membership nouveau owner : role = OWNER
    ↓
4. Audit log de la transition
```

**5. Suppression d'un groupe :**

```
1. Owner supprime via DELETE /api/groups/{id}
    ↓
2. Soft delete du groupe (is_active = False)
    ↓
3. Toutes les memberships marquées inactives
    ↓
4. Ressources du groupe :
   - Option A : Supprimées (soft delete)
   - Option B : Transférées au owner
   - Option C : Archivées
    ↓
5. Notifications à tous les membres
```

### 2.12.9. Filtrage par Groupe dans les Requêtes

**Query parameters pour filtrer par groupe :**

```
GET /api/documents?group_id={group_uuid}
GET /api/documents?my_groups=true
GET /api/documents?group_slug=engineering-team
```

**Filtrage automatique selon membership :**

Les endpoints générés automatiquement supportent le filtrage par groupe :

```python
Logique de filtrage :

SI query param "group_id" présent :
    1. Vérifier que user est membre du groupe
    2. Filtrer documents où document.group_id == group_id
    
SI query param "my_groups=true" :
    1. Récupérer tous les groupes de l'utilisateur
    2. Filtrer documents où document.group_id IN user_groups
```

### 2.12.10. Admin UI pour la Gestion des Groupes

**Interface d'administration :**

Si `admin_ui=True` pour le modèle Group, génération automatique de :

1. **Vue liste des groupes** :
    
    - Tous les groupes du système
    - Filtres : public/privé, actif/inactif
    - Tri : nombre de membres, date création
    - Actions : éditer, supprimer, voir membres
2. **Vue détail d'un groupe** :
    
    - Informations générales
    - Liste des membres avec rôles
    - Statistiques (membres, ressources, activité)
    - Actions : modifier settings, gérer membres
3. **Vue membres** :
    
    - Table avec tous les membres
    - Filtres par rôle, statut
    - Actions : changer rôle, suspendre, retirer
4. **Vue ressources** :
    
    - Liste des ressources du groupe
    - Filtrage par type
    - Statistiques d'utilisation
5. **Dashboard des groupes** :
    
    - Nombre total de groupes
    - Répartition public/privé
    - Groupes les plus actifs
    - Nouveaux groupes (dernière semaine)

### 2.12.11. Notifications et Activité

**Événements notifiables :**

| Événement                 | Notifiés               | Type               |
| ------------------------- | ---------------------- | ------------------ |
| Invitation au groupe      | Invité                 | Email + in-app     |
| Demande d'adhésion        | Admins du groupe       | In-app             |
| Acceptation/Rejet demande | Demandeur              | In-app             |
| Nouveau membre            | Tous membres           | In-app (optionnel) |
| Changement de rôle        | Membre concerné        | In-app             |
| Suppression membre        | Membre concerné        | Email              |
| Transfert propriété       | Ancien + nouveau owner | Email + in-app     |
| Modification infos groupe | Tous membres           | In-app (optionnel) |
| Suppression groupe        | Tous membres           | Email              |
| Nouvelle ressource        | Tous membres           | In-app (optionnel) |

**Settings de notification par membre :**

Chaque membre peut configurer ses préférences de notification pour chaque groupe :

- Toutes les notifications
- Mentions uniquement
- Administratives uniquement
- Désactivées

### 2.12.12. Statistiques et Métriques des Groupes

**Métriques disponibles :**

**Par groupe :**

- Nombre de membres (par rôle)
- Nombre de ressources partagées
- Activité (créations, modifications, dernière activité)
- Taux de croissance (nouveaux membres)
- Engagement (membres actifs vs inactifs)

**Globales :**

- Nombre total de groupes (actifs/inactifs)
- Répartition public/privé
- Nombre moyen de membres par groupe
- Groupes les plus actifs
- Taux de rétention

**Endpoints de statistiques :**

```
GET /api/admin/groups/stats           # Stats globales
GET /api/groups/{id}/stats             # Stats d'un groupe
GET /api/groups/{id}/activity          # Activité récente
```

### 2.12.13. Cas d'Usage Pratiques

**1. Projet d'équipe (Engineering Team) :**

```
Groupe : "Engineering Team"
- Type : Privé
- Max members : 20
- Require approval : True

Membres :
- John (OWNER) : CTO
- Alice (ADMIN) : Team Lead
- Bob, Carol, Dave (MEMBER) : Développeurs

Ressources :
- Documents techniques (group_id = engineering_team)
- Code reviews (group_id = engineering_team)
- Spécifications (group_id = engineering_team)

Permissions :
- Membres peuvent créer documents
- Seuls admins peuvent modifier specs
- Guests (stagiaires) ont accès lecture seule
```

**2. Bibliothèque partagée (Book Club) :**

```
Groupe : "Book Club"
- Type : Public
- Max members : None (illimité)
- Require approval : False (adhésion libre)

Membres :
- Sarah (OWNER)
- 50+ membres actifs

Ressources :
- Livres dans la bibliothèque (group_id = book_club)
- Emprunts gérés par groupe
- Reviews partagées

Permissions :
- Tous membres peuvent emprunter
- Tous membres peuvent ajouter des reviews
- Seuls admins peuvent ajouter des livres
```

### 2.12.14. Résumé : Système de Groupes

**Points clés :**

1. ✅ **Modèle Group complet** : Hérite de BaseFastForgeDocument
2. ✅ **Relation many-to-many** : GroupMembership avec rôles
3. ✅ **Hiérarchie de rôles** : OWNER > ADMIN > MEMBER > GUEST
4. ✅ **Ownership hybride** : Ressources personnelles ou de groupe
5. ✅ **Intégration décorateurs** : Nouveaux auth levels pour groupes
6. ✅ **Endpoints complets** : CRUD groupes + gestion membres
7. ✅ **Workflows définis** : Invitation, adhésion, transfert
8. ✅ **Admin UI** : Interface dédiée si activée
9. ✅ **Notifications** : Système complet d'événements
10. ✅ **Statistiques** : Métriques et dashboard

**Structure des fichiers :**

```
app/
├── models/
│   ├── group.py              # Modèle Group
│   └── group_membership.py   # Modèle GroupMembership
│
├── schemas/
│   ├── group.py              # DTOs Group
│   └── group_membership.py   # DTOs Membership
│
├── api/routes/
│   ├── groups.py             # Endpoints groupes
│   └── group_members.py      # Endpoints membres
│
├── services/
│   ├── group.py              # Services métier groupes
│   └── group_membership.py   # Services membership
│
└── core/
    ├── permissions.py        # Extended avec group checks
    └── exceptions/
        └── groups.py         # Exceptions groupes (GRP_XXX)
```

**Le système de groupes est entièrement intégré avec l'architecture existante (ownership, permissions, décorateurs, admin UI) !**

## 2.13. Système de Visibilité des Champs : Décorateur `@field_visibility`

### 2.13.1. Vue d'Ensemble et Philosophie

Le décorateur `@field_visibility` permet de configurer la visibilité des champs d'un modèle de manière **centralisée au niveau de la classe**, en supportant à la fois les niveaux d'authentification standards et les groupes personnalisés.

**Avantages de l'approche centralisée :**

|Aspect|Décorateurs par champ|Décorateur `@field_visibility`|
|---|---|---|
|Lisibilité|Configuration dispersée|Configuration groupée|
|Maintenabilité|Modification champ par champ|Vue d'ensemble immédiate|
|Refactoring|Risque d'oubli|Centralisation sécurisée|
|Support groupes|Non natif|Intégré|
|Override YAML|Complexe|Simple|

### 2.13.2. Syntaxe et Signature

```python
from app.core.decorators import field_visibility
from app.core.enums import AuthLevel

@field_visibility(
    public: list[str] | None = None,
    users: list[str] | None = None,
    owner: list[str] | None = None,
    admin: list[str] | None = None,
    groups: dict[str, list[str]] | None = None,
    default: AuthLevel = AuthLevel.OWNER,
    strict: bool = True,
)
class MyModel(BaseFastForgeDocument):
    ...
```

### 2.13.3. Paramètres Détaillés

|Paramètre|Type|Défaut|Description|
|---|---|---|---|
|`public`|`list[str] \| None`|`None`|Champs visibles par tous (même non authentifiés)|
|`users`|`list[str] \| None`|`None`|Champs visibles par utilisateurs authentifiés|
|`owner`|`list[str] \| None`|`None`|Champs visibles uniquement par le propriétaire|
|`admin`|`list[str] \| None`|`None`|Champs visibles uniquement par les administrateurs|
|`groups`|`dict[str, list[str]] \| None`|`None`|Mapping groupe → liste de champs|
|`default`|`AuthLevel`|`AuthLevel.OWNER`|Niveau par défaut pour champs non listés|
|`strict`|`bool`|`True`|Si `True`, valide que tous les champs listés existent|

### 2.13.4. Hiérarchie des Niveaux d'Accès

```
ADMIN (peut voir tout)
   ↑
OWNER (peut voir owner + users + public)
   ↑
USERS (peut voir users + public)
   ↑
PUBLIC (peut voir public uniquement)

GROUPS (parallèle, vérifie membership + rôle dans le groupe)
```

**Règles de résolution :**

1. Un utilisateur voit les champs de son niveau ET tous les niveaux inférieurs
2. Les champs de groupe sont additionnels (si membre du groupe)
3. Admin voit TOUT (y compris les champs de groupe)
4. Les champs non listés suivent le niveau `default`

### 2.13.5. Exemples d'Utilisation

**Exemple 1 : Blog Article (basique)**

```python
@field_visibility(
    public=["title", "slug", "content", "author_name", "published_at"],
    users=["comments_count", "likes_count", "views_count"],
    owner=["draft", "notes", "scheduled_at", "revenue_cents"],
    admin=["featured", "priority", "internal_score", "moderation_flags"],
    default=AuthLevel.OWNER,
)
@crud_model(
    table_name="articles",
    auth={
        "get_all": AuthLevel.PUBLIC,
        "get_one": AuthLevel.PUBLIC,
        "create": AuthLevel.USERS,
        "update": AuthLevel.OWNER,
        "delete": AuthLevel.OWNER,
    },
)
class Article(BaseFastForgeDocument):
    """Article de blog avec visibilité granulaire des champs."""
    
    # Champs publics
    title: str = Field(max_length=200)
    slug: str = Field(unique=True)
    content: str
    author_name: str
    published_at: datetime | None = None
    
    # Champs users (authentifiés)
    comments_count: int = 0
    likes_count: int = 0
    views_count: int = 0
    
    # Champs owner
    draft: bool = True
    notes: str | None = None
    scheduled_at: datetime | None = None
    revenue_cents: int = 0
    
    # Champs admin
    featured: bool = False
    priority: int = 0
    internal_score: float = 0.0
    moderation_flags: list[str] = []
```

**Exemple 2 : Document d'Entreprise avec Groupes (avancé)**

```python
@field_visibility(
    public=["title", "summary"],
    users=["content", "attachments_count", "last_updated"],
    owner=["draft_content", "personal_notes", "version_history"],
    admin=["confidential_level", "audit_log", "access_statistics"],
    groups={
        "engineering": ["technical_specs", "code_snippets", "api_documentation"],
        "marketing": ["seo_keywords", "campaign_tags", "target_audience"],
        "finance": ["budget_allocation", "cost_center", "roi_metrics"],
        "legal": ["compliance_notes", "legal_review_status", "redacted_sections"],
    },
    default=AuthLevel.USERS,
    strict=True,
)
@crud_model(
    table_name="documents",
    auth={
        "get_all": AuthLevel.USERS,
        "get_one": AuthLevel.USERS,
        "create": AuthLevel.USERS,
        "update": AuthLevel.OWNER_OR_GROUP_ADMIN,
        "delete": AuthLevel.ADMIN,
    },
    group_support=True,
)
class Document(BaseFastForgeDocument):
    """Document d'entreprise avec accès par département."""
    
    # Public
    title: str
    summary: str
    
    # Users
    content: str
    attachments_count: int = 0
    last_updated: datetime = Field(default_factory=lambda: datetime.now(UTC))
    
    # Owner
    draft_content: str | None = None
    personal_notes: str | None = None
    version_history: list[dict] = []
    
    # Admin
    confidential_level: str = "internal"
    audit_log: list[dict] = []
    access_statistics: dict = {}
    
    # Engineering group
    technical_specs: dict | None = None
    code_snippets: list[str] = []
    api_documentation: str | None = None
    
    # Marketing group
    seo_keywords: list[str] = []
    campaign_tags: list[str] = []
    target_audience: str | None = None
    
    # Finance group
    budget_allocation: float | None = None
    cost_center: str | None = None
    roi_metrics: dict | None = None
    
    # Legal group
    compliance_notes: str | None = None
    legal_review_status: str = "pending"
    redacted_sections: list[str] = []
```

### 2.13.6. Matrice de Visibilité

Pour l'exemple Article, voici la matrice de visibilité résultante :

|Champ|Public|Users|Owner|Admin|
|---|:-:|:-:|:-:|:-:|
|`title`|✅|✅|✅|✅|
|`content`|✅|✅|✅|✅|
|`comments_count`|❌|✅|✅|✅|
|`likes_count`|❌|✅|✅|✅|
|`draft`|❌|❌|✅|✅|
|`notes`|❌|❌|✅|✅|
|`featured`|❌|❌|❌|✅|
|`internal_score`|❌|❌|❌|✅|

### 2.13.7. Gestion des Conflits et Validation

**Mode strict (`strict=True`, par défaut) :**

Le décorateur effectue les validations suivantes au démarrage de l'application :

1. **Champ dans plusieurs niveaux :**

```python
# ❌ ERREUR : 'title' dans public ET owner
@field_visibility(
    public=["title", "content"],
    owner=["title", "draft"],  # 'title' en double !
)
```

```
FieldVisibilityConfigError: Field 'title' is defined in multiple levels: 
['public', 'owner']. Each field must be in exactly one level.
```

2. **Champ inexistant :**

```python
# ❌ ERREUR : 'nonexistent' n'existe pas dans le modèle
@field_visibility(
    public=["title", "nonexistent"],
)
```

```
FieldVisibilityConfigError: Field 'nonexistent' defined in visibility config 
does not exist in model 'Article'. Available fields: ['title', 'public_id', ...]
```

**Mode permissif (`strict=False`) :**

- Champs en double : niveau le plus permissif retenu + warning
- Champs inexistants : ignorés + warning

### 2.13.8. Champs Système (BaseFastForgeDocument)

Certains champs hérités de `BaseFastForgeDocument` ont des règles de visibilité prédéfinies :

|Champ|Visibilité|Comportement|
|---|---|---|
|`id` (internal)|**JAMAIS**|Exclu systématiquement de toute réponse API|
|`public_id`|`PUBLIC`|Toujours visible, identifiant externe|
|`created_at`|`PUBLIC`|Visible par tous par défaut|
|`updated_at`|`PUBLIC`|Visible par tous par défaut|
|`owner_id`|`OWNER`|Visible par le propriétaire et admin|
|`created_by`|`OWNER`|Visible par le propriétaire et admin|
|`is_active`|`ADMIN`|Champ de soft delete, admin uniquement|
|`deleted_at`|`ADMIN`|Métadonnée de suppression, admin uniquement|
|`deleted_by`|`ADMIN`|Métadonnée de suppression, admin uniquement|

Ces règles sont appliquées automatiquement et ne peuvent pas être overridées vers un niveau moins restrictif (sécurité).

### 2.13.9. Intégration avec la Configuration Externe (YAML)

Le décorateur peut être surchargé par la configuration externe :

```yaml
# config/models/article.yaml
models:
  Article:
    field_visibility:
      public:
        - title
        - slug
        - content
      users:
        - comments_count
        - likes_count
      owner:
        - draft
        - notes
      admin:
        - featured
        - priority
        - internal_score
      groups:
        editors:
          - editorial_notes
          - revision_history
      default: owner
      strict: true
```

**Priorité de résolution (ordre croissant) :**

1. Valeurs par défaut du framework
2. Décorateur Python `@field_visibility`
3. Configuration externe YAML/JSON
4. Variables d'environnement (pour `default` et `strict` uniquement)

### 2.13.10. Intégration avec la Génération de DTOs

Le `DTOGenerator` utilise automatiquement la configuration de visibilité pour générer des schémas de réponse filtrés :

```python
# Génération automatique de ResponseSchema selon le niveau d'accès
ArticleResponsePublic    # Contient : title, slug, content, public_id, created_at, updated_at
ArticleResponseUsers     # Contient : + comments_count, likes_count, views_count
ArticleResponseOwner     # Contient : + draft, notes, scheduled_at, revenue_cents, owner_id
ArticleResponseAdmin     # Contient : TOUS les champs
```

### 2.13.11. Stockage des Métadonnées

La configuration est stockée via une dataclass immuable :

```python
@dataclass(frozen=True)
class FieldVisibilityConfig:
    """Configuration de visibilité des champs d'un modèle."""
    
    public: frozenset[str] = frozenset()
    users: frozenset[str] = frozenset()
    owner: frozenset[str] = frozenset()
    admin: frozenset[str] = frozenset()
    groups: dict[str, frozenset[str]] = field(default_factory=dict)
    default: AuthLevel = AuthLevel.OWNER
    strict: bool = True
```

Le décorateur enregistre cette configuration dans le `ModelRegistry` et sur la classe elle-même via l'attribut `_field_visibility_config`.

### 2.13.12. Algorithme de Résolution des Champs Visibles

```python
def get_visible_fields(
    model: type[BaseFastForgeDocument],
    user: User | None,
    resource: BaseFastForgeDocument,
) -> set[str]:
    """
    Détermine les champs visibles pour un utilisateur donné.
    
    Algorithme :
    1. Toujours inclure les champs PUBLIC
    2. Si user authentifié → ajouter champs USERS
    3. Si user est owner → ajouter champs OWNER
    4. Si user est admin → ajouter champs ADMIN + tous les champs de groupes
    5. Si user membre d'un groupe et ressource appartient au groupe 
       → ajouter champs du groupe
    6. Champs non listés → appliquer niveau DEFAULT
    """
```

### 2.13.13. Résumé des Décisions de Conception

|Aspect|Décision|
|---|---|
|**Syntaxe**|Un seul décorateur `@field_visibility()` avec paramètres nommés|
|**Niveaux standards**|`public`, `users`, `owner`, `admin`|
|**Support groupes**|Dictionnaire `groups` avec mapping nom → champs|
|**Champs non listés**|Suivent le niveau `default` (configurable, défaut `OWNER`)|
|**Conflits**|Erreur si `strict=True`, warning + niveau permissif si `False`|
|**Validation**|Au startup de l'application si `strict=True`|
|**Héritage niveaux**|Admin > Owner > Users > Public (cumulatif)|
|**Groupes**|Additionnels aux niveaux, basés sur membership|
|**Override YAML**|Supporté avec priorité supérieure au décorateur|
|**Champs système**|Règles prédéfinies non overridables (sécurité)|

## Recommandation pour la Roadmap

### Position recommandée : **Remplacer EPIC-2.2 (Sprint 7)**

Le décorateur `@field_visibility` est une **refonte et amélioration** des décorateurs de champs prévus dans EPIC-2.2. Je recommande de :

1. **Remplacer EPIC-2.2** par le nouveau système
2. **Supprimer** les tâches sur `@public_field`, `@owner_only`, `@admin_only`, `@field_permission` individuels
3. **Ajouter** les nouvelles tâches pour `@field_visibility`

## 3. Exigences Fonctionnelles

[Le reste du cahier des charges continue avec les sections existantes...]

#### 3.1.1. Authentification

- **Inscription** : Endpoint `/auth/register` avec validation email unique
- **Connexion** : Endpoint `/auth/login` avec génération JWT (access + refresh token)
- **Déconnexion** : Endpoint `/auth/logout` avec révocation token et blacklist
- **Rafraîchissement** : Endpoint `/auth/refresh` pour renouveler l'access token
- **Récupération mot de passe** : Mécanisme de reset par email avec token temporaire

**Sécurité :**

- Tokens JWT avec expiration configurable
- Blacklist Redis pour tokens révoqués
- Rate limiting sur endpoints sensibles (login, register)
- Validation forte des mots de passe (longueur, complexité)

#### 3.1.2. Gestion des Profils

- CRUD complet sur les profils utilisateurs
- Upload et gestion d'avatars (stockage local + fallback généré)
- Avatars de fallback : Génération automatique avec initiales + couleur préférée
- Validation des données (email unique, format, etc.)
- Historique des modifications de profil (audit)

#### 3.1.3. Système de Rôles

**Rôles prédéfinis :**

- `user` : Utilisateur standard
- `admin` : Administrateur avec accès étendu
- `super-admin` : Super-administrateur avec tous les droits

**Permissions granulaires :**

- Attribution par ressource et opération
- Héritage de permissions (hiérarchie)
- Permissions personnalisables par projet

**Middleware d'autorisation :**

- Vérification automatique des droits sur chaque endpoint
- Gestion des erreurs 403 Forbidden
- Logs d'audit des tentatives d'accès non autorisées

### 3.2. CRUD Dynamique avec Décorateurs

#### 3.2.1. Configuration des Endpoints par Modèle

Chaque modèle dispose d'une configuration déclarative permettant de définir :

**Endpoints disponibles :**

- Activation/désactivation sélective des opérations (GET, POST, PUT, DELETE)
- Configuration individuelle par opération

**Authentification par opération :**

- Niveau d'authentification spécifique pour chaque endpoint
- Support de fonctions de vérification personnalisées

**Filtres d'accès :**

- Règles personnalisées pour l'accès aux enregistrements
- Filtres basés sur l'ownership, équipe, département, etc.

**Rate limiting :**

- Limitation du nombre de requêtes par endpoint
- Configuration par opération et par rôle

#### 3.2.2. Système d'Authentification Multi-niveaux

**Niveaux d'authentification disponibles :**

1. **`public`** : Accès libre sans authentification
    
    - Aucun token requis
    - Usage : Pages publiques, articles de blog
2. **`users`** : Accès réservé aux utilisateurs connectés
    
    - Token JWT valide requis
    - Usage : Création de contenu, consultation de données privées
3. **`user` (owner)** : Accès limité à l'utilisateur propriétaire
    
    - Token JWT + vérification `owner_id`
    - Usage : Modification de son propre profil, documents personnels
4. **`custom`** : Fonction personnalisée de vérification d'accès
    
    - Token JWT + fonction de vérification spécifique
    - Usage : Logiques métier complexes (équipe, hiérarchie, etc.)

#### 3.2.3. Contrôle d'Accès Granulaire

**Ownership (Propriété) :**

- Chaque enregistrement a un champ `owner_id` référençant le propriétaire
- Attribution automatique lors de la création (utilisateur connecté)
- Vérification automatique lors des opérations UPDATE/DELETE

**Permissions personnalisées :**

- Fonctions de vérification d'accès spécifiques enregistrables via décorateurs
- Support de logiques complexes : équipe, département, hiérarchie, etc.
- Composition de permissions (ET, OU, NON)

**Héritage de permissions :**

- Système de délégation d'accès (manager peut accéder aux données de son équipe)
- Permissions transitives (accès via relations)

**Audit des accès :**

- Traçabilité complète des consultations et modifications
- Logs structurés avec métadonnées (user, IP, timestamp, opération)

#### 3.2.4. Génération Automatique d'API

**Opérations supportées :**

- `GET /api/{model}` : Liste avec pagination
- `GET /api/{model}/{id}` : Détail d'un enregistrement
- `POST /api/{model}` : Création
- `PUT /api/{model}/{id}` : Modification complète
- `PATCH /api/{model}/{id}` : Modification partielle
- `DELETE /api/{model}/{id}` : Suppression

**Fonctionnalités automatiques :**

- **Pagination** : Configurable avec limite par défaut et maximum
- **Filtrage** : Paramètres de requête dynamiques selon les champs du modèle
- **Tri** : Ordre croissant/décroissant sur n'importe quel champ
- **Recherche** : Full-text search si modèle marqué `searchable`
- **Inclusion/Exclusion de champs** : Paramètres `fields` et `exclude`

#### 3.2.5. Validation et Sérialisation

**Validation automatique :**

- Via schémas Pydantic générés automatiquement
- Validation des types, contraintes, formats
- Messages d'erreur clairs et localisables

**Sérialisation sécurisée :**

- Exclusion automatique des champs sensibles selon niveau d'accès
- Champs `owner_only` masqués si non propriétaire
- Champs `admin_only` masqués si non admin
- Gestion des relations avec chargement lazy/eager configurable

**Gestion des relations :**

- Support des références entre modèles
- Permissions en cascade (accès à B si accès à A)
- Prévention des fuites de données via relations

### 3.3. Dashboard Administrateur

#### 3.3.1. Génération Conditionnelle

L'admin UI est généré automatiquement uniquement pour les modèles ayant activé cette fonctionnalité via :

- Décorateur : `admin_ui=True`
- Config externe : `admin_ui: true`

**Contrôle global :** Variable d'environnement `ADMIN_UI_GLOBAL` pour activer/désactiver complètement le dashboard.

#### 3.3.2. Métriques et Statistiques

**Endpoints de statistiques :**

- `/admin/stats` : Vue d'ensemble globale
- `/admin/stats/{model}` : Statistiques par modèle

**Données collectées :**

- Comptage d'entités par modèle
- Statistiques d'utilisation (connexions, créations, modifications)
- Monitoring des performances API (temps de réponse, taux d'erreur)
- Métriques de permissions (tentatives d'accès refusées)

**Gestion des utilisateurs autorisés :** Configuration des rôles ayant accès aux statistiques (par défaut : admin et super-admin).

#### 3.3.3. Gestion des Données

**Opérations en masse :**

- Import/Export (CSV, JSON, Excel)
- Modifications groupées
- Suppression en masse avec confirmation

**Recherche avancée :**

- Recherche multi-critères
- Filtres combinables
- Sauvegarde de filtres fréquents

**Historique et audit :**

- Visualisation de l'historique des modifications
- Filtrage par utilisateur, date, action
- Export des logs d'audit

### 3.4. Gestion des Fichiers

#### 3.4.1. Upload d'Images

**Support de stockage :**

- Stockage local (filesystem)
- Possibilité d'extension vers cloud (S3, etc.)

**Traitement automatique :**

- Redimensionnement automatique (thumbnails, formats multiples)
- Optimisation des images (compression, format WebP)
- Génération de métadonnées (dimensions, taille, type)

**Avatars de fallback :**

- Génération automatique avec initiales de l'utilisateur
- Couleur de fond basée sur la couleur préférée de l'utilisateur
- Plusieurs styles disponibles (cercle, carré, etc.)

#### 3.4.2. Sécurité des Fichiers

**Validation stricte :**

- Vérification des types MIME (pas seulement extension)
- Limitation de taille configurable par type de fichier
- Validation du contenu (détection de fichiers malicieux)

**Scanning antivirus :**

- Intégration optionnelle d'antivirus (ClamAV)
- Quarantaine des fichiers suspects
- Logs d'alerte

**Protection des accès :**

- URLs signées avec expiration pour fichiers sensibles
- Vérification des permissions avant téléchargement
- Rate limiting sur uploads



## 4. Exigences Non-Fonctionnelles

### 4.1. Performance

**Objectifs de performance :**

- **Temps de réponse** : < 200ms pour 95% des requêtes simples
- **Débit** : Support de 1000+ requêtes/seconde (objectif long terme)
- **Scalabilité** : Architecture permettant scaling horizontal

**Optimisations mises en place :**

- **Index MongoDB** : Index automatiques sur champs fréquemment interrogés
- **Pagination efficace** : Cursor-based pagination pour gros volumes
- **Caching** : Redis pour cache de sessions, rate limiting, données fréquentes
- **Async/Await** : Opérations asynchrones partout pour non-blocage
- **Connection pooling** : Pool de connexions MongoDB optimisé

**Monitoring des performances :**

- Métriques temps réel (temps de réponse par endpoint)
- Détection des endpoints lents
- Alertes sur dégradation de performance

### 4.2. Sécurité

#### 4.2.1. Authentification et Autorisation

**JWT sécurisé :**

- Rotation automatique des tokens
- Expiration configurable (access: 30min, refresh: 7 jours par défaut)
- Algorithme RSA256 pour signature

**Blacklist des tokens :**

- Stockage Redis des tokens révoqués
- Vérification à chaque requête
- Nettoyage automatique des tokens expirés

**Protection brute force :**

- Rate limiting agressif sur endpoints sensibles
- Compte bloqué après X tentatives échouées
- Captcha après plusieurs échecs

**Validation des entrées :**

- Validation stricte via Pydantic
- Sanitization des données utilisateur
- Protection contre injections (NoSQL, XSS, etc.)

#### 4.2.2. Protection des Données

**Chiffrement :**

- Mots de passe via bcrypt (coût configurable)
- Données sensibles chiffrées au repos (optionnel)
- HTTPS obligatoire en production

**Exposition des IDs :**

- Utilisation exclusive de `public_id` (UUID) en API
- `internal_id` (ObjectId) jamais exposé
- Prévention de l'énumération d'enregistrements

**Logs d'audit :**

- Traçabilité complète des actions sensibles
- Stockage sécurisé et immuable
- Rotation et archivage automatiques

**Protection CORS :**

- Configuration stricte des origines autorisées
- Headers CORS configurables par environnement

#### 4.2.3. Sécurité du Système de Configuration

**Validation des configurations :**

- Vérification de cohérence des configs externes
- Détection d'auth levels incohérents
- Alerte sur fonctions personnalisées manquantes

**Sandbox des fonctions custom :**

- Isolation des fonctions de permissions personnalisées
- Limitation des opérations autorisées
- Timeout sur exécution

**Audit des changements de config :**

- Log de tous les changements de configuration
- Historique avec rollback possible
- Notification des changements critiques

### 4.3. Fiabilité

**Disponibilité :**

- Objectif : 99.9% en production
- Stratégie de déploiement sans downtime (blue-green)
- Health checks intégrés

**Tests automatisés :**

- Couverture de code > 80%
- Tests unitaires, intégration, end-to-end
- Tests de charge et performance

**Gestion d'erreurs :**

- Codes de retour HTTP standardisés
- Messages d'erreur clairs et actionnables
- Pas de leak d'informations techniques en production

**Monitoring et alerting :**

- Health checks (`/health`, `/ready`)
- Métriques Prometheus exportées
- Alertes automatiques (Sentry, PagerDuty, etc.)

### 4.4. Maintenabilité

**Code quality :**

- Documentation inline (docstrings)
- Type hints partout
- Respect des principes SOLID

**Architecture modulaire :**

- Séparation claire des responsabilités
- Couplage faible, cohésion forte
- Réutilisabilité maximale

**Logging structuré :**

- Logs au format JSON
- Niveaux de log appropriés (DEBUG, INFO, WARNING, ERROR)
- Contexte riche (trace ID, user ID, etc.)
- Centralisation via ELK Stack ou équivalent

**Documentation :**

- README complet avec quickstart
- Documentation technique détaillée
- Exemples d'utilisation nombreux
- Changelog maintenu à jour



## 5. Structure du Projet

### 5.1. Arborescence Détaillée

```
myapi/
├── app/
│   ├── main.py                          # Point d'entrée FastAPI avec startup events
│   │
│   ├── config/
│   │   ├── settings.py                  # Configuration par environnement
│   │   ├── database.py                  # Configuration MongoDB/Beanie
│   │   └── external_loader.py           # Chargeur de configs externes (YAML/JSON)
│   │
│   ├── core/
│   │   ├── decorators/                  # 🎯 Hub central des décorateurs
│   │   │   ├── __init__.py
│   │   │   ├── model.py                 # @crud_model, @searchable
│   │   │   ├── field.py                 # @public_field, @owner_only, @admin_only
│   │   │   ├── endpoint.py              # @auto_crud, @rate_limit
│   │   │   ├── permission.py            # @permission_checker, @require_role
│   │   │   └── validation.py            # @validate_unique, @custom_validator
│   │   │
│   │   ├── registry.py                  # Registre global des modèles décorés
│   │   ├── generator.py                 # Générateur d'endpoints/DTOs à partir du registre
│   │   ├── resolver.py                  # Résolveur de configuration par priorité
│   │   ├── security.py                  # JWT, hashing, authentification
│   │   ├── permissions.py               # Système de permissions avancé
│   │   ├── exceptions.py                # Exceptions personnalisées
│   │   ├── deps.py                      # Dépendances FastAPI
│   │   └── logging.py                   # Configuration des logs structurés
│   │
│   ├── db/
│   │   ├── base.py                      # BaseDocument Beanie avec ownership
│   │   ├── session.py                   # Gestion des sessions DB
│   │   └── mixins.py                    # Mixins réutilisables (Timestamp, Ownership, etc.)
│   │
│   ├── models/
│   │   ├── base.py                      # Modèle de base avec support décorateurs
│   │   ├── user.py                      # Modèle utilisateur (exemple)
│   │   ├── article.py                   # Modèle article (exemple)
│   │   └── ...                          # Autres modèles métier
│   │
│   ├── schemas/
│   │   ├── generator.py                 # 🎯 Génération auto des DTOs depuis décorateurs
│   │   ├── base.py                      # Schémas de base
│   │   ├── user.py                      # Schémas utilisateur
│   │   └── common.py                    # Schémas communs (pagination, etc.)
│   │
│   ├── api/
│   │   ├── deps.py                      # Dépendances API (get_current_user, etc.)
│   │   ├── generator.py                 # 🎯 Génération auto des routes CRUD
│   │   └── routes/
│   │       ├── auth.py                  # Endpoints authentification
│   │       ├── users.py                 # Endpoints utilisateurs
│   │       ├── admin.py                 # Dashboard admin (API)
│   │       ├── files.py                 # Gestion fichiers
│   │       └── __generated__/           # Routes auto-générées (à gitignore)
│   │
│   ├── services/
│   │   ├── auth.py                      # Services authentification
│   │   ├── user.py                      # Services utilisateur
│   │   ├── permissions.py               # Services de permissions
│   │   ├── ownership.py                 # Services de propriété
│   │   ├── file.py                      # Services fichiers
│   │   └── email.py                     # Services email
│   │
│   ├── utils/
│   │   ├── validators.py                # Validateurs personnalisés
│   │   ├── formatters.py                # Formatage des données
│   │   └── helpers.py                   # Fonctions utilitaires
│   │
│   └── templates/                       # 🎯 Templates Jinja2 pour frontend
│       ├── base.html                    # Template de base
│       ├── components/                  # Composants réutilisables
│       │   ├── navbar.html
│       │   ├── table.html               # Table CRUD générique
│       │   └── form.html                # Formulaire générique
│       ├── admin/                       # Templates admin UI
│       │   ├── dashboard.html
│       │   ├── list.html
│       │   ├── form.html
│       │   └── detail.html
│       └── pages/                       # Pages publiques
│
├── config/                              # 🎯 Configuration externe
│   ├── models.yaml                      # Config globale (optionnel)
│   ├── models/                          # Configs par modèle
│   │   ├── article.yaml
│   │   ├── user.yaml
│   │   └── ...
│   └── environments/                    # Configs par environnement
│       ├── development.yaml
│       ├── staging.yaml
│       └── production.yaml
│
├── setup/                               # Scripts d'installation et setup
│   ├── __init__.py
│   ├── install.py                       # Script d'installation automatique
│   ├── database_setup.py                # Initialisation base de données
│   ├── admin_setup.py                   # Création admin par défaut
│   ├── migration.py                     # Scripts de migration DB
│   ├── sample_data.py                   # Données d'exemple pour tests
│   └── templates/                       # Templates de configuration
│       ├── basic_blog.yaml              # Config blog simple
│       ├── library.yaml                 # Config bibliothèque
│       └── company_website.yaml         # Config site entreprise
│
├── tests/                               # Tests automatisés
│   ├── unit/                            # Tests unitaires
│   ├── integration/                     # Tests d'intégration
│   ├── e2e/                             # Tests end-to-end
│   └── fixtures/                        # Fixtures réutilisables
│
├── docs/                                # Documentation
│   ├── architecture/                    # Documentation architecture
│   ├── api/                             # Documentation API
│   ├── guides/                          # Guides utilisateur
│   └── examples/                        # Exemples d'utilisation
│
├── scripts/                             # Scripts utilitaires
│   ├── dev_server.py                    # Serveur dev avec hot reload
│   └── generate_docs.py                 # Génération de documentation
│
├── docker/                              # Configuration Docker
│   ├── Dockerfile
│   ├── docker-compose.yml
│   └── docker-compose.dev.yml
│
├── static/                              # Fichiers statiques (CSS, JS, images)
│   ├── css/
│   ├── js/
│   └── images/
│
├── .env.example                         # Exemple de variables d'environnement
├── .gitignore
├── requirements.txt                     # Dépendances Python
├── pyproject.toml                       # Configuration projet (Black, Ruff, etc.)
└── README.md                            # Documentation principale
```

### 5.2. Explications des Dossiers Clés

**`core/decorators/`** : Hub central de tous les décorateurs. C'est ici que la magie opère pour transformer des déclarations simples en API complète.

**`core/registry.py`** : Registre maintenant la liste de tous les modèles décorés et leur configuration. Consulté lors de la génération automatique.

**`core/generator.py`** : Moteur de génération automatique. Parcourt le registre et génère DTOs, routes, documentation.

**`core/resolver.py`** : Résolveur de configuration selon la priorité (décorateur < config externe < env vars < runtime).

**`schemas/generator.py`** : Génère automatiquement les schémas Pydantic (Create, Update, Response) à partir des modèles décorés.

**`api/generator.py`** : Génère automatiquement les routes CRUD complètes pour chaque modèle configuré.

**`api/routes/__generated__/`** : Contient les routes auto-générées. Dossier à ajouter au `.gitignore` car son contenu est volatile.

**`config/models/`** : Configurations externes par modèle. Permet de surcharger les décorateurs sans modifier le code.

**`setup/templates/`** : Templates de configuration prêts à l'emploi pour cas d'usage courants (blog, bibliothèque, etc.).

**`templates/`** : Templates Jinja2 pour le frontend. Utilisent TailwindCSS + Alpine.js pour interactivité.



## 6. Spécifications Détaillées

### 6.1. Endpoints Principaux

#### 6.1.1. Authentification

|Méthode|Endpoint|Description|Auth Requise|
|||||
|POST|`/auth/register`|Inscription nouvel utilisateur|Non|
|POST|`/auth/login`|Connexion avec génération JWT|Non|
|POST|`/auth/logout`|Déconnexion avec révocation token|Oui|
|POST|`/auth/refresh`|Renouvellement access token|Oui (refresh token)|
|POST|`/auth/forgot-password`|Demande reset mot de passe|Non|
|POST|`/auth/reset-password`|Reset mot de passe avec token|Non|

#### 6.1.2. Utilisateurs

|Méthode|Endpoint|Description|Auth Requise|
|||||
|GET|`/users/me`|Profil utilisateur connecté|Oui|
|PUT|`/users/me`|Modification profil|Oui|
|PATCH|`/users/me`|Modification partielle profil|Oui|
|POST|`/users/me/avatar`|Upload avatar|Oui|
|DELETE|`/users/me/avatar`|Suppression avatar|Oui|
|GET|`/users/{public_id}`|Profil utilisateur public|Variable|

#### 6.1.3. Administration

|Méthode|Endpoint|Description|Auth Requise|
|||||
|GET|`/admin/dashboard`|Dashboard principal (HTML)|Admin|
|GET|`/admin/stats`|Statistiques générales|Admin|
|GET|`/admin/stats/{model}`|Stats par modèle|Admin|
|GET|`/admin/{model}`|Liste admin d'un modèle (HTML)|Admin|
|GET|`/admin/{model}/create`|Formulaire création (HTML)|Admin|
|GET|`/admin/{model}/{id}`|Détail enregistrement (HTML)|Admin|
|GET|`/admin/users`|Liste utilisateurs|Admin|
|PUT|`/admin/users/{id}/role`|Modification rôle|Admin|
|GET|`/admin/logs`|Logs d'audit|Super-admin|

#### 6.1.4. CRUD Dynamique (Généré Automatiquement)

Pour chaque modèle configuré, les endpoints suivants sont générés :

|Méthode|Endpoint|Description|Auth|
|||||
|GET|`/api/{model}`|Liste paginée|Configurable|
|POST|`/api/{model}`|Création|Configurable|
|GET|`/api/{model}/{id}`|Détail|Configurable|
|PUT|`/api/{model}/{id}`|Modification complète|Configurable|
|PATCH|`/api/{model}/{id}`|Modification partielle|Configurable|
|DELETE|`/api/{model}/{id}`|Suppression|Configurable|

**Paramètres de requête standardisés :**

- **Pagination** : `?page=1&limit=20`
- **Tri** : `?sort=-created_at` (- pour desc, + pour asc)
- **Filtres** : `?field=value&other_field=other_value`
- **Recherche** : `?search=keywords` (si modèle searchable)
- **Champs** : `?fields=id,title,author` ou `?exclude=internal_field`

### 6.2. Système de Permissions - Matrice Complète

#### 6.2.1. Niveaux d'Authentification

|Niveau|Description|Vérification|Cas d'Usage|
|||||
|`public`|Accès libre|Aucune|Articles publics, pages de contenu|
|`users`|Utilisateurs connectés|Token JWT valide|Création de contenu, profils|
|`user` (owner)|Propriétaire uniquement|JWT + ownership check|Modification profil, documents personnels|
|`custom`|Fonction personnalisée|JWT + fonction custom|Équipe, département, hiérarchie|

#### 6.2.2. Matrice des Permissions par Cas d'Usage

**Blog Public :**

|Ressource|Public|Users|Owner|Admin|
||||||
|Article|R|R, C|R, U, D (own)|R, U, D (all)|
|Commentaire|R|R, C|R, U, D (own)|R, U, D (all)|
|Catégorie|R|R|R|R, C, U, D|

**Bibliothèque Partagée :**

|Ressource|Public|Users|Owner|Admin|
||||||
|Livre|-|R, C|R, U, D (own)|R, U, D (all)|
|Emprunt|-|R, C (own)|R, U (own)|R, U, D (all)|
|Collection|-|R, C|R, U, D (own)|R, U, D (all)|

**Documents Entreprise (Custom) :**

|Ressource|Public|Users|Team Member|Manager|Admin|
|||||||
|Document|-|-|R, C (team)|R, U (team)|R, U, D (all)|
|Projet|-|-|R, C (team)|R, U, D (team)|R, U, D (all)|

_Légende : R=Read, C=Create, U=Update, D=Delete_

#### 6.2.3. Configuration des Champs Sensibles

**Catégories de champs :**

- **`public_fields`** : Visibles par tous (même non authentifiés)
- **`owner_only_fields`** : Visibles uniquement par le propriétaire
- **`admin_only_fields`** : Visibles uniquement par les administrateurs
- **Autres champs** : Visibles par utilisateurs authentifiés

**Exemple Article :**

```
Champs publics : title, slug, content, author, published_at
Champs owner_only : draft, notes, scheduled_at
Champs admin_only : featured, priority, internal_notes
```

### 6.3. Configuration Externe - Exemples Détaillés

#### 6.3.1. Configuration Blog Simple

**Objectif :** Blog public avec articles accessibles à tous, création par utilisateurs connectés.

```yaml
# config/models/article.yaml
models:
  Article:
    table_name: "articles"
    description: "Articles de blog publics"
    
    endpoints:
      get_all:
        enabled: true
        auth_level: "public"
      get_one:
        enabled: true
        auth_level: "public"
      create:
        enabled: true
        auth_level: "users"
        rate_limit: "10/hour"
      update:
        enabled: true
        auth_level: "owner"
      delete:
        enabled: true
        auth_level: "owner"
    
    ownership:
      owner_field: "owner_id"
      allow_ownership_transfer: false
    
    permissions:
      public_fields: ["title", "slug", "content", "author", "published_at"]
      owner_only_fields: ["draft", "notes"]
      admin_only_fields: ["featured", "priority"]
    
    display:
      default_sort: "-published_at"
      default_limit: 20
      max_limit: 100
    
    search:
      enabled: true
      fields: ["title", "content", "tags"]
      weights:
        title: 3
        content: 1
        tags: 2
    
    admin_ui: false
```

#### 6.3.2. Configuration Bibliothèque Partagée

**Objectif :** Système de gestion de bibliothèque avec prêts et collections.

```yaml
# config/models/book.yaml
models:
  Book:
    table_name: "books"
    
    endpoints:
      get_all:
        enabled: true
        auth_level: "users"
      get_one:
        enabled: true
        auth_level: "users"
      create:
        enabled: true
        auth_level: "users"
        rate_limit: "20/hour"
      update:
        enabled: true
        auth_level: "owner"
      delete:
        enabled: true
        auth_level: "owner"
    
    permissions:
      public_fields: ["title", "author", "isbn", "cover"]
      owner_only_fields: ["notes", "rating", "reading_status"]
    
    search:
      enabled: true
      fields: ["title", "author", "isbn", "description"]
    
    admin_ui: true

  Loan:
    table_name: "loans"
    
    endpoints:
      get_all:
        enabled: true
        auth_level: "custom"
        custom_auth_func: "can_view_team_loans"
      create:
        enabled: true
        auth_level: "users"
        rate_limit: "5/day"
      update:
        enabled: true
        auth_level: "custom"
        custom_auth_func: "can_manage_loan"
      delete:
        enabled: false
    
    permissions:
      owner_only_fields: ["notes", "late_fees"]
      admin_only_fields: ["overdue", "penalty"]
    
    admin_ui: true
```

#### 6.3.3. Configuration Site Entreprise avec Hiérarchie

**Objectif :** Documents d'entreprise avec accès par équipe et hiérarchie managériale.

```yaml
# config/models/document.yaml
models:
  Document:
    table_name: "documents"
    
    endpoints:
      get_all:
        enabled: true
        auth_level: "custom"
        custom_auth_func: "check_team_or_manager_access"
      get_one:
        enabled: true
        auth_level: "custom"
        custom_auth_func: "check_team_or_manager_access"
      create:
        enabled: true
        auth_level: "users"
        rate_limit: "50/hour"
      update:
        enabled: true
        auth_level: "custom"
        custom_auth_func: "check_manager_or_owner"
      delete:
        enabled: true
        auth_level: "custom"
        custom_auth_func: "check_manager_only"
    
    ownership:
      owner_field: "owner_id"
      allow_ownership_transfer: true
      inheritance_rules:
        team_access: true
        manager_access: true
    
    permissions:
      owner_only_fields: ["draft", "personal_notes"]
      admin_only_fields: ["confidential_level", "audit_log"]
    
    display:
      default_sort: "-updated_at"
      default_limit: 50
    
    admin_ui: true
    
  Project:
    table_name: "projects"
    
    endpoints:
      get_all:
        enabled: true
        auth_level: "custom"
        custom_auth_func: "check_team_member"
      create:
        enabled: true
        auth_level: "custom"
        custom_auth_func: "check_manager"
      update:
        enabled: true
        auth_level: "custom"
        custom_auth_func: "check_manager_or_owner"
      delete:
        enabled: true
        auth_level: "custom"
        custom_auth_func: "check_manager_only"
    
    permissions:
      public_fields: ["name", "description", "status"]
      owner_only_fields: []
      admin_only_fields: ["budget", "cost_center", "roi"]
    
    admin_ui: true
```

### 6.4. Variables d'Environnement

```bash
# Base de données
MONGODB_URL=mongodb://localhost:27017/myapi
MONGODB_DB_NAME=myapi
REDIS_URL=redis://localhost:6379/0

# Environnement
ENVIRONMENT=development  # development, staging, production

# Sécurité JWT
JWT_SECRET_KEY=your-super-secret-key-change-me
JWT_ALGORITHM=HS256
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=30
JWT_REFRESH_TOKEN_EXPIRE_DAYS=7

# Configuration CRUD dynamique
ENABLE_DYNAMIC_CRUD=true
ENABLE_EXTERNAL_CONFIG=true
CONFIG_DIR=config/models
DEFAULT_AUTH_LEVEL=users
ENABLE_OWNERSHIP_CHECK=true
DEFAULT_PAGINATION_LIMIT=20
MAX_PAGINATION_LIMIT=100

# Hot reload (development only)
ENABLE_HOT_RELOAD=true

# Admin UI
ADMIN_UI_GLOBAL=false  # Global override (false = selon config par modèle)
ADMIN_UI_PREFIX=/admin

# Rate limiting
ENABLE_RATE_LIMITING=true
DEFAULT_RATE_LIMIT=100/hour
AUTH_RATE_LIMIT=5/minute

# Upload fichiers
UPLOAD_DIR=uploads
MAX_FILE_SIZE=5242880  # 5MB
ALLOWED_EXTENSIONS=jpg,jpeg,png,gif,webp
ENABLE_IMAGE_OPTIMIZATION=true
GENERATE_THUMBNAILS=true

# Email
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=your-email@example.com
SMTP_PASSWORD=your-password
EMAIL_FROM=noreply@example.com
EMAIL_FROM_NAME=MyAPI

# Monitoring et Logs
LOG_LEVEL=INFO  # DEBUG, INFO, WARNING, ERROR, CRITICAL
LOG_FORMAT=json  # json ou text
ENABLE_SENTRY=false
SENTRY_DSN=your-sentry-dsn

# CORS
CORS_ORIGINS=http://localhost:3000,http://localhost:8000
CORS_ALLOW_CREDENTIALS=true

# Frontend
TEMPLATES_AUTO_RELOAD=true  # Development only
```



## 7. Tests et Qualité

### 7.1. Stratégie de Tests

#### 7.1.1. Types de Tests

**Tests unitaires :**

- Logique métier pure
- Services isolés
- Parsing et validation des configurations
- Fonctions de permissions personnalisées
- Mixins individuels

**Tests d'intégration :**

- Endpoints API complets
- Interaction avec MongoDB
- Système de permissions en conditions réelles
- Workflow authentification complet

**Tests de génération :**

- Génération automatique de DTOs
- Génération automatique de routes
- Résolution de configuration par priorité
- Parsing de configs externes (YAML/JSON)

**Tests de sécurité :**

- Authentification (JWT, blacklist)
- Autorisation (niveaux d'auth, ownership)
- Validation des entrées
- Protection contre attaques courantes (injection, XSS, etc.)

**Tests de configuration :**

- Validation de tous les formats supportés
- Détection d'incohérences
- Override et priorités
- Hot reload en développement

**Tests de performance :**

- Temps de réponse endpoints
- Charge de génération automatique (startup)
- Performance MongoDB avec index

#### 7.1.2. Couverture Minimale

- **Code coverage global** : > 80%
- **Code critique** : 100% (authentification, sécurité, ownership, génération)
- **Configurations** : Validation de tous les formats et templates
- **Admin UI** : Tests end-to-end des workflows principaux

### 7.2. Outils de Qualité

**Linting et Formatage :**

- **Ruff** : Linting rapide et moderne
- **Black** : Formatage automatique du code
- **isort** : Tri des imports

**Type Checking :**

- **mypy** : Vérification statique des types
- Configuration stricte avec type hints obligatoires

**Tests :**

- **pytest** : Framework de tests
- **pytest-cov** : Couverture de code
- **pytest-asyncio** : Support async/await
- **httpx** : Client HTTP pour tests API
- **mongomock** : Mock MongoDB pour tests unitaires

**CI/CD :**

- **GitHub Actions** : Pipeline automatisé
    - Tests sur chaque PR
    - Linting et formatage
    - Build Docker
    - Déploiement automatique (staging/production)

**Analyse Statique :**

- **SonarQube** : Qualité de code, vulnérabilités, code smells
- **Bandit** : Détection de vulnérabilités de sécurité

**Monitoring :**

- **Sentry** : Tracking des erreurs en production
- **Prometheus** : Métriques et monitoring
- **Grafana** : Visualisation des métriques



## 8. Déploiement et Production

### 8.1. Containerisation

#### 8.1.1. Docker

**Image multi-stage :**

- Stage 1 : Builder avec dépendances de développement
- Stage 2 : Runtime optimisé avec uniquement les dépendances de production
- Réduction de la taille de l'image finale

**Health checks intégrés :**

- Endpoint `/health` vérifiant MongoDB, Redis, services critiques
- Endpoint `/ready` vérifiant que l'app est prête à servir du trafic
- Timeout et retry configurables

**Variables d'environnement :**

- Gestion sécurisée via Docker secrets ou env files
- Aucune valeur sensible hardcodée dans l'image

**Support des configs externes :**

- Montage de volumes pour `config/` permettant mise à jour sans rebuild
- Rechargement des configs sans restart (en dev)

#### 8.1.2. Orchestration

**Support Kubernetes :**

- Helm charts fournis pour déploiement simplifié
- Configuration pour différents environnements (dev, staging, prod)
- Support des secrets Kubernetes
- HorizontalPodAutoscaler pour auto-scaling

**Auto-scaling :**

- Scaling horizontal basé sur CPU/Mémoire
- Scaling basé sur métriques custom (requêtes/sec, temps de réponse)

**Volumes persistants :**

- Configuration des PersistentVolumeClaims pour configs externes
- Uploads d'images sur volumes persistants ou S3

### 8.2. Monitoring et Observabilité

#### 8.2.1. Métriques

**Métriques applicatives :**

- Temps de réponse par endpoint (P50, P95, P99)
- Taux d'erreur par endpoint et par code HTTP
- Nombre de requêtes/seconde
- Endpoints les plus lents
- Métriques de génération (temps de startup, nombre d'endpoints générés)

**Métriques de permissions :**

- Tentatives d'accès refusées (par endpoint, par utilisateur)
- Distribution des auth levels utilisés
- Temps de résolution des permissions

**Métriques système :**

- Utilisation CPU, RAM, disque
- Connexions MongoDB actives/pool
- Taille du cache Redis
- Latence MongoDB

**Export Prometheus :**

- Endpoint `/metrics` au format Prometheus
- Métriques custom avec labels (endpoint, status, user_role)

#### 8.2.2. Logs

**Logs structurés (JSON) :**

- Format standardisé avec champs : timestamp, level, message, context
- Trace ID pour corrélation des requêtes
- User ID pour audit
- Endpoint, méthode HTTP, status code

**Niveaux de log appropriés :**

- **DEBUG** : Détails techniques (résolution config, génération)
- **INFO** : Actions normales (requêtes, création d'enregistrements)
- **WARNING** : Situations anormales mais gérables (rate limit atteint, config manquante)
- **ERROR** : Erreurs nécessitant attention (échec DB, échec validation)
- **CRITICAL** : Erreurs bloquantes (startup impossible, DB inaccessible)

**Contexte riche :**

- Trace ID : Identifiant unique de requête
- User ID : Utilisateur effectuant l'action
- IP address : Adresse IP du client
- User-agent : Navigateur/client utilisé
- Request ID : Identifiant de requête FastAPI

**Centralisation :**

- **ELK Stack** (Elasticsearch, Logstash, Kibana) : Solution classique
- **Loki** + Grafana : Alternative moderne et performante
- **CloudWatch** / **Stackdriver** : Solutions cloud natives

**Logs d'audit spécifiques :**

- Accès aux données sensibles
- Modifications de configuration
- Actions administratives
- Tentatives d'accès non autorisées

#### 8.2.3. Alerting

**Alertes critiques :**

- Application down (health check failed)
- Taux d'erreur > seuil (ex: 5% sur 5min)
- Temps de réponse dégradé (P95 > 1s)
- Tentatives d'intrusion (authentification échouée répétée)

**Alertes warning :**

- Utilisation ressources élevée (CPU > 80%)
- Espace disque faible
- Rate limit atteint fréquemment
- Configuration externe invalide détectée

**Intégrations :**

- **PagerDuty** : Alertes critiques avec escalade
- **Slack** : Notifications d'équipe
- **Email** : Résumés quotidiens



## 9. Sécurité

### 9.1. Mesures de Sécurité Spécifiques

#### 9.1.1. Authentification et Ownership Sécurisés

**JWT robuste :**

- Algorithme RSA256 (asymétrique) recommandé en production
- Expiration courte de l'access token (15-30min)
- Refresh token avec expiration longue (7 jours) et rotation
- Claims JWT : user_id, role, permissions, exp, iat

**Vérification automatique de l'ownership :**

- Middleware vérifiant automatiquement `owner_id` pour auth level "user"
- Erreur 403 si tentative d'accès à ressource d'autrui
- Logs d'audit de toutes tentatives d'accès non autorisées

**Rate limiting sophistiqué :**

- Limites par endpoint configurables
- Limites par utilisateur (authenticated vs anonymous)
- Limites globales (protection DDoS)
- Blacklist temporaire après abus

**Protection contre escalade de privilèges :**

- Validation stricte des rôles à chaque requête
- Impossibilité de modifier son propre rôle
- Audit de toute modification de rôle

#### 9.1.2. Protection des Données

**Validation stricte des configurations :**

- Parser avec schéma Pydantic pour configs externes
- Détection d'auth levels incohérents (ex: delete plus permissif que update)
- Alerte si fonction custom référencée mais inexistante

**Exclusion automatique des champs sensibles :**

- Filtrage basé sur `owner_only_fields` et `admin_only_fields`
- Application au niveau sérialisation (impossible de contourner)
- Tests garantissant non-exposition des champs sensibles

**Audit trail complet :**

- Log de tous les accès aux données sensibles
- Stockage immuable (append-only)
- Rotation et archivage automatiques selon rétention légale

**Chiffrement :**

- HTTPS obligatoire en production (redirect HTTP → HTTPS)
- Mots de passe via bcrypt (coût 12 minimum)
- Possibilité de chiffrer champs sensibles au repos (MongoDB encryption)

#### 9.1.3. Sécurité du Système de Génération

**Sandbox des fonctions custom :**

- Exécution des fonctions de permissions dans contexte isolé
- Limitation des opérations autorisées (pas d'accès filesystem, réseau)
- Timeout sur exécution (max 1 seconde)
- Logging de toute exception dans fonctions custom

**Validation des configurations :**

- Classe `ConfigValidator` vérifiant cohérence
- Détection de combinaisons dangereuses (ex: public create + soft_delete)
- Refus de démarrage si config critique invalide

**Audit des changements de config :**

- Log de tout changement de config externe détecté
- Notification des admins sur changements critiques
- Possibilité de rollback en cas de configuration erronée

**Protection hot reload :**

- Hot reload strictement désactivé en production (vérification au startup)
- Signature des fichiers de config en production (optionnel)

### 9.2. Bonnes Pratiques Imposées

**Code review obligatoire :**

- Toute PR nécessite approbation d'au moins 1 reviewer
- Tests passants requis avant merge

**Secrets management :**

- Aucun secret dans le code ou configs versionnées
- Utilisation de `.env` pour dev (hors Git)
- Utilisation de secrets managers en production (Vault, AWS Secrets Manager)

**Principe du moindre privilège :**

- Chaque service/utilisateur a uniquement les permissions nécessaires
- Base de données : utilisateur avec droits minimaux (pas de super-admin)

**Mises à jour régulières :**

- Dépendances Python mises à jour mensuellement
- Scans de vulnérabilités automatisés (Dependabot, Snyk)
- Patch des vulnérabilités critiques sous 48h



## 10. Documentation

### 10.1. Documentation Technique

**Architecture du système :**

- Diagrammes d'architecture (C4 model recommandé)
- Flux de génération automatique (DTOs, routes, admin UI)
- Système de résolution de configuration par priorité
- Diagrammes de séquence pour workflows clés

**Guide des décorateurs :**

- Documentation complète de chaque décorateur disponible
- Paramètres, valeurs par défaut, cas d'usage
- Exemples d'utilisation pour chaque décorateur

**Système de permissions :**

- Matrice complète des niveaux d'authentification
- Guide de création de permissions personnalisées
- Exemples de cas d'usage complexes (équipe, hiérarchie)

**Configuration externe :**

- Référence complète du format YAML/JSON
- Liste de toutes les clés supportées
- Validation et dépannage des configs

**Processus de déploiement :**

- Guide pas-à-pas pour déploiement Docker
- Configuration Kubernetes/Helm
- Stratégies de déploiement (blue-green, canary)

**Troubleshooting :**

- Problèmes courants et solutions
- Interprétation des logs d'erreur
- Déboguer la génération automatique
- FAQ technique

### 10.2. Documentation Utilisateur

**Quickstart :**

- Installation en 5 minutes
- Premier modèle CRUD en 10 lignes
- Démarrage de l'application

**Guide de configuration des modèles :**

- Tutoriel décorateurs de base
- Configuration d'un modèle complet
- Exemples de configurations externes

**Référence des templates :**

- Liste des templates de configuration disponibles
- Cas d'usage de chaque template
- Personnalisation des templates

**Guide des permissions :**

- Comprendre les niveaux d'authentification
- Configurer les champs sensibles
- Créer des permissions personnalisées

**Admin UI :**

- Guide d'utilisation du dashboard
- Fonctionnalités disponibles
- Personnalisation de l'interface

**API Reference :**

- Documentation OpenAPI/Swagger générée automatiquement
- Exemples de requêtes cURL/HTTP
- Codes de retour et gestion d'erreurs

**Migration et Évolutions :**

- Guide de migration depuis configurations objets vers dictionnaires
- Changelog des versions
- Breaking changes et comment s'adapter

### 10.3. Exemples et Tutoriels

**Exemples complets :**

- Blog simple (quickstart)
- Bibliothèque partagée (permissions custom)
- Site entreprise (hiérarchie et équipes)
- E-commerce (avancé avec paiements)

**Tutoriels vidéo (optionnel) :**

- Introduction au système de décorateurs
- Configuration d'un projet de A à Z
- Déploiement en production



## 11. Évolutions Futures

### 11.1. Roadmap Technique

**Phase 1 : MVP (actuel)**

- Système de décorateurs complet
- Configuration externe YAML/JSON
- CRUD automatique avec permissions
- Admin UI basique
- Hot reload en développement

**Phase 2 : Enrichissements (3-6 mois)**

- Interface graphique de configuration (web UI)
- Support GraphQL avec permissions héritées
- Webhooks pour événements (création, modification, suppression)
- Système de plugins pour extensions
- Métriques avancées et dashboards

**Phase 3 : Scalabilité (6-12 mois)**

- Cache distribué (Redis Cluster)
- Sharding MongoDB automatique
- Websockets temps réel avec authentification
- Recherche avancée (Elasticsearch integration)
- Multi-tenancy (isolation par organisation)

**Phase 4 : Intelligence (12+ mois)**

- Recommandations de configuration basées sur usage
- Détection d'anomalies de sécurité (ML)
- Auto-tuning des performances
- Génération automatique de tests basés sur configs

### 11.2. Extensibilité du Système de Configuration

**Plugin system :**

- API pour enregistrer nouveaux types d'authentification
- Hooks pour intercepter génération (DTOs, routes)
- Marketplace de plugins communautaires

**Configuration en base de données :**

- Alternative au YAML/JSON pour configurations dynamiques
- Interface admin pour modifier configs en temps réel
- Versioning des configurations avec rollback

**Interface d'administration web :**

- Gestion visuelle des modèles et permissions
- Drag & drop pour configurer les endpoints
- Prévisualisation des configs avant application

**Configurations conditionnelles :**

- Support de feature flags (activer/désactiver fonctionnalités)
- Configurations par environnement automatiques
- A/B testing de configurations



## 12. Critères d'Acceptation

### 12.1. Fonctionnels

- [ ] Système d'authentification JWT complet avec refresh token
- [ ] CRUD dynamique généré automatiquement par décorateurs
- [ ] Système de permissions multi-niveaux (public, users, user, custom)
- [ ] Système d'ownership avec vérification automatique
- [ ] Permissions personnalisées configurables via décorateurs
- [ ] **Configuration externe YAML/JSON avec priorités**
- [ ] **Parsing automatique et résolution par priorité**
- [ ] **Templates de configuration pour cas courants (blog, bibliothèque, entreprise)**
- [ ] **Validation des configurations avec détection d'incohérences**
- [ ] **Hot reload en développement**
- [ ] Upload et gestion de fichiers avec avatars de fallback
- [ ] Dashboard administrateur conditionnel (opt-in par modèle)
- [ ] Rate limiting configurable par endpoint
- [ ] Génération automatique de DTOs Pydantic
- [ ] Génération automatique de routes FastAPI
- [ ] Documentation OpenAPI enrichie automatiquement

### 12.2. Non-Fonctionnels

- [ ] Tests automatisés > 80% couverture (100% sur code critique)
- [ ] Documentation complète et à jour (technique + utilisateur)
- [ ] Performance < 200ms pour 95% des requêtes simples
- [ ] Sécurité validée par audit (authentification, autorisation, validation)
- [ ] Déploiement Docker fonctionnel avec docker-compose
- [ ] Support Kubernetes avec Helm charts
- [ ] **Validation de toutes les sources de configuration (décorateurs, YAML, JSON, env vars)**
- [ ] **Hot reload fonctionnel sans redémarrage serveur**
- [ ] Logs structurés JSON avec centralisation
- [ ] Monitoring avec métriques Prometheus
- [ ] Type hints complets avec validation mypy

### 12.3. Livrables

- [ ] Code source dans repository Git avec CI/CD
- [ ] Documentation technique complète (architecture, décorateurs, génération)
- [ ] Documentation utilisateur (guides, API reference, tutoriels)
- [ ] **Exemples de configurations pour cas d'usage variés (3+ templates)**
- [ ] Suite de tests avec couverture > 80%
- [ ] Configuration Docker et docker-compose
- [ ] Helm charts pour Kubernetes
- [ ] Scripts de déploiement et maintenance
- [ ] Guide de configuration et bonnes pratiques
- [ ] Changelog et guide de migration



## 13. Annexes

### 13.1. Glossaire

**Décorateur** : Fonction Python modifiant le comportement d'une classe ou méthode. Utilisé ici pour configurer les modèles.

**DTO (Data Transfer Object)** : Schéma Pydantic définissant la structure des données échangées via l'API.

**ODM (Object-Document Mapper)** : Équivalent d'un ORM pour bases de données NoSQL (ici MongoDB).

**Ownership** : Système de propriété d'un enregistrement par un utilisateur spécifique.

**Auth Level** : Niveau d'authentification requis pour accéder à un endpoint.

**Mixin** : Classe réutilisable ajoutant des fonctionnalités à un modèle via héritage.

**Hot Reload** : Rechargement automatique de l'application lors de modifications en développement.

**Rate Limiting** : Limitation du nombre de requêtes autorisées dans un intervalle de temps.

**Soft Delete** : Suppression logique (marquage comme inactif) plutôt que suppression physique.

**JWT (JSON Web Token)** : Standard de token sécurisé pour l'authentification.

### 13.2. Références

**Technologies utilisées :**

- FastAPI : https://fastapi.tiangolo.com/
- Beanie ODM : https://beanie-odm.dev/
- Pydantic : https://docs.pydantic.dev/
- MongoDB : https://www.mongodb.com/docs/
- Alpine.js : https://alpinejs.dev/
- TailwindCSS : https://tailwindcss.com/

**Patterns et Concepts :**

- Decorators en Python : https://peps.python.org/pep-0318/
- JWT Best Practices : https://datatracker.ietf.org/doc/html/rfc8725
- OWASP API Security : https://owasp.org/www-project-api-security/

### 13.3. Contact et Support

**Repository Git** : Projet Skeleton: https://github.com/mistheo/kifekwa-v2
**Documentation en ligne** : [À définir] 
**Issues et Feature Requests** : [À définir] 
**Discussion communautaire** : [À définir]



_Ce cahier des charges définit un système complet, flexible et moderne de génération automatique d'API CRUD basé sur des décorateurs Python, avec support de configuration externe pour une adaptabilité maximale en production. L'approche hybride permet une rapidité de développement exceptionnelle tout en conservant la flexibilité nécessaire aux déploiements professionnels._
