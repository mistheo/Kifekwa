# 🐳 Guide Docker kifekwa

## Développement

### Démarrage rapide
```bash
./scripts/docker-dev.sh up
```

### Services disponibles
- **API**: http://localhost:8000
- **Documentation**: http://localhost:8000/docs
- **MongoDB Express**: http://localhost:8081 (admin/admin)
- **Redis Commander**: http://localhost:8082

### Commandes utiles
```bash
# Logs de l'API
./scripts/docker-dev.sh logs api

# Shell dans le container
./scripts/docker-dev.sh shell

# Redémarrage
./scripts/docker-dev.sh restart

# Nettoyage complet
./scripts/docker-dev.sh clean
```

## Production

### Démarrage
```bash
./scripts/docker-prod.sh up
```

### Variables d'environnement requises
Voir `.env.example`
