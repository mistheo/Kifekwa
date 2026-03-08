#!/bin/bash
# ============================================================================
# kifekwa - Development Docker Script
# ============================================================================

set -e

PROJECT_NAME="kifekwa"
COMPOSE_FILE="docker/docker-compose.dev.yml"

case "$1" in
    up)
        echo "Démarrage de l'environnement de développement..."
        docker-compose -f $COMPOSE_FILE up -d
        echo "Environnement démarré!"
        echo ""
        echo "Services disponibles:"
        echo "   - API: http://localhost:8000"
        echo "   - API Docs: http://localhost:8000/docs"
        echo "   - MongoDB Express: http://localhost:8081"
        echo "   - Redis Commander: http://localhost:8082"
        ;;

    down)
        echo "Arrêt de l'environnement..."
        docker-compose -f $COMPOSE_FILE down
        echo "Environnement arrêté!"
        ;;

    restart)
        echo "Redémarrage de l'environnement..."
        docker-compose -f $COMPOSE_FILE restart
        echo "Environnement redémarré!"
        ;;

    logs)
        docker-compose -f $COMPOSE_FILE logs -f ${2:-api}
        ;;

    shell)
        shift
        if [ "$1" = "-c" ]; then
            shift
            docker-compose -f $COMPOSE_FILE exec -T api /bin/bash -c "$*"
        else
            docker-compose -f $COMPOSE_FILE exec api /bin/bash
        fi
        ;;

    clean)
        echo "Nettoyage complet..."
        docker-compose -f $COMPOSE_FILE down -v
        echo "Nettoyage terminé!"
        ;;

    rebuild)
    echo "Reconstruction des containers..."
    docker-compose -f $COMPOSE_FILE build --no-cache
    docker-compose -f $COMPOSE_FILE up -d
    echo "Containers reconstruits et démarrés!"
    ;;

    rebuild-all)
        echo "⚠️  ATTENTION: Suppression de tous les volumes et reconstruction complète..."
        read -p "Êtes-vous sûr? Cette action supprimera toutes les données. (y/N) " -n 1 -r
        echo
        if [[ $REPLY =~ ^[Yy]$ ]]; then
            docker-compose -f $COMPOSE_FILE down -v --remove-orphans
            docker-compose -f $COMPOSE_FILE build --no-cache
            docker-compose -f $COMPOSE_FILE up -d
            echo "Reconstruction complète terminée!"
        else
            echo "Opération annulée."
        fi
        ;;

    *)
        echo "Usage: $0 {up|down|restart|logs|shell|clean|rebuild|rebuild-all}"
        exit 1
        ;;
esac
