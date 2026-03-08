# ============================================================================
# kifekwa - MULTI-STAGE DOCKERFILE
# ============================================================================
# Stage 1: Builder - Installation des dépendances
# Stage 2: Runtime - Image optimisée pour production
# ============================================================================

# ============================================================================
# STAGE 1: BUILDER
# ============================================================================
FROM python:3.13-slim as builder

LABEL maintainer="kifekwa Team"
LABEL description="Builder stage for kifekwa API"

# Variables d'environnement pour optimisation
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Répertoire de travail
WORKDIR /build

# Installation des dépendances système nécessaires pour la compilation
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    g++ \
    libffi-dev \
    libssl-dev \
    && rm -rf /var/lib/apt/lists/*

# Copie des fichiers de dépendances
COPY requirements.txt .

# Installation des dépendances Python dans un environnement virtuel
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"
RUN pip install --upgrade pip setuptools wheel && \
    pip install -r requirements.txt

# ============================================================================
# STAGE 2: RUNTIME
# ============================================================================
FROM python:3.13-slim

LABEL maintainer="kifekwa Team"
LABEL description="Production runtime for kifekwa API"
LABEL version="1.0.0"

# Variables d'environnement
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PATH="/opt/venv/bin:$PATH" \
    APP_HOME=/app

# Créer utilisateur non-root pour sécurité
RUN groupadd -r kifekwa && useradd -r -g kifekwa kifekwa

# Répertoire de travail
WORKDIR $APP_HOME

# Installation des dépendances système runtime uniquement
RUN apt-get update && apt-get install -y --no-install-recommends \
    libmagic1 \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copie de l'environnement virtuel depuis le builder
COPY --from=builder /opt/venv /opt/venv

# Copie du code de l'application
COPY --chown=kifekwa:kifekwa ./app ./app
COPY --chown=kifekwa:kifekwa ./config ./config
COPY --chown=kifekwa:kifekwa ./setup ./setup

# Création des dossiers nécessaires
RUN mkdir -p /app/uploads /app/logs /app/static && \
    chown -R kifekwa:kifekwa /app

# Basculer sur l'utilisateur non-root
USER kifekwa

# Exposition du port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# Point d'entrée
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]