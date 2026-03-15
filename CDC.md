# Cahier des Charges — Kifekwa?

## Application collaborative d'événements et notifications intelligentes

**Nom** : Kifekwa?
**Logo** : K?
**Stack** : Flutter (frontend multi-plateforme) + FastForge (backend Python)
**Version** : 1.0.0 — Mars 2026

---

## 1. Vue d'ensemble du projet

### 1.1. Contexte et objectifs

**Kifekwa?** est une application de gestion d'événements collaboratifs inspirée de Google Agenda, enrichie d'un système de notifications avancé et personnalisable. Le nom, contraction familière de "Qui fait quoi ?", reflète la philosophie du produit : permettre à chacun de savoir rapidement ce qui se passe, quand, et avec qui.

L'utilisateur peut créer des événements ponctuels ou récurrents, définir des périodes (vacances, sprints, examens), les partager avec des groupes ou des contacts sélectionnés, et configurer finement les rappels envoyés aux participants (ex : 15 min avant, 1 h avant) ainsi que ses propres préférences de notification personnelles (ex : recevoir les rappels à 7 h du matin et 5 min avant chaque événement).

L'application est conçue pour fonctionner sur mobile (iOS/Android), desktop (Windows/macOS/Linux) et web grâce à Flutter. Le backend repose sur FastForge, le framework maison basé sur FastAPI, MongoDB et Beanie.

### 1.2. Identité visuelle

Le logo **K?** est un monogramme minimaliste qui s'intègre au style néo-brutalisme pastel de l'application. Il est affiché dans un carré aux coins arrondis (12px) avec une bordure épaisse noire et une ombre décalée, sur un fond rose vif pastel (#FFAFCC). La typographie du logo utilise la police **Syne** en poids 800 (extra-bold).

Le nom complet "Kifekwa?" est utilisé dans les contextes où l'espace le permet (splash screen, stores, documentation), tandis que "K?" sert d'icône compacte (app icon, favicon, avatar système).

### 1.3. Cibles d'utilisation

L'application s'adresse à des équipes de travail, des associations et des groupes d'amis, mais également à un usage personnel avec partage ponctuel. Le déploiement multi-plateforme (mobile, bureau, web) est un pilier fondamental.

### 1.4. Philosophie clé

L'authentification repose sur un système sans email : l'utilisateur s'inscrit avec un pseudo et un mot de passe, et reçoit un code de récupération unique à conserver. Les notifications sont ultra-configurables à deux niveaux indépendants (par événement et par utilisateur). Le style visuel néo-brutalisme pastel donne à l'application une identité forte et reconnaissable.

---

## 2. Architecture technique globale

### 2.1. Vue macro Flutter ↔ FastForge

```
┌──────────────────────────────────────────────────────────────┐
│                 FLUTTER (Client Kifekwa?)                     │
│  ┌──────────┐  ┌──────────────┐  ┌────────────────────────┐ │
│  │  UI/UX   │  │  State Mgmt  │  │  API Service (Dio/http)│ │
│  │  Pastel  │  │  (Riverpod)  │  │  Base URL: /api/...    │ │
│  │  NéoBrut │  │              │  │                        │ │
│  └──────────┘  └──────────────┘  └───────────┬────────────┘ │
│                                               │              │
└───────────────────────────────────────────────┼──────────────┘
                                                │ HTTP/HTTPS
                                                │ REST JSON
                                                ▼
┌──────────────────────────────────────────────────────────────┐
│                   FASTFORGE (Backend)                         │
│                   Prefix: /api/...                            │
│  ┌──────────────┐  ┌──────────────┐  ┌────────────────────┐ │
│  │  Auth Module  │  │  Events CRUD │  │  Notifications     │ │
│  │  (JWT, no    │  │  + Periods   │  │  Scheduler (APSch) │ │
│  │   email)     │  │  (@crud_model│  │  + Push (FCM/APNS) │ │
│  └──────────────┘  └──────────────┘  └────────────────────┘ │
│  ┌──────────────┐  ┌──────────────┐  ┌────────────────────┐ │
│  │  Groups CRUD │  │  User Prefs  │  │  WebSocket (live)  │ │
│  │              │  │              │  │  (optionnel v2)     │ │
│  └──────────────┘  └──────────────┘  └────────────────────┘ │
│                          │                                   │
│                    ┌─────▼─────┐     ┌──────────┐            │
│                    │  MongoDB  │     │  Redis   │            │
│                    └───────────┘     └──────────┘            │
└──────────────────────────────────────────────────────────────┘
```

### 2.2. Symbiose Flutter ↔ FastForge

Le lien entre Flutter et FastForge repose sur une API REST JSON classique. FastForge expose l'ensemble de ses ressources sous le préfixe `/api/` (configuré dans `main.py` via `app.include_router(router, prefix="/api")`). Chaque ressource (users, events, periods, groups, notifications) dispose de ses propres endpoints CRUD auto-générés par les décorateurs FastForge.

Flutter consomme cette API via un service HTTP centralisé utilisant le package Dio. Un fichier `api_client.dart` centralise la base URL, les headers JWT, et les intercepteurs (refresh token automatique, gestion d'erreurs standardisée). L'authentification JWT assure la session : à la connexion, FastForge renvoie un `access_token` et un `refresh_token`. Flutter les stocke de manière sécurisée via `flutter_secure_storage` (Keystore Android, Keychain iOS) et les injecte automatiquement dans chaque requête HTTP.

Les notifications push sont gérées côté backend par APScheduler, qui consulte les préférences de notification à l'approche d'un événement et envoie les messages via Firebase Cloud Messaging pour mobile/web, et via notification système ou WebSocket pour desktop.

En résumé, Flutter est un client HTTP pur qui parle JSON à FastForge. Il n'y a aucun couplage fort ; n'importe quel client (mobile, web, Postman, autre app) pourrait consommer la même API.

### 2.3. Stack technique détaillée

#### Frontend — Flutter

| Composant | Choix technique | Justification |
|---|---|---|
| Framework | Flutter 3.x (Dart) | Multi-plateforme : mobile, desktop, web |
| State management | Riverpod 2.x | Réactif, testable, adapté aux apps complexes |
| HTTP Client | Dio | Intercepteurs, refresh token, annulation |
| Stockage local | Hive / flutter_secure_storage | Tokens JWT + cache offline |
| Notifications push | firebase_messaging + flutter_local_notifications | FCM pour push, local pour rappels hors-ligne |
| Navigation | go_router | Routing déclaratif, deep links |
| Date/Heure | table_calendar + intl | Widget calendrier + formatage i18n |
| Design system | Custom theme néo-brutalisme pastel | Identité visuelle Kifekwa? |

#### Backend — FastForge

| Composant | Choix technique | Justification |
|---|---|---|
| Framework | FastForge (FastAPI 0.110+) | CRUD auto-généré, décorateurs, permissions |
| Base de données | MongoDB (Beanie ODM) | Flexibilité des schémas événements |
| Cache / Sessions | Redis | Blacklist JWT, cache, rate limiting |
| Auth | JWT (PyJWT) — sans email | Authentification par pseudo + mot de passe |
| Scheduler | APScheduler (AsyncIOScheduler) | Planification des notifications |
| Push notifications | firebase-admin (FCM) | Envoi push multi-plateforme |
| Validation | Pydantic v2 | Validation stricte des données |
| Préfixe API | `/api/` | Configuré dans `main.py` |

---

## 3. Authentification — Sans email

### 3.1. Principe

L'utilisateur ne fournit jamais d'email pour s'inscrire ou se connecter.

L'option principale pour la v1 est l'inscription par pseudo et mot de passe : `POST /api/auth/register` avec `{ username, password, display_name }`, et connexion via `POST /api/auth/login` avec `{ username, password }`. Le `username` est unique, validé par une regex (alphanumeric + underscore, 3-30 caractères). Il n'y a pas de vérification email ni de "mot de passe oublié" par mail.

En complément, un système d'invitation par code permet à un utilisateur existant de générer un code via `POST /api/invites/generate`, que le nouveau membre utilise lors de son inscription pour rejoindre l'application.

### 3.2. Récupération de compte

Sans email, la récupération passe par un code de récupération de 8 caractères, généré automatiquement à l'inscription et affiché une seule fois à l'utilisateur. Ce code doit être noté et conservé précieusement. Un reset par admin via un endpoint protégé est également possible. L'association d'un device token de confiance pour réinitialisation est envisagée en option.

### 3.3. Endpoints auth

```
POST   /api/auth/register          → Inscription (username + password + display_name)
POST   /api/auth/login             → Connexion → access_token + refresh_token
POST   /api/auth/logout            → Révocation token (blacklist Redis)
POST   /api/auth/refresh           → Renouvellement access_token
GET    /api/auth/me                → Profil utilisateur connecté
PATCH  /api/auth/me                → Mise à jour profil
POST   /api/auth/recover           → Récupération via code de secours
```

---

## 4. Gestion des événements et des périodes

### 4.1. Deux concepts distincts : Event vs Period

L'application distingue deux types d'entrées sur le calendrier.

Un **Event** (événement) est un rendez-vous ponctuel ou récurrent avec une heure précise, des invités et des notifications. Par exemple : "Réunion d'équipe mardi 14h" ou "Sport tous les lundis à 18h".

Une **Period** (période) est une plage de dates couvrant un ou plusieurs jours, sans heure précise, servant de repère visuel sur le calendrier. Elle ne comporte pas de notifications ni d'invitations. Par exemple : "Vacances scolaires zone A (19 avril → 5 mai)", "Sprint 12 (10 mars → 21 mars)" ou "Période d'examens".

Sur le calendrier, les périodes sont affichées en arrière-plan sous forme de bandes colorées horizontales semi-transparentes traversant les jours concernés, tandis que les événements sont des blocs positionnés à une heure précise avec une bordure néo-brutaliste.

### 4.2. Modèle de données — Event

```python
@crud_model(
    table_name="events",
    auth={
        "create": AuthLevel.AUTHENTICATED,
        "read": AuthLevel.AUTHENTICATED,
        "update": AuthLevel.OWNER,
        "delete": AuthLevel.OWNER,
    },
    soft_delete=True,
    enable_external_config=True,
)
class Event(BaseFastForgeDocument):
    title: str                              # Titre de l'événement
    description: str = ""                   # Description optionnelle
    start_datetime: datetime                # Date/heure de début
    end_datetime: datetime                  # Date/heure de fin
    all_day: bool = False                   # Événement sur toute la journée
    location: str = ""                      # Lieu (texte libre)
    color: str = "#A8D8EA"                  # Couleur pastel
    recurrence: RecurrenceRule | None = None # Récurrence (None = ponctuel)
    invited_users: list[str] = []           # Liste de public_id des invités
    invited_groups: list[str] = []          # Liste de public_id des groupes
    notification_rules: list[NotifRule] = []# Règles de notification
    status: EventStatus = EventStatus.CONFIRMED
```

### 4.3. Modèle de données — Period

```python
@crud_model(
    table_name="periods",
    auth={
        "create": AuthLevel.AUTHENTICATED,
        "read": AuthLevel.AUTHENTICATED,
        "update": AuthLevel.OWNER,
        "delete": AuthLevel.OWNER,
    },
    soft_delete=True,
)
class Period(BaseFastForgeDocument):
    title: str                              # Nom de la période
    description: str = ""                   # Description optionnelle
    start_date: date                        # Date de début (jour, pas d'heure)
    end_date: date                          # Date de fin (incluse)
    color: str = "#FFD6A5"                  # Couleur pastel
    category: PeriodCategory = PeriodCategory.CUSTOM
    visibility: Literal["private", "shared"] = "private"
    shared_with_groups: list[str] = []      # Groupes pouvant voir
    recurrence: RecurrenceRule | None = None # Récurrence annuelle

class PeriodCategory(str, Enum):
    SCHOOL_HOLIDAYS = "school_holidays"
    PUBLIC_HOLIDAYS = "public_holidays"
    WORK_SPRINT    = "work_sprint"
    EXAMS          = "exams"
    TRAVEL         = "travel"
    CUSTOM         = "custom"
```

### 4.4. Système de récurrence — RecurrenceRule

Le système de récurrence est commun aux Events et aux Periods. Il combine une fréquence avec un intervalle pour exprimer des patterns comme "tous les jours", "toutes les 3 semaines", "tous les 2 mois le 2ème mardi", etc.

```python
class RecurrenceFrequency(str, Enum):
    DAILY   = "daily"
    WEEKLY  = "weekly"
    MONTHLY = "monthly"
    YEARLY  = "yearly"

class MonthlyMode(str, Enum):
    DAY_OF_MONTH = "day_of_month"
    WEEKDAY_OF_MONTH = "weekday_of_month"

class RecurrenceRule(BaseModel):
    frequency: RecurrenceFrequency
    interval: int = Field(default=1, ge=1, le=365)
    days_of_week: list[int] = Field(default=[])       # 0=Lundi...6=Dimanche
    monthly_mode: MonthlyMode = MonthlyMode.DAY_OF_MONTH
    weekday_ordinal: int | None = Field(default=None, ge=1, le=5)
    end_date: date | None = None
    max_occurrences: int | None = Field(default=None, ge=1)
    excluded_dates: list[date] = Field(default=[])
```

**Exemples concrets :**

| Cas d'usage | frequency | interval | days_of_week | Autres |
|---|---|---|---|---|
| Tous les jours | daily | 1 | — | — |
| Un jour sur deux | daily | 2 | — | — |
| Toutes les semaines le lundi | weekly | 1 | [0] | — |
| Toutes les 3 semaines lu+je | weekly | 3 | [0, 3] | — |
| Tous les mois le 15 | monthly | 1 | — | mode=day_of_month |
| Tous les 2 mois le 2ème mardi | monthly | 2 | [1] | mode=weekday, ord=2 |
| Tous les ans (anniversaire) | yearly | 1 | — | — |
| Toutes les semaines × 10 | weekly | 1 | — | max_occurrences=10 |

### 4.5. Sous-modèles communs

```python
class NotifRule(BaseModel):
    offset_minutes: int                     # Minutes avant (ex: 15, 60, 1440)
    target: Literal["all", "groups", "selected"]
    target_ids: list[str] = []
    message_template: str = ""

class EventStatus(str, Enum):
    CONFIRMED = "confirmed"
    TENTATIVE = "tentative"
    CANCELLED = "cancelled"
```

### 4.6. Endpoints événements

```
GET    /api/events                            → Liste (filtres date, groupe)
POST   /api/events                            → Créer (récurrent ou non)
GET    /api/events/{public_id}                → Détail
PATCH  /api/events/{public_id}                → Modifier
DELETE /api/events/{public_id}                → Supprimer (soft delete)
GET    /api/events/range                      → Entre deux dates
POST   /api/events/{id}/invite                → Inviter utilisateurs/groupes
POST   /api/events/{id}/respond               → Répondre (accept/decline/maybe)
PATCH  /api/events/{id}/occurrences/{date}    → Modifier UNE occurrence
DELETE /api/events/{id}/occurrences/{date}    → Supprimer UNE occurrence
```

### 4.7. Endpoints périodes

```
GET    /api/periods                 → Liste (filtres date, catégorie)
POST   /api/periods                 → Créer
GET    /api/periods/{public_id}     → Détail
PATCH  /api/periods/{public_id}     → Modifier
DELETE /api/periods/{public_id}     → Supprimer
GET    /api/periods/range           → Entre deux dates
```

---

## 5. Système de notifications

### 5.1. Deux niveaux de configuration

Le système fonctionne sur deux niveaux indépendants qui se combinent.

Le **niveau 1** correspond aux notifications de l'événement, définies par le créateur. Elles sont attachées à l'événement lui-même et déterminent quand notifier les participants. Par exemple : "Envoyer une notification au groupe 15 min avant et 1 h avant". Elles sont stockées dans `event.notification_rules`.

Le **niveau 2** correspond aux préférences personnelles de chaque utilisateur. Chaque utilisateur configure ses propres rappels indépendamment des règles de l'événement. Par exemple : "Je veux toujours être rappelé à 7 h du matin le jour même et 5 min avant". Elles sont stockées dans le profil utilisateur.

La résolution finale des notifications pour un utilisateur donné fusionne les deux niveaux avec dédoublonnage : si un rappel de l'événement et une préférence personnelle tombent au même moment, une seule notification est envoyée.

### 5.2. Modèle — Préférences utilisateur

```python
class UserNotificationPreferences(BaseModel):
    enabled: bool = True
    default_reminders: list[int] = [15, 60]          # Minutes avant
    custom_time_reminders: list[TimeReminder] = []    # Rappels à heure fixe
    quiet_hours: QuietHours | None = None
    channels: NotifChannels = NotifChannels()

class TimeReminder(BaseModel):
    time: time                                        # Ex: 07:00
    days_before: int = 0                              # 0 = jour même

class QuietHours(BaseModel):
    start: time                                       # Ex: 22:00
    end: time                                         # Ex: 07:00

class NotifChannels(BaseModel):
    push: bool = True
    in_app: bool = True
    email: bool = False
```

### 5.3. Endpoints notifications

```
GET    /api/notifications                     → Notifications utilisateur connecté
PATCH  /api/notifications/{id}/read           → Marquer comme lue
DELETE /api/notifications/{id}                → Supprimer
GET    /api/users/me/notification-preferences → Récupérer préférences
PATCH  /api/users/me/notification-preferences → Modifier préférences
```

### 5.4. Scheduler backend

Le scheduler (APScheduler avec `AsyncIOScheduler`) calcule les instants de notification à la création ou modification d'un événement, planifie un job pour chaque instant, et au déclenchement récupère les cibles, fusionne avec les préférences personnelles, déduplique, puis envoie via FCM et/ou stocke en base pour la notification in-app. Pour les récurrences, il recalcule les notifications pour les prochaines occurrences.

---

## 6. Groupes et contacts

### 6.1. Modèle Group

```python
@crud_model(
    table_name="groups",
    auth={
        "create": AuthLevel.AUTHENTICATED,
        "read": AuthLevel.AUTHENTICATED,
        "update": AuthLevel.OWNER,
        "delete": AuthLevel.OWNER,
    },
)
class Group(BaseFastForgeDocument):
    name: str
    description: str = ""
    color: str = "#FFD6A5"
    members: list[GroupMember] = []
    is_public: bool = False

class GroupMember(BaseModel):
    user_id: str
    role: Literal["admin", "member"] = "member"
    joined_at: datetime
```

### 6.2. Endpoints groupes

```
GET    /api/groups                    → Mes groupes
POST   /api/groups                    → Créer un groupe
GET    /api/groups/{id}               → Détail
PATCH  /api/groups/{id}               → Modifier
DELETE /api/groups/{id}               → Supprimer
POST   /api/groups/{id}/members       → Ajouter un membre
DELETE /api/groups/{id}/members/{uid}  → Retirer un membre
POST   /api/groups/{id}/invite        → Générer un code d'invitation
```

---

## 7. Design UI/UX — Néo-brutalisme pastel

### 7.1. Principes du style

Le néo-brutalisme se caractérise par des bordures épaisses et noires (2-4px) autour des éléments, des ombres décalées (offset shadows : `4px 4px 0px`), des couleurs vives en version pastel pour adoucir, une typographie forte avec titres en gras, des formes géométriques simples avec arrondis légers (8-12px), et des couleurs plates sans dégradés.

### 7.2. Typographie

Les titres et le logo utilisent la police **Syne** (poids 600 à 800) pour un impact visuel fort. Le corps de texte, les labels et les valeurs utilisent **Space Mono** (monospace), qui renforce l'identité technique et néo-brutaliste de Kifekwa?.

### 7.3. Palette de couleurs pastel

```dart
class AppColors {
  // Backgrounds
  static const cream      = Color(0xFFFFF8E7);  // Fond principal
  static const white      = Color(0xFFFFFFFF);  // Cartes

  // Pastels
  static const lavender   = Color(0xFFCDB4DB);  // Violet pastel
  static const pink       = Color(0xFFFFC8DD);  // Rose pastel
  static const hotPink    = Color(0xFFFFAFCC);  // Rose vif pastel (logo)
  static const skyBlue    = Color(0xFFA8D8EA);  // Bleu ciel
  static const mint       = Color(0xFFBDE0FE);  // Menthe
  static const sage       = Color(0xFFCBE4DE);  // Sauge
  static const peach      = Color(0xFFFFD6A5);  // Pêche
  static const lemon      = Color(0xFFFDFFB6);  // Citron
  static const coral      = Color(0xFFFFADAD);  // Corail
  static const lilac      = Color(0xFFD5AAFF);  // Lilas

  // Néo-brutalisme
  static const border     = Color(0xFF1A1A2E);  // Bordures
  static const shadow     = Color(0xFF1A1A2E);  // Ombres

  // Sémantique
  static const success    = Color(0xFFA8D8A8);
  static const warning    = Color(0xFFFFE5A0);
  static const error      = Color(0xFFFFADAD);
}
```

### 7.4. Design system — Composants réutilisables

Le design system Kifekwa? repose sur un ensemble de widgets néo-brutalistes réutilisables, chacun respectant les principes de bordure épaisse, ombre décalée et couleurs pastel.

**NeoCard** : conteneur principal avec bordure 2.5px, border-radius 12px, ombre décalée 4px. Peut être cliquable (avec animation de pression qui réduit l'ombre à 1px et translate le contenu de 2px).

**NeoButton** : bouton avec les mêmes propriétés que NeoCard. Disponible en version standard et small. Support d'un état disabled (opacité 0.5) et d'un mode fullWidth.

**NeoInput** / **NeoTextarea** : champs de saisie avec bordure 2px, border-radius 8px, ombre 3px. Label intégré au-dessus du champ en Space Mono bold 13px.

**NeoChip** : chip de sélection avec bordure 2px, border-radius 20px. L'état sélectionné colore le fond avec la couleur pastel assignée et ajoute une ombre.

**NeoToggle** : groupe de boutons segmentés dans un conteneur commun. L'option active est colorée, les autres sont blanches.

**NeoFAB** : bouton d'action flottant positionné en bas à droite, 56×56px, border-radius 16px, fond hotPink, affichant "+".

**BottomSheet** : panneau qui glisse depuis le bas avec un overlay semi-transparent flouté, un handle de 40×4px centré en haut, un fond cream avec bordure arrondie en haut.

**NeoDialog** : dialogue modal centré avec fond cream, même style neo card, sur un overlay flouté.

**Badge** : pastille de notification positionnée en haut à droite d'un élément, fond coral, bordure noire, police mono 10px.

---

## 8. Cartographie complète des vues

L'application Kifekwa? comprend **17 écrans pleine page** et **6 modales/bottomsheets**, pour un total de **23 vues**. Chaque écran est détaillé ci-dessous avec son contenu, ses interactions et ses règles de navigation.

### 8.1. Écrans d'authentification (4)

#### 8.1.1. SplashScreen

**Rôle** : écran de chargement affiché au lancement de l'application, vérifie la validité du token JWT stocké localement.

**Contenu** : le logo K? centré dans un carré néo-brutaliste hotPink, le nom complet "Kifekwa?" en Syne 32px extra-bold en dessous, et une animation de chargement (points clignotants).

**Logique** : au montage, le système vérifie si un token valide existe dans le stockage sécurisé. Si oui, navigation vers le CalendarScreen. Si non ou expiré, navigation vers le LoginScreen. Un timeout de 2 secondes minimum assure la visibilité du branding.

**Navigation sortante** : LoginScreen (token invalide/absent) ou CalendarScreen (token valide).

#### 8.1.2. LoginScreen

**Rôle** : permettre à un utilisateur existant de se connecter avec son pseudo et son mot de passe.

**Contenu** : le logo K? en version compacte (64px), le titre "Connexion" en Syne 26px, le sous-titre "Bon retour parmi nous" en Space Mono, deux champs NeoInput (Pseudo et Mot de passe), un NeoButton "Se connecter" pleine largeur en skyBlue, et deux liens texte en bas (vers RegisterScreen et RecoveryScreen).

**Logique** : au tap sur "Se connecter", appel `POST /api/auth/login`. En cas de succès, stockage des tokens et navigation vers le CalendarScreen. En cas d'erreur, affichage d'un message dans un NeoCard coral.

**Navigation sortante** : CalendarScreen (succès), RegisterScreen (lien), RecoveryScreen (lien).

#### 8.1.3. RegisterScreen

**Rôle** : permettre à un nouvel utilisateur de créer un compte, puis lui afficher son code de récupération une seule fois.

**Contenu en étape 1** : titre "Inscription", sous-titre "Pas d'email requis", trois champs NeoInput (Pseudo, Nom affiché, Mot de passe), NeoButton "Créer mon compte" pleine largeur en mint, lien vers LoginScreen.

**Contenu en étape 2** : un NeoCard warning avec icône d'avertissement, le titre "Code de récupération", un texte d'explication insistant sur l'unicité de l'affichage, le code (format XXXX-XXXX) en Space Mono 28px bold dans un encadré blanc néo-brutaliste, et un NeoButton "J'ai noté mon code ✓" en success.

**Logique** : au tap sur "Créer mon compte", appel `POST /api/auth/register`. Le serveur renvoie le code de récupération une seule fois. La vue passe à l'étape 2 pour l'afficher.

**Navigation sortante** : LoginScreen (depuis étape 2 ou lien retour).

#### 8.1.4. RecoveryScreen

**Rôle** : permettre la réinitialisation du mot de passe via le code de récupération.

**Contenu** : titre "Récupération", sous-titre "Entrez votre code de récupération", deux champs NeoInput (Code de récupération et Nouveau mot de passe), NeoButton "Réinitialiser" pleine largeur en peach, lien retour vers LoginScreen.

**Logique** : appel `POST /api/auth/recover` avec le code et le nouveau mot de passe.

**Navigation sortante** : LoginScreen (succès ou lien retour).

### 8.2. Écrans principaux — Bottom Navigation (4)

La navigation principale s'effectue via une barre de navigation fixe en bas de l'écran, composée de 4 onglets : Agenda (📅), Groupes (👥), Notifs (🔔 avec badge compteur de non-lues), et Profil (👤). L'onglet actif est mis en surbrillance avec un indicateur hotPink sous l'icône. La barre a un fond blanc avec une bordure supérieure épaisse de 3px.

#### 8.2.1. CalendarScreen

**Rôle** : vue principale du calendrier, affichant les événements et les périodes avec trois modes de visualisation.

**Header** : le mois en cours en Syne 28px extra-bold, l'année en dessous en Space Mono, et à droite trois boutons (← Précédent, "Aujourd'hui" en peach, → Suivant).

**Toggle de vue** : un NeoToggle à trois options (Semaine, Mois, Liste) positionné sous le header, en skyBlue.

**Bannière de périodes actives** : si des périodes chevauchent la plage de dates visible, elles s'affichent comme des bandeaux horizontaux avec fond semi-transparent coloré, icône 📌, titre et plage de dates. Un tap ouvre le PeriodDetailScreen.

**Vue Semaine** : une grille de 7 colonnes montrant les jours avec le label du jour (Lun, Mar...) et le numéro. Le jour courant a un fond hotPink. En dessous, les événements de la semaine sont listés en NeoCards colorées, chacune affichant l'heure de début/fin, un séparateur vertical, le titre, l'éventuelle icône de récurrence ↻, et le lieu. Un tap ouvre l'EventDetailScreen.

**Vue Mois** : un NeoCard contenant une grille 7×6. Chaque cellule affiche le numéro du jour, un point coloré si un événement existe, et un fond teinté si le jour est couvert par une période. Le jour courant est encadré en hotPink.

**Vue Liste** : une liste chronologique de tous les événements (avec un point de couleur, le jour, l'heure et le titre) et des périodes (avec fond teinté, icône 📌, titre et plage). Les événements et périodes sont mélangés et triés par date.

**FAB** : un NeoFAB "+" en bas à droite ouvre le CreateChooserSheet.

**Navigation sortante** : EventDetailScreen (tap événement), PeriodDetailScreen (tap période), EventFormScreen (via FAB → CreateChooserSheet).

#### 8.2.2. GroupsScreen

**Rôle** : afficher la liste des groupes de l'utilisateur et permettre d'en créer de nouveaux.

**Header** : titre "Groupes" en Syne 28px, bouton "+ Nouveau" en mint à droite.

**Liste** : chaque groupe est un NeoCard coloré avec la couleur du groupe, affichant le nom en Space Mono 16px bold, le nombre de membres, et les avatars empilés (cercles avec initiales) des 3 premiers membres.

**Navigation sortante** : GroupDetailScreen (tap groupe), GroupFormScreen (bouton "+ Nouveau").

#### 8.2.3. NotificationsScreen

**Rôle** : centre de notifications (inbox) affichant les rappels, les réponses d'invitations et les événements de groupe.

**Header** : titre "Notifications" en Syne 28px, bouton "Tout lire" en lemon à droite.

**Liste** : chaque notification est un NeoCard. Les non-lues ont un fond teinté selon le type (skyBlue pour rappels, success pour réponses, lavender pour groupes). Chaque carte contient une icône dans un NeoCard petit carré (⏰, ✅, 👥), le texte de la notification, l'heure relative, et un point hotPink si non lue. Un tap sur une notification liée à un événement ouvre l'EventDetailScreen.

**Navigation sortante** : EventDetailScreen (tap notification liée à un event).

#### 8.2.4. ProfileScreen

**Rôle** : afficher le profil de l'utilisateur connecté et donner accès aux sous-écrans de réglages.

**Carte profil** : un NeoCard lavender centré avec un avatar rond (initiale en Syne 28px, fond hotPink, bordure noire), le nom affiché en Syne 20px et le @username en Space Mono.

**Menu** : trois NeoCards blancs empilés, chacun avec une icône dans un NeoCard petit carré coloré et un label : "Modifier le profil" (✏️, skyBlue), "Préf. de notifications" (🔔, peach), "Réglages" (⚙️, mint). Chacun navigue vers l'écran correspondant.

**Navigation sortante** : EditProfileScreen, NotificationPreferencesScreen, SettingsScreen.

### 8.3. Flux Événement + Période (3 écrans)

#### 8.3.1. EventFormScreen

**Rôle** : écran unifié pour la création ET l'édition d'un événement ou d'une période. Le mode (création/édition) est déterminé par la présence d'un paramètre `editData`. Le type (Événement/Période) est contrôlé par un toggle en haut.

**Header** : BackHeader avec titre "Nouveau" ou "Modifier" et un bouton retour.

**Toggle type** : un NeoToggle "Événement / Période" en hotPink, tout en haut. Le changement de type masque ou affiche les sections conditionnelles.

**Section infos (NeoCard blanc)** : champs NeoInput pour titre, NeoTextarea pour description, et NeoInput pour lieu (masqué en mode Période).

**Section date/heure (NeoCard blanc)** : en mode Événement, un NeoChip "Toute la journée" + champs date et heure de début/fin. En mode Période, uniquement les champs date "Du" et "Au".

**Section catégorie (NeoCard blanc, Période uniquement)** : grille de NeoChips small pour les catégories (Vacances scolaires, Jours fériés, Sprint, Examens, Voyage, Personnalisé), chacun avec la couleur associée.

**Section couleur (NeoCard blanc)** : une ligne avec le label "Couleur" et un carré de prévisualisation. Un tap ouvre le ColorPickerSheet.

**Section récurrence (NeoCard blanc)** : un NeoChip toggle "Activée" / "Non". Si activé, un bandeau résumé (ex : "↻ Toutes les semaines, le lundi") apparaît. Un tap ouvre le RecurrencePickerSheet.

**Section invitations (NeoCard blanc, Événement uniquement)** : liste des utilisateurs invités en NeoChips avec bouton ×, et un NeoButton "+ Inviter" ouvrant le UserSearchSheet.

**Section notifications (NeoCard blanc, Événement uniquement)** : liste des règles de notification existantes (affichant l'offset et la cible) avec bouton × pour supprimer, et un NeoButton "+ Rappel" ouvrant le NotifRulePickerSheet.

**Section visibilité (NeoCard blanc, Période uniquement)** : deux NeoChips "Privé (moi)" et "Partagé".

**Bouton de sauvegarde** : un NeoButton fullWidth success avec le texte adapté au contexte ("Créer l'événement", "Créer la période", "Enregistrer").

**Navigation sortante** : retour au CalendarScreen à la sauvegarde.

#### 8.3.2. EventDetailScreen

**Rôle** : afficher le détail complet d'un événement avec ses informations, invités, réponses et rappels configurés.

**Header** : BackHeader "Événement" avec bouton édition ✏️ en lemon à droite.

**Carte principale** : un NeoCard dans la couleur de l'événement, affichant le titre en Syne 24px extra-bold, un badge "↻ Récurrent" si applicable, la date, l'heure début → fin, le lieu, et un éventuel badge de statut (Provisoire en warning, Annulé en error).

**Section description (NeoCard blanc, conditionnelle)** : texte de description si non vide.

**Section invités (NeoCard blanc, conditionnelle)** : liste des invités avec avatar rond (initiale), nom, et badge de réponse (Accepté en success, En attente en warning, Refusé en error).

**Section rappels (NeoCard blanc, conditionnelle)** : liste des règles de notification configurées, affichant l'offset et la cible.

**Boutons d'action** : un NeoButton "Répondre" en skyBlue ouvrant l'EventResponseDialog, et un NeoButton "Supprimer" en error.

**Navigation sortante** : EventFormScreen (bouton édition), retour (suppression).

#### 8.3.3. PeriodDetailScreen

**Rôle** : afficher le détail d'une période.

**Header** : BackHeader "Période" avec bouton édition ✏️.

**Carte principale** : un NeoCard dans la couleur de la période, affichant le titre en Syne 24px, la plage de dates, et un badge de catégorie dans la couleur associée.

**Bouton** : NeoButton "Supprimer la période" en error pleine largeur.

**Navigation sortante** : EventFormScreen en mode Période (bouton édition), retour (suppression).

### 8.4. Flux Groupe (3 écrans)

#### 8.4.1. GroupFormScreen

**Rôle** : écran unifié pour la création ET l'édition d'un groupe. Le mode est déterminé par la présence d'un paramètre `editData`.

**Header** : BackHeader "Nouveau groupe" ou "Modifier le groupe".

**Formulaire (NeoCard blanc)** : NeoInput pour le nom, NeoTextarea pour la description, et une ligne couleur avec prévisualisation + ouverture du ColorPickerSheet.

**Bouton** : NeoButton fullWidth success "Créer le groupe" ou "Enregistrer".

**Navigation sortante** : retour au GroupsScreen ou GroupDetailScreen.

#### 8.4.2. GroupDetailScreen

**Rôle** : afficher le détail d'un groupe avec ses membres et les actions de gestion.

**Header** : BackHeader avec le nom du groupe et bouton édition ✏️.

**Carte principale** : NeoCard dans la couleur du groupe, affichant le nom en Syne 22px centré et la description.

**Section membres (NeoCard blanc)** : header "Membres (N)" avec bouton "+ Inviter" en mint. Liste de chaque membre avec avatar rond, nom, et badge de rôle (admin en hotPink, member en blanc).

**Bouton** : NeoButton "Quitter le groupe" en error pleine largeur.

**Navigation sortante** : GroupFormScreen (bouton édition), InviteMembersScreen (bouton "+ Inviter").

#### 8.4.3. InviteMembersScreen

**Rôle** : permettre d'inviter de nouveaux membres via un code d'invitation ou une recherche par nom.

**Header** : BackHeader "Inviter des membres".

**Section code (NeoCard lemon centré)** : titre "Code d'invitation", le code généré (format GRP-XXXXXX) en Space Mono 20px bold dans un encadré blanc néo-brutaliste, et un texte explicatif.

**Section recherche (NeoCard blanc)** : NeoInput de recherche, et la liste des utilisateurs filtrés avec avatar, nom, @username, et un NeoButton "Inviter" en mint pour chacun.

**Navigation sortante** : retour au GroupDetailScreen.

### 8.5. Flux Profil / Réglages (3 écrans)

#### 8.5.1. EditProfileScreen

**Rôle** : permettre à l'utilisateur de modifier son nom affiché et son mot de passe.

**Header** : BackHeader "Modifier le profil".

**Section nom (NeoCard blanc)** : NeoInput "Nom affiché".

**Section mot de passe (NeoCard blanc)** : titre "Changer le mot de passe", NeoInput "Ancien mot de passe" et NeoInput "Nouveau mot de passe".

**Bouton** : NeoButton fullWidth success "Enregistrer ✓".

#### 8.5.2. NotificationPreferencesScreen

**Rôle** : configurer les préférences de notification personnelles de l'utilisateur. C'est l'un des écrans les plus importants de Kifekwa?.

**Header** : BackHeader "Préf. notifications".

**Section master toggle (NeoCard blanc)** : ligne "Notifications" avec un NeoChip "Activées" (success) / "Désactivées" (error).

**Section rappels par défaut (NeoCard blanc)** : texte explicatif "Appliqués automatiquement à chaque événement", et une grille de NeoChips sélectionnables (5 min, 15 min, 30 min, 1h, 2h, 1 jour) en peach. Sélection multiple possible.

**Section rappels à heure fixe (NeoCard blanc)** : texte explicatif "Ex : Me rappeler à 7h le jour même", liste éditable de rappels (champ time + indication "jour même" ou "Nj avant" + bouton ×), et NeoButton "+ Ajouter" en lavender.

**Section ne pas déranger (NeoCard blanc)** : deux champs NeoInput time "De" et "À" sur la même ligne.

**Bouton** : NeoButton fullWidth success "Enregistrer ✓".

#### 8.5.3. SettingsScreen

**Rôle** : réglages globaux de l'application.

**Header** : BackHeader "Réglages".

**Liste** : trois NeoCards blancs empilés contenant respectivement "Thème sombre" avec un NeoChip "Bientôt" (désactivé), "Langue" avec la valeur "Français", et "Version" avec la valeur "1.0.0".

**Bouton** : NeoButton fullWidth coral "Se déconnecter" avec marge supérieure. Révoque le token JWT et navigue vers le LoginScreen.

### 8.6. Modales et Bottomsheets (6)

#### 8.6.1. CreateChooserSheet

**Déclencheur** : tap sur le NeoFAB "+" du CalendarScreen.

**Contenu** : titre "Que voulez-vous créer ?", et deux NeoCards côte à côte : "Événement" (📅, skyBlue) et "Période" (📌, peach). Un tap sur l'un ouvre l'EventFormScreen avec le toggle pré-positionné sur le bon type.

#### 8.6.2. RecurrencePickerSheet

**Déclencheur** : tap sur la section récurrence de l'EventFormScreen.

**Contenu** : section "Fréquence" avec 4 NeoChips (Jour, Semaine, Mois, Année) en mint, section "Intervalle" avec un stepper (boutons − et + autour d'un affichage numérique) et le label adapté (ex : "Tous les 3 semaine(s)"), section "Jours de la semaine" (affichée uniquement en mode weekly) avec 7 NeoChips small (L, M, M, J, V, S, D) en skyBlue, section "Fin de récurrence" avec 3 NeoChips (Jamais, Jusqu'au…, Après N fois) en lavender, un bandeau résumé en temps réel (ex : "↻ Tous les 3 semaine(s), le L, J") en mint teinté, et un NeoButton "Confirmer ✓" en success.

#### 8.6.3. ColorPickerSheet

**Déclencheur** : tap sur la prévisualisation couleur dans l'EventFormScreen ou le GroupFormScreen.

**Contenu** : titre "Choisir une couleur", grille 5×2 de carrés colorés (les 10 couleurs pastel de la palette). La couleur sélectionnée a une bordure 3px et une ombre décalée. Un tap sélectionne et ferme le sheet.

#### 8.6.4. NotifRulePickerSheet

**Déclencheur** : tap sur le bouton "+ Rappel" dans l'EventFormScreen.

**Contenu** : section "Quand ?" avec des NeoChips (5 min, 15 min, 30 min, 1h, 2h, 1 jour) en peach, section "À qui ?" avec des NeoChips (Tous, Groupes, Sélection) en couleurs variées, et un NeoButton "Ajouter le rappel ✓" en success. La règle créée est ajoutée à la liste du formulaire.

#### 8.6.5. UserSearchSheet

**Déclencheur** : tap sur le bouton "+ Inviter" dans l'EventFormScreen ou le GroupDetailScreen.

**Contenu** : titre "Inviter des participants", NeoInput de recherche, et liste des utilisateurs filtrés avec avatar rond (initiale, fond lavender), nom en bold, @username en muted, le tout cliquable. Un tap ajoute l'utilisateur à la liste des invités sans fermer le sheet.

#### 8.6.6. EventResponseDialog

**Déclencheur** : tap sur le bouton "Répondre" dans l'EventDetailScreen.

**Contenu** : titre "Votre réponse" et trois NeoButtons pleine largeur empilés : "✓ Accepter" (success), "? Peut-être" (warning), "✕ Refuser" (error). Un tap envoie la réponse via `POST /api/events/{id}/respond` et ferme le dialogue.

---

## 9. Navigation et routing

### 9.1. Arbre de navigation

```
SplashScreen
├── LoginScreen
│   ├── RegisterScreen (étape 1 → étape 2 → LoginScreen)
│   └── RecoveryScreen → LoginScreen
└── MainScreen (Bottom Navigation)
    ├── Tab: CalendarScreen
    │   ├── EventDetailScreen
    │   │   ├── EventFormScreen (édition)
    │   │   └── EventResponseDialog
    │   ├── PeriodDetailScreen
    │   │   └── EventFormScreen (édition période)
    │   └── CreateChooserSheet
    │       └── EventFormScreen (création)
    │           ├── RecurrencePickerSheet
    │           ├── ColorPickerSheet
    │           ├── NotifRulePickerSheet
    │           └── UserSearchSheet
    ├── Tab: GroupsScreen
    │   ├── GroupDetailScreen
    │   │   ├── GroupFormScreen (édition)
    │   │   └── InviteMembersScreen
    │   └── GroupFormScreen (création)
    │       └── ColorPickerSheet
    ├── Tab: NotificationsScreen
    │   └── EventDetailScreen
    └── Tab: ProfileScreen
        ├── EditProfileScreen
        ├── NotificationPreferencesScreen
        └── SettingsScreen → LoginScreen (déconnexion)
```

### 9.2. Implémentation go_router (Flutter)

Le routing utilise `go_router` avec un système de guards pour l'authentification. Toutes les routes sous `/main/*` nécessitent un token JWT valide, sinon redirection vers `/login`. L'historique de navigation est géré automatiquement par go_router, et le bouton retour des BackHeaders utilise `context.pop()`.

---

## 10. Structure du projet Flutter

```
lib/
├── core/
│   ├── theme/
│   │   ├── app_colors.dart             ← Palette Kifekwa?
│   │   ├── app_theme.dart              ← ThemeData global
│   │   └── neo_brutal_theme.dart       ← Constantes néo-brutalistes
│   ├── widgets/
│   │   ├── neo_card.dart
│   │   ├── neo_button.dart
│   │   ├── neo_text_field.dart
│   │   ├── neo_chip.dart
│   │   ├── neo_toggle.dart
│   │   ├── neo_fab.dart
│   │   ├── bottom_sheet.dart
│   │   ├── neo_dialog.dart
│   │   ├── badge.dart
│   │   ├── section_title.dart
│   │   └── back_header.dart
│   ├── network/
│   │   ├── api_client.dart             ← Dio instance + base URL /api/
│   │   ├── api_endpoints.dart          ← Constantes des routes
│   │   └── api_interceptors.dart       ← Auth refresh, error handling
│   ├── storage/
│   │   └── secure_storage.dart         ← Tokens JWT
│   └── utils/
│       ├── date_utils.dart
│       └── notification_utils.dart
├── features/
│   ├── auth/
│   │   ├── data/
│   │   │   ├── auth_repository.dart
│   │   │   └── auth_local_storage.dart
│   │   ├── domain/
│   │   │   ├── user_model.dart
│   │   │   └── auth_state.dart
│   │   └── presentation/
│   │       ├── splash_screen.dart
│   │       ├── login_screen.dart
│   │       ├── register_screen.dart
│   │       └── recovery_screen.dart
│   ├── calendar/
│   │   ├── data/
│   │   │   ├── event_repository.dart
│   │   │   └── period_repository.dart
│   │   ├── domain/
│   │   │   ├── event_model.dart
│   │   │   ├── period_model.dart
│   │   │   └── recurrence_model.dart
│   │   └── presentation/
│   │       ├── calendar_screen.dart
│   │       ├── event_form_screen.dart
│   │       ├── event_detail_screen.dart
│   │       ├── period_detail_screen.dart
│   │       └── widgets/
│   │           ├── event_tile.dart
│   │           ├── period_band.dart
│   │           ├── week_view.dart
│   │           ├── month_view.dart
│   │           ├── list_view.dart
│   │           └── calendar_header.dart
│   ├── groups/
│   │   ├── data/
│   │   │   └── group_repository.dart
│   │   ├── domain/
│   │   │   └── group_model.dart
│   │   └── presentation/
│   │       ├── groups_screen.dart
│   │       ├── group_form_screen.dart
│   │       ├── group_detail_screen.dart
│   │       └── invite_members_screen.dart
│   ├── notifications/
│   │   ├── data/
│   │   │   └── notification_repository.dart
│   │   ├── domain/
│   │   │   ├── notification_model.dart
│   │   │   └── notification_preferences_model.dart
│   │   └── presentation/
│   │       ├── notifications_screen.dart
│   │       └── notification_preferences_screen.dart
│   ├── profile/
│   │   └── presentation/
│   │       ├── profile_screen.dart
│   │       ├── edit_profile_screen.dart
│   │       └── settings_screen.dart
│   └── shared/
│       └── modals/
│           ├── create_chooser_sheet.dart
│           ├── recurrence_picker_sheet.dart
│           ├── color_picker_sheet.dart
│           ├── notif_rule_picker_sheet.dart
│           ├── user_search_sheet.dart
│           └── event_response_dialog.dart
├── router.dart                          ← Configuration go_router
└── main.dart
```

---

## 11. Structure backend FastForge

### 11.1. Configuration du préfixe `/api/`

```python
# main.py
from fastapi import FastAPI
from app.api.router import api_router

app = FastAPI(title="Kifekwa?", version="1.0.0")
app.include_router(api_router, prefix="/api")
```

```python
# app/api/router.py
from fastapi import APIRouter
from app.api.endpoints import auth, events, periods, groups, notifications, users

api_router = APIRouter()
api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(events.router, prefix="/events", tags=["events"])
api_router.include_router(periods.router, prefix="/periods", tags=["periods"])
api_router.include_router(groups.router, prefix="/groups", tags=["groups"])
api_router.include_router(notifications.router, prefix="/notifications", tags=["notifications"])
api_router.include_router(users.router, prefix="/users", tags=["users"])
```

### 11.2. Arborescence backend

```
app/
├── main.py                          ← FastAPI app + prefix /api
├── api/
│   ├── router.py
│   └── endpoints/
│       ├── auth.py
│       ├── events.py
│       ├── periods.py
│       ├── groups.py
│       ├── notifications.py
│       └── users.py
├── models/
│   ├── user.py                      ← User sans email
│   ├── event.py                     ← Event + NotifRule + RecurrenceRule
│   ├── period.py                    ← Period + PeriodCategory
│   ├── group.py
│   └── notification.py              ← Notification envoyée (log)
├── services/
│   ├── auth_service.py
│   ├── event_service.py
│   ├── period_service.py
│   ├── recurrence_service.py        ← Moteur de calcul des récurrences
│   ├── notification_scheduler.py    ← APScheduler logic
│   ├── push_service.py              ← Firebase Admin SDK
│   └── group_service.py
├── core/
│   ├── config.py                    ← Settings Pydantic
│   ├── security.py                  ← JWT utils
│   └── database.py                  ← MongoDB + Beanie init
└── schemas/
    ├── auth_schemas.py
    ├── event_schemas.py
    ├── period_schemas.py
    ├── recurrence_schemas.py
    └── notification_schemas.py
```

---

## 12. Communication Flutter ↔ FastForge

### 12.1. API Client Flutter

```dart
class ApiClient {
  static const String baseUrl = "https://api.kifekwa.app/api";
  late final Dio _dio;

  ApiClient() {
    _dio = Dio(BaseOptions(
      baseUrl: baseUrl,
      connectTimeout: const Duration(seconds: 10),
      receiveTimeout: const Duration(seconds: 10),
      headers: {'Content-Type': 'application/json'},
    ));
    _dio.interceptors.add(AuthInterceptor());
    _dio.interceptors.add(ErrorInterceptor());
  }
}
```

### 12.2. CORS côté FastForge

```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:8080",
        "https://kifekwa.app",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

### 12.3. Gestion des plateformes

| Plateforme | Push notifications | Stockage tokens | Particularités |
|---|---|---|---|
| Android | FCM via firebase_messaging | flutter_secure_storage (Keystore) | Background service |
| iOS | APNS via FCM bridge | flutter_secure_storage (Keychain) | Permissions notif à demander |
| Web | FCM Web Push | Encrypted localStorage | Service Worker requis |
| Desktop | flutter_local_notifications | flutter_secure_storage | Polling ou WebSocket |

---

## 13. Fonctionnalités par version

### v1.0 — MVP

- [ ] Authentification pseudo + mot de passe (sans email)
- [ ] Code de récupération de compte
- [ ] CRUD événements complet (ponctuel et récurrent)
- [ ] Système de récurrence complet (daily, weekly, monthly, yearly + interval)
- [ ] CRUD périodes (vacances scolaires, sprints, examens...)
- [ ] Vue calendrier semaine + mois + liste avec events + periods superposés
- [ ] Système de notifications d'événement (offset minutes)
- [ ] Préférences de notification par utilisateur (rappels par défaut, heure fixe, quiet hours)
- [ ] Groupes (création, ajout de membres)
- [ ] Invitation par code
- [ ] Centre de notifications in-app
- [ ] Push notifications (FCM) pour mobile
- [ ] 17 écrans + 6 modales UI néo-brutalisme pastel
- [ ] Support mobile (Android + iOS)
- [ ] Support web

### v1.1 — Améliorations

- [ ] Support desktop (Windows, macOS, Linux)
- [ ] Modification/suppression d'une seule occurrence d'un récurrent
- [ ] Périodes prédéfinies importables (vacances scolaires par zone, jours fériés par pays)
- [ ] Vue agenda journalière
- [ ] Recherche d'événements et de périodes
- [ ] Thème sombre (néo-brutalisme sombre)
- [ ] Drag & drop d'événements sur le calendrier

### v2.0 — Avancé

- [ ] WebSocket temps réel (sync live des événements)
- [ ] Partage de calendrier public (lecture seule)
- [ ] Export ICS / import Google Calendar
- [ ] Pièces jointes sur les événements
- [ ] Modèles d'événements réutilisables
- [ ] Statistiques de participation

---

## 14. Sécurité

### 14.1. Backend

L'authentification repose sur JWT avec un access token de courte durée (30 min) et un refresh token de 7 jours. Les tokens révoqués sont stockés dans une blacklist Redis. Le rate limiting est configuré à 5 requêtes/minute sur les endpoints `/api/auth/*` et 100 requêtes/heure par utilisateur en global. La validation stricte via Pydantic v2 protège toutes les entrées. La protection contre les injections NoSQL est assurée par Beanie (pas de raw queries). Les headers de sécurité standard (HSTS, CSP, X-Frame-Options) sont activés.

### 14.2. Flutter

Les tokens sont stockés via `flutter_secure_storage` (Keystore Android, Keychain iOS). Aucun credential n'est stocké en clair. Le certificate pinning est recommandé pour la production. L'obfuscation Dart est activée en mode release.

---

## 15. Tests

### 15.1. Backend

Les tests unitaires utilisent pytest avec mongomock, visant une couverture supérieure à 80%. Les tests d'intégration utilisent httpx AsyncClient sur les endpoints. Les tests du scheduler vérifient la planification et le déclenchement correct des notifications.

### 15.2. Flutter

Les tests unitaires couvrent les modèles, repositories (mocks) et la logique métier. Les tests de widgets utilisent flutter_test pour chaque composant néo-brutaliste. Les tests d'intégration via integration_test valident les flux complets. Les golden tests vérifient la cohérence visuelle du thème Kifekwa?.

---

## 16. Déploiement

### 16.1. Backend (FastForge)

Le déploiement utilise un Dockerfile multi-stage conforme au CDC FastForge, avec un docker-compose intégrant MongoDB, Redis et FastAPI. Les variables d'environnement sont gérées via `.env`. Un reverse proxy Nginx ou Traefik est recommandé en production.

### 16.2. Flutter

Pour mobile, les builds APK/AAB (Android) et IPA (iOS) sont générés via `flutter build`. Pour le web, `flutter build web` produit un bundle déployable sur CDN ou serveur statique. Pour desktop, `flutter build windows/macos/linux` génère les exécutables. Le CI/CD utilise GitHub Actions avec Fastlane pour mobile et un déploiement web automatique.

---

## 17. Diagramme de flux — Notification d'un événement

```
Créateur crée un événement dans Kifekwa?
    │
    ├─→ Stockage Event en MongoDB
    │
    ├─→ Pour chaque NotifRule de l'événement :
    │       └─→ Calcul trigger_time = start - offset
    │           └─→ APScheduler.add_job(trigger_time)
    │
    └─→ Pour chaque utilisateur invité :
            └─→ Récupérer ses UserNotificationPreferences
                ├─→ Pour chaque default_reminder :
                │       └─→ APScheduler.add_job(start - reminder)
                └─→ Pour chaque custom_time_reminder :
                        └─→ APScheduler.add_job(event_day - days_before @ time)

    ═══════════════════════════════════════════════

    Au moment du trigger :
        ├─→ Vérifier que l'événement existe encore
        ├─→ Vérifier quiet_hours de l'utilisateur
        ├─→ Dédupliquer (pas deux notifs identiques)
        ├─→ Créer Notification en MongoDB (log)
        └─→ Envoyer push via FCM + notification in-app
```

---

## 18. Points d'attention et risques

| Risque | Mitigation |
|---|---|
| Sans email, pas de récupération classique | Code de récupération + reset admin |
| Sync notifications multi-device | Stockage notifications en base + marquage lu côté serveur |
| Desktop pas de push natif | Polling régulier ou WebSocket comme fallback |
| Flutter Web performances calendrier | Lazy loading, virtualisation des listes |
| Timezone utilisateurs différents | Stocker tout en UTC, convertir côté Flutter |
| APScheduler perte de jobs au redémarrage | Stockage jobs en MongoDB (jobstore persistent) |
| Montée en charge notifications | File de messages (Redis Queue) + workers dédiés en v2 |

---

*Kifekwa? — Qui fait quoi, quand, et avec qui. Ce cahier des charges définit une application complète de gestion d'événements avec notifications intelligentes, combinant Flutter pour l'universalité du frontend et FastForge pour la puissance du backend. Les 23 vues documentées constituent le socle fonctionnel de la v1.0.*