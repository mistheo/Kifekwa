"""
Middleware de protection contre les attaques par force brute.

Ce module fournit un middleware qui vérifie automatiquement si un
utilisateur ou une IP est bloqué avant de traiter une requête.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from fastapi import HTTPException, Request, Response, status
from starlette.middleware.base import BaseHTTPMiddleware

from app.services.brute_force_protection import BruteForceProtectionService

if TYPE_CHECKING:
    from collections.abc import Callable

    import redis.asyncio as aioredis


class BruteForceMiddleware(BaseHTTPMiddleware):
    """
    Middleware pour vérifier le blocage par brute force.

    Ce middleware intercepte les requêtes vers les endpoints d'authentification
    et vérifie si l'utilisateur/IP est bloqué pour tentatives excessives.

    Attributes
    ----------
    redis_client : aioredis.Redis
        Client Redis pour le service de protection.
    protected_paths : list[str]
        Liste des chemins protégés (endpoints auth).

    Examples
    --------
    >>> from fastapi import FastAPI
    >>> import redis.asyncio as aioredis
    >>> app = FastAPI()
    >>> redis_client = await aioredis.from_url("redis://localhost")
    >>> app.add_middleware(BruteForceMiddleware, redis_client=redis_client)
    """

    def __init__(
        self,
        app: Callable,
        redis_client: aioredis.Redis,
        protected_paths: list[str] | None = None,
    ) -> None:
        """
        Initialize the brute force protection middleware.

        Parameters
        ----------
        app : Callable
            Application FastAPI.
        redis_client : aioredis.Redis
            Client Redis.
        protected_paths : list[str] | None
            Chemins protégés (défaut: ["/auth/login", "/auth/register"]).
        """
        super().__init__(app)
        self.redis_client = redis_client
        self.protected_paths = protected_paths or [
            "/auth/login",
            "/auth/register",
            "/api/auth/login",
            "/api/auth/register",
        ]
        self.service = BruteForceProtectionService(redis_client)

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """
        Traiter la requête et vérifier le blocage.

        Parameters
        ----------
        request : Request
            Requête HTTP.
        call_next : Callable
            Fonction pour passer au middleware suivant.

        Returns
        -------
        Response
            Réponse HTTP.

        Raises
        ------
        HTTPException
            Si l'utilisateur/IP est bloqué.
        """
        # Vérifier si le chemin est protégé
        if not self._is_protected_path(request.url.path):
            return await call_next(request)

        # Obtenir l'IP du client
        client_ip = self._get_client_ip(request)

        # Vérifier si l'IP est bloquée
        is_blocked = await self.service.is_blocked(ip=client_ip)

        if is_blocked:
            # Obtenir le temps restant
            remaining_time = await self.service.get_remaining_block_time(ip=client_ip)

            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail={
                    "message": "Too many failed login attempts. Please try again later.",
                    "blocked_until_seconds": remaining_time,
                    "client_ip": client_ip,
                },
            )

        # Continuer normalement
        return await call_next(request)

    def _is_protected_path(self, path: str) -> bool:
        """
        Vérifier si un chemin est protégé.

        Parameters
        ----------
        path : str
            Chemin de la requête.

        Returns
        -------
        bool
            True si protégé.
        """
        return any(path.startswith(protected) for protected in self.protected_paths)

    def _get_client_ip(self, request: Request) -> str:
        """
        Obtenir l'adresse IP du client.

        Parameters
        ----------
        request : Request
            Requête HTTP.

        Returns
        -------
        str
            Adresse IP du client.

        Notes
        -----
        Gère les proxys et load balancers (X-Forwarded-For, X-Real-IP).
        """
        # Vérifier les headers de proxy
        if forwarded_for := request.headers.get("X-Forwarded-For"):
            # Prendre la première IP (client réel)
            return forwarded_for.split(",")[0].strip()

        if real_ip := request.headers.get("X-Real-IP"):
            return real_ip.strip()

        # Fallback sur l'IP du client direct
        return request.client.host if request.client else "unknown"
