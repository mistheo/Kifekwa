"""
Service de protection contre les attaques par force brute.

Ce module fournit des fonctionnalités pour :
- Compter les tentatives de connexion échouées par utilisateur/IP
- Bloquer temporairement les utilisateurs/IPs après trop de tentatives
- Débloquer automatiquement après expiration du délai
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING

from app.config.settings import get_settings

if TYPE_CHECKING:
    import redis.asyncio as aioredis


class BruteForceProtectionService:
    """
    Service de protection contre les attaques par force brute.

    Ce service utilise Redis pour suivre les tentatives de connexion
    et bloquer temporairement les utilisateurs/IPs suspects.

    Attributes
    ----------
    redis_client : aioredis.Redis
        Client Redis pour le stockage des compteurs.
    max_attempts : int
        Nombre maximum de tentatives avant blocage.
    block_duration : int
        Durée du blocage en secondes.
    attempt_window : int
        Fenêtre de temps pour compter les tentatives (secondes).

    Examples
    --------
    >>> service = BruteForceProtectionService(redis_client)
    >>> # Vérifier si un utilisateur est bloqué
    >>> is_blocked = await service.is_blocked(
    ...     email="user@example.com", ip="192.168.1.1"
    ... )
    >>> # Enregistrer une tentative échouée
    >>> await service.record_failed_attempt(email="user@example.com", ip="192.168.1.1")
    >>> # Réinitialiser après succès
    >>> await service.reset_attempts(email="user@example.com", ip="192.168.1.1")
    """

    def __init__(
        self,
        redis_client: aioredis.Redis,
        max_attempts: int | None = None,
        block_duration: int | None = None,
        attempt_window: int | None = None,
    ) -> None:
        """
        Initialize the brute force protection service.

        Parameters
        ----------
        redis_client : aioredis.Redis
            Client Redis pour le stockage.
        max_attempts : int | None
            Nombre max de tentatives (défaut: 5).
        block_duration : int | None
            Durée du blocage en secondes (défaut: 900 = 15 minutes).
        attempt_window : int | None
            Fenêtre de temps en secondes (défaut: 300 = 5 minutes).
        """
        self.redis = redis_client
        self.settings = get_settings()

        # Configuration avec fallback sur les settings
        self.max_attempts = max_attempts or self.settings.BRUTE_FORCE_MAX_ATTEMPTS
        self.block_duration = block_duration or self.settings.BRUTE_FORCE_BLOCK_DURATION
        self.attempt_window = attempt_window or self.settings.BRUTE_FORCE_ATTEMPT_WINDOW

    def _get_attempt_key(self, identifier: str) -> str:
        """
        Générer la clé Redis pour les tentatives.

        Parameters
        ----------
        identifier : str
            Identifiant (email ou IP).

        Returns
        -------
        str
            Clé Redis.
        """
        return f"brute_force:attempts:{identifier}"

    def _get_block_key(self, identifier: str) -> str:
        """
        Générer la clé Redis pour le blocage.

        Parameters
        ----------
        identifier : str
            Identifiant (email ou IP).

        Returns
        -------
        str
            Clé Redis.
        """
        return f"brute_force:blocked:{identifier}"

    async def is_blocked(self, email: str | None = None, ip: str | None = None) -> bool:
        """
        Vérifier si un utilisateur ou une IP est bloqué.

        Parameters
        ----------
        email : str | None
            Email de l'utilisateur.
        ip : str | None
            Adresse IP du client.

        Returns
        -------
        bool
            True si bloqué, False sinon.

        Notes
        -----
        Vérifie à la fois l'email ET l'IP. Si l'un des deux est bloqué,
        retourne True.
        """
        if email:
            email_blocked = await self.redis.exists(self._get_block_key(email))
            if email_blocked:
                return True

        if ip:
            ip_blocked = await self.redis.exists(self._get_block_key(ip))
            if ip_blocked:
                return True

        return False

    async def get_remaining_block_time(
        self, email: str | None = None, ip: str | None = None
    ) -> int:
        """
        Obtenir le temps restant de blocage en secondes.

        Parameters
        ----------
        email : str | None
            Email de l'utilisateur.
        ip : str | None
            Adresse IP du client.

        Returns
        -------
        int
            Temps restant en secondes (0 si non bloqué).
        """
        max_ttl = 0

        if email:
            ttl = await self.redis.ttl(self._get_block_key(email))
            max_ttl = max(max_ttl, 0, ttl)

        if ip:
            ttl = await self.redis.ttl(self._get_block_key(ip))
            max_ttl = max(max_ttl, 0, ttl)

        return max_ttl

    async def get_attempt_count(
        self, email: str | None = None, ip: str | None = None
    ) -> dict[str, int]:
        """
        Obtenir le nombre de tentatives pour un utilisateur/IP.

        Parameters
        ----------
        email : str | None
            Email de l'utilisateur.
        ip : str | None
            Adresse IP du client.

        Returns
        -------
        dict[str, int]
            Dictionnaire avec les compteurs {email: count, ip: count}.
        """
        counts = {}

        if email:
            count = await self.redis.get(self._get_attempt_key(email))
            counts["email"] = int(count) if count else 0

        if ip:
            count = await self.redis.get(self._get_attempt_key(ip))
            counts["ip"] = int(count) if count else 0

        return counts

    async def record_failed_attempt(
        self, email: str | None = None, ip: str | None = None
    ) -> dict[str, bool]:
        """
        Enregistrer une tentative de connexion échouée.

        Parameters
        ----------
        email : str | None
            Email de l'utilisateur.
        ip : str | None
            Adresse IP du client.

        Returns
        -------
        dict[str, bool]
            Dictionnaire indiquant si un blocage a été déclenché {email: blocked, ip: blocked}.
        """
        blocked = {}

        if email:
            blocked["email"] = await self._increment_and_check(email)

        if ip:
            blocked["ip"] = await self._increment_and_check(ip)

        return blocked

    async def _increment_and_check(self, identifier: str) -> bool:
        """
        Incrémenter le compteur et vérifier si le seuil est atteint.

        Parameters
        ----------
        identifier : str
            Identifiant (email ou IP).

        Returns
        -------
        bool
            True si l'utilisateur a été bloqué, False sinon.
        """
        attempt_key = self._get_attempt_key(identifier)

        # Incrémenter le compteur
        count = await self.redis.incr(attempt_key)

        # Définir l'expiration sur la première tentative
        if count == 1:
            await self.redis.expire(attempt_key, self.attempt_window)

        # Vérifier si le seuil est atteint
        if count >= self.max_attempts:
            # Bloquer l'utilisateur/IP
            await self._block_identifier(identifier)
            # Réinitialiser le compteur
            await self.redis.delete(attempt_key)
            return True

        return False

    async def _block_identifier(self, identifier: str) -> None:
        """
        Bloquer un identifiant (email ou IP).

        Parameters
        ----------
        identifier : str
            Identifiant à bloquer.
        """
        block_key = self._get_block_key(identifier)
        # Stocker le timestamp du blocage
        await self.redis.setex(block_key, self.block_duration, datetime.now(UTC).isoformat())

    async def reset_attempts(self, email: str | None = None, ip: str | None = None) -> None:
        """
        Réinitialiser les tentatives après une connexion réussie.

        Parameters
        ----------
        email : str | None
            Email de l'utilisateur.
        ip : str | None
            Adresse IP du client.
        """
        if email:
            await self.redis.delete(self._get_attempt_key(email))

        if ip:
            await self.redis.delete(self._get_attempt_key(ip))

    async def unblock(self, email: str | None = None, ip: str | None = None) -> None:
        """
        Débloquer manuellement un utilisateur/IP.

        Parameters
        ----------
        email : str | None
            Email de l'utilisateur.
        ip : str | None
            Adresse IP du client.

        Notes
        -----
        Cette méthode permet un déblocage manuel avant l'expiration automatique.
        Utile pour les administrateurs.
        """
        if email:
            await self.redis.delete(self._get_block_key(email))
            await self.redis.delete(self._get_attempt_key(email))

        if ip:
            await self.redis.delete(self._get_block_key(ip))
            await self.redis.delete(self._get_attempt_key(ip))

    async def get_block_info(
        self, email: str | None = None, ip: str | None = None
    ) -> dict[str, dict]:
        """
        Obtenir les informations complètes sur le blocage.

        Parameters
        ----------
        email : str | None
            Email de l'utilisateur.
        ip : str | None
            Adresse IP du client.

        Returns
        -------
        dict[str, dict]
            Informations détaillées {email: {...}, ip: {...}}.
        """
        info = {}

        if email:
            info["email"] = await self._get_identifier_info(email)

        if ip:
            info["ip"] = await self._get_identifier_info(ip)

        return info

    async def _get_identifier_info(self, identifier: str) -> dict:
        """
        Obtenir les informations pour un identifiant.

        Parameters
        ----------
        identifier : str
            Identifiant (email ou IP).

        Returns
        -------
        dict
            Informations détaillées.
        """
        attempt_count = await self.redis.get(self._get_attempt_key(identifier))
        block_timestamp = await self.redis.get(self._get_block_key(identifier))
        block_ttl = await self.redis.ttl(self._get_block_key(identifier))

        return {
            "identifier": identifier,
            "attempt_count": int(attempt_count) if attempt_count else 0,
            "is_blocked": bool(block_timestamp),
            "blocked_since": block_timestamp.decode() if block_timestamp else None,
            "remaining_block_time": max(0, block_ttl),
            "max_attempts": self.max_attempts,
            "attempts_remaining": max(
                0, self.max_attempts - (int(attempt_count) if attempt_count else 0)
            ),
        }
