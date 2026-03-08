#!/bin/bash
# ============================================================================
# kifekwa - Production Docker Script
# ============================================================================

set -e

COMPOSE_FILE="docker/docker-compose.yml"

case "$1" in
    up)
        echo "Démarrage en production..."
        docker-compose -f $COMPOSE_FILE up -d
        ;;
    
    down)
        docker-compose -f $COMPOSE_FILE down
        ;;
    
    logs)
        docker-compose -f $COMPOSE_FILE logs -f ${2:-api}
        ;;
    
    *)
        echo "Usage: $0 {up|down|logs}"
        exit 1
        ;;
esac