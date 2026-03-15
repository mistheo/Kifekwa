# Roadmap Kifekwa?

## Plan d'implémentation complet — v1.0 MVP

**Durée estimée** : 20 sprints (5 mois, sprints de 1 semaine)
**Total tâches** : 156
**Total Epics** : 20
**Légende** : 🔧 Backend — 🎨 Frontend Flutter — 🔗 Intégration — 🧪 Tests

---

## Vue d'ensemble des phases

| Phase | Sprints | Epics | Tâches | Focus |
|---|---|---|---|---|
| Phase 0 — Setup & Infrastructure | 0-1 | 2 | 16 | Projets, Docker, CI/CD |
| Phase 1 — Design System Kifekwa? | 2-3 | 2 | 14 | Theme, widgets néo-brutalistes |
| Phase 2 — Authentification | 4-6 | 3 | 22 | JWT, register/login, écrans auth |
| Phase 3 — Événements | 7-9 | 3 | 24 | CRUD events, calendrier, formulaire |
| Phase 4 — Récurrence | 10 | 1 | 8 | RecurrenceRule, moteur d'occurrences |
| Phase 5 — Périodes | 11 | 1 | 10 | CRUD periods, affichage calendrier |
| Phase 6 — Groupes | 12-13 | 2 | 16 | CRUD groupes, invitations, écrans |
| Phase 7 — Notifications | 14-16 | 3 | 22 | Scheduler, FCM, préférences, inbox |
| Phase 8 — Profil & Réglages | 17 | 1 | 8 | Profil, settings, écrans |
| Phase 9 — Sécurité & Performance | 18 | 1 | 8 | Rate limiting, CORS, optimisations |
| Phase 10 — Tests & Polish | 19-20 | 1 | 8 | Couverture, E2E, release |

---

## PHASE 0 — SETUP & INFRASTRUCTURE (Sprints 0-1)

### EPIC-0.1 : Setup Backend FastForge (Sprint 0)

- [x] **🔧 BACK-001 : Initialiser le projet backend** (2 SP)
  - Créer l'arborescence `app/`, `api/`, `models/`, `services/`, `core/`, `schemas/`
  - Fichiers `__init__.py` dans chaque module
  - Fichier `main.py` avec `FastAPI(title="Kifekwa?", version="1.0.0")`
  - Router principal avec `app.include_router(api_router, prefix="/api")`

- [x] **🔧 BACK-002 : Configuration des dépendances** (2 SP)
  - `requirements.txt` : FastAPI, Beanie, Pydantic v2, PyJWT, passlib, bcrypt, APScheduler, firebase-admin, slowapi
  - `requirements-dev.txt` : pytest, httpx, mongomock, ruff, black, mypy, pytest-cov

- [x] **🔧 BACK-003 : Configuration Pydantic Settings** (3 SP)
  - `core/config.py` : classe `Settings(BaseSettings)` avec toutes les variables d'environnement
  - `.env.example` documenté avec toutes les clés
  - Validation au startup avec messages d'erreur clairs

- [x] **🔧 BACK-004 : Connexion MongoDB + Beanie** (3 SP)
  - `core/database.py` : connexion async MongoDB via motor
  - `init_beanie()` dans le lifespan de FastAPI
  - Health check `/api/health`

- [x] **🔧 BACK-005 : Connexion Redis** (2 SP)
  - Client Redis async (aioredis)
  - Helper `get_redis()` pour injection de dépendance
  - Test de connexion au startup

- [x] **🔧 BACK-006 : Docker & docker-compose** (3 SP)
  - `Dockerfile` multi-stage (builder + runtime)
  - `docker-compose.yml` avec MongoDB, Redis, FastForge
  - Volumes pour persistence des données
  - Health checks sur chaque service

- [x] **🔧 BACK-007 : Middleware CORS** (1 SP)
  - Configuration CORS dans `main.py` pour Flutter Web (localhost:3000, localhost:8080, kifekwa.app)
  - `allow_credentials=True`, `allow_methods=["*"]`

### EPIC-0.2 : Setup Frontend Flutter (Sprint 1)

- [x] **🎨 FRONT-001 : Initialiser le projet Flutter** (2 SP)
  - `flutter create kifekwa` avec support web, Android, iOS
  - Arborescence `lib/core/`, `lib/features/`, `lib/router.dart`
  - Configuration `pubspec.yaml` avec toutes les dépendances

- [x] **🎨 FRONT-002 : Dépendances Flutter** (2 SP)
  - Riverpod 2.x, Dio, go_router, flutter_secure_storage
  - table_calendar, intl, firebase_messaging, flutter_local_notifications
  - google_fonts (Syne + Space Mono)

- [x] **🎨 FRONT-003 : Configuration Dio + API Client** (3 SP)
  - `core/network/api_client.dart` : Dio instance avec baseUrl `/api/`
  - `core/network/api_endpoints.dart` : constantes pour toutes les routes
  - `core/network/api_interceptors.dart` : intercepteur d'erreurs basique (sans auth pour l'instant)

- [x] **🎨 FRONT-004 : Configuration go_router** (3 SP)
  - `router.dart` : toutes les routes déclarées (auth, main/tabs, détails, formulaires)
  - Guard d'authentification (redirect vers /login si pas de token)
  - Shell route pour la bottom navigation avec les 4 onglets

- [x] **🎨 FRONT-005 : Stockage sécurisé** (2 SP)
  - `core/storage/secure_storage.dart` : wrapper autour de flutter_secure_storage
  - Méthodes `saveTokens()`, `getAccessToken()`, `getRefreshToken()`, `clearTokens()`

- [ ] **🔗 INFRA-001 : CI/CD GitHub Actions** (3 SP)
  - Workflow Flutter on tag => create une released: analyze, build apk, ios, desktop et web
  - Déclenchement sur push main/develop et PR

- [ ] **🔗 INFRA-002 : Git, .gitignore, README** (1 SP)
  - Repository Git avec branches main/develop
  - `.gitignore` backend + Flutter
  - README avec quickstart, architecture, screenshots placeholder

---

## PHASE 1 — DESIGN SYSTEM KIFEKWA? (Sprints 2-3)

### EPIC-1.1 : Theme & Fondations (Sprint 2)

- [x] **🎨 FRONT-006 : Palette de couleurs** (2 SP)
  - `core/theme/app_colors.dart` : toutes les couleurs pastel du CDC (cream, lavender, pink, hotPink, skyBlue, mint, sage, peach, lemon, coral, lilac, border, shadow, success, warning, error)

- [x] **🎨 FRONT-007 : ThemeData global** (3 SP)
  - `core/theme/app_theme.dart` : ThemeData Flutter avec polices Syne (titres) et Space Mono (body)
  - Couleurs par défaut, tailles de texte, arrondis, paddings standards
  - `core/theme/neo_brutal_theme.dart` : constantes néo-brutalistes (borderWidth, shadowOffset, borderRadius)

- [x] **🎨 FRONT-008 : NeoCard widget** (2 SP)
  - `core/widgets/neo_card.dart` : bordure 2.5px, border-radius 12px, ombre décalée 4px
  - Support cliquable avec animation pressed (ombre réduite à 1px, translate 2px)
  - Paramètres : color, child, onClick, style

- [x] **🎨 FRONT-009 : NeoButton widget** (2 SP)
  - `core/widgets/neo_button.dart` : versions standard et small
  - États : normal, pressed, disabled (opacity 0.5)
  - Mode fullWidth

- [x] **🎨 FRONT-010 : NeoInput + NeoTextarea** (2 SP)
  - `core/widgets/neo_text_field.dart` : bordure 2px, border-radius 8px, ombre 3px
  - Label intégré en Space Mono bold 13px
  - Support des types text, password, date, time

- [x] **🎨 FRONT-011 : NeoChip widget** (1 SP)
  - `core/widgets/neo_chip.dart` : border-radius 20px, état sélectionné/non sélectionné
  - Mode small pour les grilles compactes

### EPIC-1.2 : Widgets avancés (Sprint 3)

- [x] **🎨 FRONT-012 : NeoToggle widget** (2 SP)
  - `core/widgets/neo_toggle.dart` : groupe de boutons segmentés
  - Option active colorée, séparateurs entre les options

- [x] **🎨 FRONT-013 : NeoFAB widget** (1 SP)
  - `core/widgets/neo_fab.dart` : 56×56px, border-radius 16px, fond hotPink
  - Position fixe bottom-right, animation pressed

- [x] **🎨 FRONT-014 : BottomSheet + NeoDialog** (3 SP)
  - `core/widgets/bottom_sheet.dart` : overlay flouté, panel depuis le bas, handle central, fond cream, border-radius top 20px
  - `core/widgets/neo_dialog.dart` : overlay flouté, carte centrée style neo
  - Animations d'entrée/sortie

- [x] **🎨 FRONT-015 : Badge widget** (1 SP)
  - `core/widgets/badge.dart` : pastille coral positionnée top-right
  - Compte en Space Mono 10px bold

- [x] **🎨 FRONT-016 : BackHeader + SectionTitle** (1 SP)
  - `core/widgets/back_header.dart` : bouton retour + titre Syne 22px + action droite optionnelle
  - `core/widgets/section_title.dart` : Space Mono 14px bold

- [x] **🎨 FRONT-017 : Bottom Navigation** (3 SP)
  - 4 onglets : Agenda (📅), Groupes (👥), Notifs (🔔), Profil (👤)
  - Badge compteur sur Notifs
  - Indicateur hotPink sous l'onglet actif
  - Bordure supérieure 3px, fond blanc

- [x] **🧪 TEST-001 : Golden tests design system** (2 SP)
  - Golden test pour chaque widget néo-brutaliste
  - Vérification du rendu avec différentes couleurs et états

---

## PHASE 2 — AUTHENTIFICATION (Sprints 4-6)

### EPIC-2.1 : Auth Backend (Sprint 4)

- [x] **🔧 BACK-008 : Modèle User (sans email)** (3 SP)
  - `models/user.py` : héritage BaseFastForgeDocument
  - Champs : username (unique, regex validation), hashed_password, display_name, role, recovery_code_hash
  - Champs : notification_preferences (embedded), device_tokens (list)
  - Index unique sur username

- [x] **🔧 BACK-009 : Service hashing bcrypt** (2 SP)
  - `core/security.py` : `hash_password()`, `verify_password()`
  - Coût bcrypt configurable via env

- [x] **🔧 BACK-010 : Service JWT** (3 SP)
  - `core/security.py` : `create_access_token()`, `create_refresh_token()`, `verify_token()`
  - Claims : user_id, username, role, exp, iat
  - Gestion des erreurs TokenExpired, TokenInvalid

- [x] **🔧 BACK-011 : Blacklist Redis** (2 SP)
  - `core/security.py` : `add_to_blacklist()`, `is_blacklisted()`
  - TTL aligné sur l'expiration du token

- [x] **🔧 BACK-012 : Schémas auth Pydantic** (2 SP)
  - `schemas/auth_schemas.py` : RegisterRequest, LoginRequest, TokenResponse, RecoverRequest, UserResponse, UserUpdateRequest

### EPIC-2.2 : Endpoints Auth (Sprint 5)

- [x] **🔧 BACK-013 : POST /api/auth/register** (3 SP)
  - Validation unicité username
  - Hashing password + génération recovery_code (8 chars, affiché une seule fois)
  - Hash du recovery_code stocké en base, code en clair renvoyé dans la réponse
  - Création User en MongoDB

- [x] **🔧 BACK-014 : POST /api/auth/login** (2 SP)
  - Vérification username + password
  - Génération access_token + refresh_token
  - Réponse : tokens + user info

- [x] **🔧 BACK-015 : POST /api/auth/logout** (1 SP)
  - Extraction du token depuis le header
  - Ajout à la blacklist Redis

- [x] **🔧 BACK-016 : POST /api/auth/refresh** (2 SP)
  - Validation du refresh_token
  - Vérification blacklist
  - Génération d'un nouveau access_token

- [x] **🔧 BACK-017 : GET + PATCH /api/auth/me** (2 SP)
  - GET : retourne le profil de l'utilisateur connecté
  - PATCH : mise à jour display_name, password (avec vérification ancien mdp)

- [x] **🔧 BACK-018 : POST /api/auth/recover** (2 SP)
  - Vérification username + recovery_code (hash comparison)
  - Reset du password
  - Génération d'un nouveau recovery_code

- [x] **🔧 BACK-019 : Middleware JWT + Dependency** (3 SP)
  - Middleware extraction token depuis header Authorization
  - Vérification validité + blacklist
  - Dependency FastAPI `get_current_user()` injectable

- [x] **🧪 TEST-002 : Tests intégration auth** (3 SP)
  - Workflow complet register → login → requête → refresh → logout
  - Tests erreurs : username dupliqué, mauvais password, token expiré, token blacklisté
  - Test recovery code

### EPIC-2.3 : Écrans Auth Flutter (Sprint 6)

- [x] **🎨 FRONT-018 : SplashScreen** (2 SP)
  - Logo K? centré dans NeoCard hotPink (100×100)
  - Animation points de chargement
  - Vérification token stocké → navigation login ou calendar

- [x] **🎨 FRONT-019 : LoginScreen** (3 SP)
  - Logo K? compact (64px), titre "Connexion", sous-titre
  - NeoInput pseudo + password
  - NeoButton "Se connecter" (skyBlue, fullWidth)
  - Liens vers register et recovery
  - Appel API login, stockage tokens, navigation

- [x] **🎨 FRONT-020 : RegisterScreen (2 étapes)** (3 SP)
  - Étape 1 : formulaire pseudo + display_name + password, NeoButton "Créer mon compte" (mint)
  - Étape 2 : NeoCard warning avec code de récupération en gros (Space Mono 28px), avertissement, NeoButton "J'ai noté mon code ✓" (success)
  - Appel API register, affichage code depuis la réponse

- [x] **🎨 FRONT-021 : RecoveryScreen** (2 SP)
  - NeoInput code de récupération + nouveau mot de passe
  - NeoButton "Réinitialiser" (peach, fullWidth)
  - Appel API recover, navigation vers login

- [x] **🎨 FRONT-022 : AuthInterceptor Dio** (3 SP)
  - Injection automatique du Bearer token dans chaque requête
  - Interception 401 → tentative refresh → relance requête originale
  - Si refresh échoue → clear tokens → navigation login

- [ ] **🧪 TEST-003 : Tests widgets auth** (2 SP)
  - Tests unitaires des écrans auth (render, interactions)
  - Tests du AuthInterceptor avec mocks

---

## PHASE 3 — ÉVÉNEMENTS (Sprints 7-9)

### EPIC-3.1 : Events Backend (Sprint 7)

- [x] **🔧 BACK-020 : Modèle Event** (3 SP)
  - `models/event.py` : héritage BaseFastForgeDocument avec @crud_model
  - Champs complets : title, description, start_datetime, end_datetime, all_day, location, color, recurrence, invited_users, invited_groups, notification_rules, status
  - Sous-modèles : NotifRule, EventStatus

- [x] **🔧 BACK-021 : Schémas Event Pydantic** (2 SP)
  - `schemas/event_schemas.py` : EventCreate, EventUpdate, EventResponse, EventListResponse
  - Validation start < end, couleur hex valide

- [x] **🔧 BACK-022 : Service Event** (3 SP)
  - `services/event_service.py` : create, get, list, update, delete
  - Filtrage par date range, par groupe, par utilisateur invité
  - Soft delete
  - Attribution automatique owner_id

- [x] **🔧 BACK-023 : Endpoints Events CRUD** (3 SP)
  - GET /api/events (avec query params : start_date, end_date, group_id)
  - POST /api/events
  - GET /api/events/{public_id}
  - PATCH /api/events/{public_id} (owner only)
  - DELETE /api/events/{public_id} (owner only)
  - GET /api/events/range

- [x] **🔧 BACK-024 : Endpoints invitations + réponses** (2 SP)
  - POST /api/events/{id}/invite : ajouter des users/groups aux invités
  - POST /api/events/{id}/respond : body `{ response: "accept" | "decline" | "maybe" }`, default = "maybe"
  - Stockage des réponses dans un sous-document

- [ ] **🧪 TEST-004 : Tests Events** (3 SP)
  - CRUD complet, filtres par date, permissions owner
  - Invitations et réponses
  - Soft delete

### EPIC-3.2 : CalendarScreen Flutter (Sprint 8)

- [x] **🎨 FRONT-023 : CalendarScreen — Header** (2 SP)
  - Mois en Syne 28px + année en Space Mono
  - Boutons ← / Aujourd'hui (peach) / → (+ animations btn poussé quand appuyé sur "ajd" et sur les fleches) 
  - NeoToggle Semaine / Mois / Liste (+ laissé comme si le btn etait enfoncé quand un toggle est séléctionné)

- [x] **🎨 FRONT-024 : CalendarScreen — Vue Semaine** (3 SP)
  - Grille 7 colonnes avec labels jours (L, M, M...) et numéros
  - Jour courant en hotPink
  - Liste des événements en NeoCards colorées (heure, titre, lieu, icône ↻)
  - Tap → EventDetailScreen

- [x] **🎨 FRONT-025 : CalendarScreen — Vue Mois** (3 SP)
  - NeoCard blanc avec grille 7×6
  - Points colorés sur les jours avec événements
  - Fond teinté pour les jours couverts par des périodes
  - Jour courant encadré hotPink

- [x] **🎨 FRONT-026 : CalendarScreen — Vue Liste** (2 SP)
  - Liste chronologique mélangée events + periods
  - Events : point couleur + jour + heure + titre + icône ↻
  - Periods : fond teinté + 📌 + titre + plage dates

- [x] **🎨 FRONT-027 : Event Repository + Riverpod** (3 SP)
  - `features/calendar/data/event_repository.dart` : appels API via Dio
  - Providers Riverpod : eventsProvider (par date range), eventDetailProvider
  - Gestion des états loading/error/data

- [x] **🎨 FRONT-028 : CreateChooserSheet** (1 SP)
  - BottomSheet "Que voulez-vous créer ?"
  - Deux NeoCards : Événement (📅, skyBlue) / Période (📌, peach)
  - Navigation vers EventFormScreen avec le bon toggle

### EPIC-3.3 : EventFormScreen + EventDetailScreen (Sprint 9)

- [x] **🎨 FRONT-029 : EventFormScreen — Structure** (3 SP)
  - BackHeader "Nouveau" / "Modifier"
  - NeoToggle Événement / Période (hotPink) en haut
  - Sections conditionnelles selon le type sélectionné
  - Mode edit : pré-remplissage des champs depuis editData

- [x] **🎨 FRONT-030 : EventFormScreen — Sections Event** (3 SP)
  - Section infos : titre, description, lieu
  - Section date/heure : toggle "Toute la journée", pickers date + time
  - Section invitations : liste chips invités + bouton "+ Inviter" → UserSearchSheet
  - Section notifications : liste règles + bouton "+ Rappel" → NotifRulePickerSheet

- [x] **🎨 FRONT-031 : EventFormScreen — Section couleur + sauvegarde** (2 SP)
  - Section couleur : prévisualisation + tap → ColorPickerSheet
  - NeoButton fullWidth success "Créer l'événement" / "Enregistrer"
  - Appel API POST ou PATCH, navigation retour

- [x] **🎨 FRONT-032 : ColorPickerSheet** (1 SP)
  - Grille 5×2 des 10 couleurs pastel
  - Couleur sélectionnée avec bordure 3px + ombre
  - Tap → sélection + fermeture

- [x] **🎨 FRONT-033 : NotifRulePickerSheet** (2 SP)
  - Section "Quand ?" : NeoChips 5 min / 15 min / 30 min / 1h / 2h / 1 jour (peach)
  - Section "À qui ?" : NeoChips Tous / Groupes / Sélection User
  - NeoButton "Ajouter le rappel ✓"

- [x] **🎨 FRONT-034 : UserSearchSheet** (2 SP)
  - NeoInput recherche
  - Liste filtrée : avatar rond + nom + @username
  - Tap ajoute à la liste des invités

- [x] **🎨 FRONT-035 : EventDetailScreen** (3 SP)
  - BackHeader + bouton édition ✏️
  - NeoCard principal (couleur event) : titre, badge récurrent, date, heure, lieu, badge statut
  - Section description (conditionnelle)
  - Section invités avec avatars et badges réponse
  - Section rappels configurés
  - Boutons Répondre (skyBlue) + Supprimer (error)

- [ ] **🎨 FRONT-036 : EventResponseDialog** (1 SP)
  - NeoDialog "Votre réponse"
  - 3 NeoButtons : Accepter (success), Peut-être (warning), Refuser (error)
  - Appel API respond

---

## PHASE 4 — RÉCURRENCE (Sprint 10)

### EPIC-4.1 : Système de récurrence complet

- [x] **🔧 BACK-025 : Modèle RecurrenceRule** (2 SP)
  - `models/event.py` : RecurrenceFrequency, MonthlyMode, RecurrenceRule (BaseModel)
  - Tous les champs : frequency, interval, days_of_week, monthly_mode, weekday_ordinal, end_date, max_occurrences, excluded_dates
  - Validation Pydantic : interval 1-365, cohérence des champs

- [x] **🔧 BACK-026 : Moteur de calcul des occurrences** (5 SP)
  - `services/recurrence_service.py` : `compute_occurrences(rule, start, range_start, range_end) → list[date]`
  - Support daily, weekly (avec days_of_week), monthly (day_of_month + weekday_of_month), yearly
  - Gestion interval, end_date, max_occurrences, excluded_dates
  - Optimisation : ne calculer que dans la plage demandée

- [x] **🔧 BACK-027 : Endpoint GET /api/events/range avec expansion** (3 SP)
  - Pour chaque événement récurrent dans la plage, calculer les occurrences
  - Renvoyer les occurrences comme des événements virtuels avec `is_occurrence: true` et `occurrence_date`
  - Fusionner avec les événements ponctuels et trier par date

- [x] **🔧 BACK-028 : Endpoints modification d'occurrence** (3 SP)
  - PATCH /api/events/{id}/occurrences/{date} : modifier une seule occurrence (stockage dans un sous-document `overrides`)
  - DELETE /api/events/{id}/occurrences/{date} : ajouter la date aux `excluded_dates`

- [x] **🎨 FRONT-037 : RecurrencePickerSheet** (3 SP)
  - Section fréquence : 4 NeoChips (Jour / Semaine / Mois / Année) en mint
  - Section intervalle : stepper − [ N ] + avec label dynamique ("Tous les 3 semaine(s)")
  - Section jours (si weekly) : 7 NeoChips L M M J V S D en skyBlue
  - Section fin : 3 NeoChips (Jamais / Jusqu'au… / Après N fois) en lavender
  - Bandeau résumé en temps réel en mint teinté
  - NeoButton "Confirmer ✓"

- [ ] **🎨 FRONT-038 : Intégration récurrence dans EventFormScreen** (2 SP)
  - Section récurrence : NeoChip toggle Activée / Non
  - Si activé, bandeau résumé cliquable ouvrant RecurrencePickerSheet
  - Icône ↻ sur les event tiles du calendrier

- [ ] **🧪 TEST-005 : Tests récurrence** (3 SP)
  - Tests unitaires du moteur d'occurrences : daily, weekly, monthly, yearly, avec interval, end_date, max_occurrences, excluded_dates
  - Tests intégration : /api/events/range avec expansion récurrences
  - Tests modification/suppression d'occurrence

- [ ] **🧪 TEST-006 : Tests Flutter récurrence** (1 SP)
  - Test widget RecurrencePickerSheet
  - Test du résumé textuel dynamique

---

## PHASE 5 — PÉRIODES (Sprint 11)

### EPIC-5.1 : CRUD Periods complet

- [x] **🔧 BACK-029 : Modèle Period** (2 SP)
  - `models/period.py` : héritage BaseFastForgeDocument avec @crud_model
  - Champs : title, description, start_date, end_date, color, category, visibility, shared_with_groups, recurrence
  - PeriodCategory enum

- [x] **🔧 BACK-030 : Schémas Period Pydantic** (1 SP)
  - PeriodCreate, PeriodUpdate, PeriodResponse
  - Validation start_date <= end_date

- [x] **🔧 BACK-031 : Service + Endpoints Periods** (3 SP)
  - `services/period_service.py` : CRUD + filtres date range + catégorie
  - Tous les endpoints /api/periods (GET list, POST, GET detail, PATCH, DELETE, GET range)
  - Visibilité : periods shared filtrées selon les groupes de l'utilisateur

- [x] **🎨 FRONT-039 : EventFormScreen — Sections Période** (2 SP)
  - Quand toggle = "Période" : masquer lieu, heure, invitations, notifications
  - Afficher : date début/fin (jours entiers), catégorie (NeoChips), visibilité (Privé / Partagé)

- [x] **🎨 FRONT-040 : PeriodDetailScreen** (2 SP)
  - BackHeader "Période" + bouton édition ✏️
  - NeoCard principal (couleur période) : titre, plage dates, badge catégorie
  - NeoButton "Supprimer la période" (error)

- [x] **🎨 FRONT-041 : Bannières périodes sur CalendarScreen** (2 SP)
  - Détection des périodes chevauchant la plage visible
  - Bandeaux colorés semi-transparents avec 📌, titre, dates
  - Tap → PeriodDetailScreen

- [x] **🎨 FRONT-042 : Period Repository + Riverpod** (2 SP)
  - `features/calendar/data/period_repository.dart` : appels API
  - Provider periodsProvider (par date range)
  - Fusion avec events dans le CalendarScreen

- [ ] **🎨 FRONT-043 : Intégration periods dans vues Mois + Liste** (2 SP)
  - Vue Mois : fond teinté sur les jours couverts par une période
  - Vue Liste : entrées période avec fond teinté + 📌

- [ ] **🧪 TEST-007 : Tests Periods** (2 SP)
  - CRUD backend + filtres + visibilité
  - Tests widgets Flutter (PeriodDetailScreen, sections formulaire)

- [ ] **🧪 TEST-008 : Test intégration Calendar** (2 SP)
  - Test rendu calendrier avec events + periods superposés
  - Test navigation CalendarScreen → détail event / détail period

---

## PHASE 6 — GROUPES (Sprints 12-13)

### EPIC-6.1 : Groups Backend (Sprint 12)

- [ ] **🔧 BACK-032 : Modèle Group** (2 SP)
  - `models/group.py` : héritage BaseFastForgeDocument
  - Champs : name, description, color, members (list[GroupMember]), is_public
  - GroupMember : user_id, role (admin/member), joined_at

- [ ] **🔧 BACK-033 : Schémas Group Pydantic** (1 SP)
  - GroupCreate, GroupUpdate, GroupResponse, GroupMemberAdd

- [ ] **🔧 BACK-034 : Service + Endpoints Groups** (3 SP)
  - `services/group_service.py` : CRUD + gestion membres
  - GET/POST/PATCH/DELETE /api/groups
  - POST /api/groups/{id}/members (ajouter)
  - DELETE /api/groups/{id}/members/{uid} (retirer)
  - Le créateur est automatiquement admin

- [ ] **🔧 BACK-035 : Système d'invitation par code** (3 SP)
  - POST /api/groups/{id}/invite → génère un code unique (GRP-XXXXXX, TTL 48h stocké en Redis)
  - POST /api/invites/join → body { code } → ajoute l'utilisateur au groupe
  - Codes à usage unique ou multi-usage (configurable)

- [ ] **🧪 TEST-009 : Tests Groups** (2 SP)
  - CRUD, ajout/retrait membres, permissions admin
  - Génération et utilisation codes d'invitation

### EPIC-6.2 : Écrans Groups Flutter (Sprint 13)

- [ ] **🎨 FRONT-044 : GroupsScreen** (2 SP)
  - Header "Groupes" + bouton "+ Nouveau" (mint)
  - Liste NeoCards colorées : nom, nb membres, avatars empilés des 3 premiers
  - Tap → GroupDetailScreen

- [ ] **🎨 FRONT-045 : GroupFormScreen (création + édition)** (2 SP)
  - BackHeader "Nouveau groupe" / "Modifier le groupe"
  - NeoInput nom, NeoTextarea description, section couleur → ColorPickerSheet
  - NeoButton fullWidth success

- [ ] **🎨 FRONT-046 : GroupDetailScreen** (3 SP)
  - BackHeader avec nom du groupe + bouton édition ✏️
  - NeoCard principal (couleur groupe) : nom, description
  - Section membres : header "Membres (N)" + bouton "+ Inviter" (mint), liste avec avatar + nom + badge rôle
  - NeoButton "Quitter le groupe" (error)

- [ ] **🎨 FRONT-047 : InviteMembersScreen** (3 SP)
  - BackHeader "Inviter des membres"
  - Section code (NeoCard lemon) : code GRP-XXXXXX en gros, texte explicatif
  - Section recherche (NeoCard blanc) : NeoInput + liste filtrée avec boutons "Inviter" (mint)

- [ ] **🎨 FRONT-048 : Group Repository + Riverpod** (2 SP)
  - `features/groups/data/group_repository.dart` : appels API
  - Providers : myGroupsProvider, groupDetailProvider
  - Gestion des invitations

- [ ] **🧪 TEST-010 : Tests Flutter Groups** (2 SP)
  - Tests widgets écrans groupes
  - Tests repository avec mocks

---

## PHASE 7 — NOTIFICATIONS (Sprints 14-16)

### EPIC-7.1 : Notification Backend — Scheduler (Sprint 14)

- [ ] **🔧 BACK-036 : Modèle Notification** (2 SP)
  - `models/notification.py` : id, user_id, title, body, type (reminder/response/group), event_id, read, created_at
  - Index sur user_id + read + created_at

- [ ] **🔧 BACK-037 : Schémas Notification Pydantic** (1 SP)
  - NotificationResponse, NotificationListResponse

- [ ] **🔧 BACK-038 : Endpoints Notifications** (2 SP)
  - GET /api/notifications (paginé, filtré par read)
  - PATCH /api/notifications/{id}/read
  - DELETE /api/notifications/{id}
  - POST /api/notifications/read-all (marquer toutes comme lues)

- [ ] **🔧 BACK-039 : APScheduler — Setup** (3 SP)
  - Configuration AsyncIOScheduler dans le lifespan FastAPI
  - MongoDBJobStore pour persistance des jobs au redémarrage
  - Logging des jobs planifiés/exécutés

- [ ] **🔧 BACK-040 : Scheduler — Planification événement** (5 SP)
  - `services/notification_scheduler.py` : `schedule_event_notifications(event)`
  - Pour chaque NotifRule : calcul trigger_time = start - offset → add_job
  - Pour chaque invité : récupérer UserNotificationPreferences → ajouter ses rappels par défaut + heure fixe
  - Dédoublonnage des instants identiques
  - Recalcul à chaque modification d'événement (replace_existing=True)

- [ ] **🔧 BACK-041 : Scheduler — Exécution notification** (3 SP)
  - `send_event_notification(event_id, rule)` : vérifier existence event, vérifier quiet_hours user, créer Notification en base, envoyer push

### EPIC-7.2 : Push Notifications FCM (Sprint 15)

- [ ] **🔧 BACK-042 : Firebase Admin SDK setup** (2 SP)
  - `services/push_service.py` : initialisation firebase_admin avec service account
  - Méthode `send_push(device_tokens, title, body, data)`

- [ ] **🔧 BACK-043 : Enregistrement device tokens** (2 SP)
  - PATCH /api/auth/me/device-token : body { token, platform }
  - Stockage dans User.device_tokens (liste de {token, platform, updated_at})
  - Nettoyage des tokens invalides au retour d'erreur FCM

- [ ] **🔧 BACK-044 : Intégration push dans le scheduler** (2 SP)
  - Au déclenchement d'une notification : récupérer device_tokens de l'utilisateur
  - Envoyer via FCM + stocker notification in-app en base
  - Gestion des erreurs FCM (token invalide, quota dépassé)

- [ ] **🎨 FRONT-049 : Firebase Messaging Flutter** (3 SP)
  - Configuration firebase_messaging (Android + iOS + Web)
  - Enregistrement du device token au login → PATCH /api/auth/me/device-token
  - Handling des messages foreground (afficher snackbar) + background (notification système)

- [ ] **🎨 FRONT-050 : flutter_local_notifications** (2 SP)
  - Configuration pour Android (channels) + iOS (permissions)
  - Affichage de notifications locales depuis les messages FCM foreground
  - Tap sur notification → navigation vers l'événement

### EPIC-7.3 : Écrans Notifications Flutter (Sprint 16)

- [ ] **🎨 FRONT-051 : NotificationsScreen** (3 SP)
  - Header "Notifications" + bouton "Tout lire" (lemon)
  - Liste NeoCards : fond teinté si non lue, icône type (⏰/✅/👥), texte, heure, point hotPink si non lue
  - Tap → EventDetailScreen (si lié à un event)

- [ ] **🎨 FRONT-052 : NotificationPreferencesScreen** (4 SP)
  - Section master toggle on/off (NeoChip success/error)
  - Section rappels par défaut : grille NeoChips sélectionnables (5 min, 15 min, 30 min, 1h, 2h, 1 jour) en peach, multi-sélection
  - Section rappels heure fixe : liste éditable (time picker + "jour même"/"Nj avant" + ×) + bouton "+ Ajouter" (lavender)
  - Section ne pas déranger : time pickers "De" et "À"
  - NeoButton "Enregistrer ✓" → PATCH /api/users/me/notification-preferences

- [ ] **🎨 FRONT-053 : Notification Repository + Riverpod** (2 SP)
  - `features/notifications/data/notification_repository.dart` : appels API
  - notificationsProvider, unreadCountProvider (pour le badge)
  - Polling régulier (30s) ou rafraîchissement au focus de l'onglet

- [ ] **🔧 BACK-045 : Endpoints préférences notification** (2 SP)
  - GET /api/users/me/notification-preferences → retourne UserNotificationPreferences
  - PATCH /api/users/me/notification-preferences → mise à jour partielle
  - Recalcul des notifications planifiées si les préférences changent

- [ ] **🧪 TEST-011 : Tests Notifications Backend** (3 SP)
  - Tests scheduler : planification, déclenchement, dédoublonnage
  - Tests endpoints notifications (CRUD, read, read-all)
  - Tests préférences (get, patch, impact sur scheduler)

- [ ] **🧪 TEST-012 : Tests Notifications Flutter** (2 SP)
  - Tests widgets NotificationsScreen, NotificationPreferencesScreen
  - Tests repository + providers

---

## PHASE 8 — PROFIL & RÉGLAGES (Sprint 17)

### EPIC-8.1 : Écrans Profil complets

- [ ] **🎨 FRONT-054 : ProfileScreen** (2 SP)
  - NeoCard lavender centré : avatar rond (initiale, Syne 28px, fond hotPink), nom, @username
  - Menu : 3 NeoCards blancs (Modifier profil ✏️ skyBlue, Préf. notifs 🔔 peach, Réglages ⚙️ mint)
  - Navigation vers les sous-écrans

- [ ] **🎨 FRONT-055 : EditProfileScreen** (2 SP)
  - BackHeader "Modifier le profil"
  - Section nom : NeoInput "Nom affiché"
  - Section password : NeoInput ancien mdp + NeoInput nouveau mdp
  - NeoButton "Enregistrer ✓" → PATCH /api/auth/me

- [ ] **🎨 FRONT-056 : SettingsScreen** (2 SP)
  - BackHeader "Réglages"
  - NeoCard "Thème sombre" + NeoChip "Bientôt" (désactivé)
  - NeoCard "Langue" : "Français"
  - NeoCard "Version" : "1.0.0"
  - NeoButton "Se déconnecter" (coral) → appel logout → navigation login

- [ ] **🎨 FRONT-057 : Badge compteur bottom nav** (1 SP)
  - Intégration du unreadCountProvider dans la BottomNav
  - Badge coral sur l'onglet Notifs avec le compte en temps réel

- [ ] **🧪 TEST-013 : Tests Profil** (1 SP)
  - Tests widgets ProfileScreen, EditProfileScreen, SettingsScreen
  - Test déconnexion (clear tokens + navigation)

---

## PHASE 9 — SÉCURITÉ & PERFORMANCE (Sprint 18)

### EPIC-9.1 : Sécurité & Optimisations

- [ ] **🔧 BACK-046 : Rate limiting** (2 SP)
  - slowapi configuré : 5/min sur /api/auth/*, 100/h global par utilisateur
  - Stockage des compteurs dans Redis

- [ ] **🔧 BACK-047 : Protection brute force** (2 SP)
  - Compteur de tentatives de login échouées par username et par IP
  - Blocage temporaire après 5 échecs (backoff exponentiel)
  - Déblocage automatique après le cooldown

- [ ] **🔧 BACK-048 : Headers de sécurité** (1 SP)
  - Middleware ajoutant HSTS, X-Frame-Options, X-Content-Type-Options, CSP
  - Configuration par environnement

- [ ] **🔧 BACK-049 : Validation entrées renforcée** (2 SP)
  - Sanitization des inputs textuels (title, description, etc.)
  - Protection XSS via échappement
  - Validation couleurs hex, dates cohérentes

- [ ] **🔧 BACK-050 : Index MongoDB optimisés** (2 SP)
  - Index composés sur events (owner_id + start_datetime + is_active)
  - Index sur periods (start_date + end_date + owner_id)
  - Index sur notifications (user_id + read + created_at)
  - Analyse avec explain() et optimisation

- [ ] **🔧 BACK-051 : Pagination cursor-based** (2 SP)
  - Pagination par curseur sur GET /api/events, /api/notifications
  - Réponse avec next_cursor pour la page suivante
  - Performance constante indépendamment du nombre total

- [ ] **🎨 FRONT-058 : Gestion erreurs globale** (2 SP)
  - ErrorInterceptor Dio : mapping des codes HTTP vers des messages utilisateur
  - Affichage d'un NeoCard coral en bas de l'écran pour les erreurs
  - Retry automatique sur erreurs réseau temporaires

- [ ] **🧪 TEST-014 : Tests sécurité** (2 SP)
  - Tests rate limiting, brute force protection
  - Tests injections (NoSQL, XSS)
  - Tests headers de sécurité

---

## PHASE 10 — TESTS & POLISH (Sprints 19-20)

### EPIC-10.1 : Qualité & Release

- [ ] **🧪 TEST-015 : Couverture backend > 80%** (3 SP)
  - Identification des zones non couvertes avec pytest-cov
  - Écriture des tests manquants
  - Validation couverture globale

- [ ] **🧪 TEST-016 : Tests end-to-end Flutter** (3 SP)
  - Flux auth : register → login → voir calendrier
  - Flux event : créer event → voir sur calendrier → voir détail → modifier → supprimer
  - Flux period : créer period → voir sur calendrier → supprimer
  - Flux groupe : créer groupe → inviter → voir détail
  - Flux notifs : recevoir notification → voir inbox → marquer lue

- [ ] **🧪 TEST-017 : Tests de charge backend** (2 SP)
  - Tests avec 100, 500, 1000 utilisateurs simulés
  - Validation temps de réponse < 200ms pour 95% des requêtes
  - Identification des bottlenecks

- [ ] **🔗 POLISH-001 : Code review & refactoring** (3 SP)
  - Review complet du code backend (ruff, mypy clean)
  - Review complet du code Flutter (dart analyze clean)
  - Vérification docstrings et type hints
  - Refactoring des zones complexes

- [ ] **🔗 POLISH-002 : Documentation** (3 SP)
  - README complet avec quickstart, architecture, screenshots
  - Documentation API (OpenAPI/Swagger auto-généré, enrichi)
  - Guide d'installation et déploiement
  - Guide des écrans Flutter avec descriptions

- [ ] **🔗 POLISH-003 : App icons + Splash natif** (2 SP)
  - Icône K? pour Android (adaptive icon), iOS, Web (favicon + PWA icons)
  - Splash screen natif Android + iOS (flutter_native_splash)
  - Metadata stores (titre, description, screenshots)

- [ ] **🔗 POLISH-004 : Build & Release v1.0** (2 SP)
  - Build web optimisé (`flutter build web --release`)
  - Build Android APK/AAB (`flutter build appbundle --release`)
  - Build iOS IPA (si machine macOS disponible)
  - Tag Git v1.0.0 + CHANGELOG.md

- [ ] **🔗 POLISH-005 : Docker production** (2 SP)
  - docker-compose.prod.yml avec secrets management
  - Health checks sur tous les services
  - Documentation déploiement production

---

## Récapitulatif par sprint

| Sprint | Phase | Focus principal | Tâches |
|---|---|---|---|
| 0 | Setup | Backend : projet, Docker, MongoDB, Redis | 7 |
| 1 | Setup | Flutter : projet, Dio, go_router, CI/CD | 9 |
| 2 | Design | Theme, NeoCard, NeoButton, NeoInput, NeoChip | 6 |
| 3 | Design | NeoToggle, NeoFAB, BottomSheet, Badge, BottomNav | 7 |
| 4 | Auth | Backend : User, JWT, bcrypt, blacklist, schémas | 5 |
| 5 | Auth | Backend : endpoints register/login/logout/refresh/recover/middleware | 8 |
| 6 | Auth | Flutter : SplashScreen, LoginScreen, RegisterScreen, RecoveryScreen, AuthInterceptor | 6 |
| 7 | Events | Backend : modèle Event, service, endpoints CRUD, invitations | 6 |
| 8 | Calendar | Flutter : CalendarScreen (semaine, mois, liste), repository, CreateChooserSheet | 6 |
| 9 | Events | Flutter : EventFormScreen, ColorPicker, NotifRulePicker, UserSearch, EventDetailScreen, EventResponseDialog | 8 |
| 10 | Récurrence | RecurrenceRule, moteur occurrences, expansion, RecurrencePickerSheet | 8 |
| 11 | Périodes | Backend CRUD + Flutter: PeriodDetailScreen, sections formulaire, bannières calendrier | 10 |
| 12 | Groupes | Backend : modèle, CRUD, invitations par code | 5 |
| 13 | Groupes | Flutter : GroupsScreen, GroupFormScreen, GroupDetailScreen, InviteMembersScreen | 6 |
| 14 | Notifs | Backend : modèle Notification, APScheduler, planification, exécution | 7 |
| 15 | Notifs | FCM setup (backend + Flutter), device tokens, push foreground/background | 5 |
| 16 | Notifs | Flutter : NotificationsScreen, NotificationPreferencesScreen, repository, tests | 6 |
| 17 | Profil | Flutter : ProfileScreen, EditProfileScreen, SettingsScreen, badge nav | 5 |
| 18 | Sécurité | Rate limiting, brute force, headers, validation, index, pagination | 8 |
| 19-20 | Polish | Couverture tests, E2E, charge, documentation, icons, builds, release | 8 |

---

## Dépendances critiques entre tâches

```
BACK-004 (MongoDB) ─────────┐
BACK-005 (Redis) ───────────┤
BACK-007 (CORS) ────────────┼──→ BACK-008 (User model) ──→ BACK-013 (register)
FRONT-003 (Dio) ────────────┘                               │
FRONT-005 (SecureStorage) ──→ FRONT-022 (AuthInterceptor) ──┘
                                        │
FRONT-006→017 (Design System) ──────────┼──→ FRONT-018→021 (Auth screens)
                                        │
BACK-020 (Event model) ────→ BACK-023 (Events CRUD) ──→ FRONT-027 (Event repo)
                                        │                    │
BACK-025 (RecurrenceRule) ──→ BACK-026 (Occurrences) ──→ BACK-027 (Range expansion)
                                                             │
BACK-032 (Group model) ────→ BACK-034 (Groups CRUD) ──→ FRONT-048 (Group repo)
                                        │
BACK-039 (APScheduler) ────→ BACK-040 (Planification) ──→ BACK-042 (FCM)
                                                             │
                                                    FRONT-049 (Firebase Flutter)
```

---

*Kifekwa? — Roadmap v1.0 MVP. 156 tâches réparties sur 20 sprints pour livrer une application complète avec 17 écrans, 6 modales, un backend FastForge complet, et un système de notifications intelligent.*



