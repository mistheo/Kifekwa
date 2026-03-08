"""
Tests unitaires pour le service de protection contre les attaques par force brute.

Ce module teste toutes les fonctionnalités du BruteForceProtectionService :
- Comptage des tentatives échouées
- Blocage automatique après seuil
- Déblocage automatique
- Réinitialisation après succès
"""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

import pytest

from app.services.brute_force_protection import BruteForceProtectionService


@pytest.mark.unit
@pytest.mark.asyncio
class TestBruteForceProtectionService:
    """Tests pour BruteForceProtectionService."""

    @pytest.fixture
    def mock_redis(self) -> MagicMock:
        """
        Créer un mock Redis client.

        Returns
        -------
        MagicMock
            Mock du client Redis.
        """
        redis = MagicMock()
        redis.exists = AsyncMock(return_value=False)
        redis.get = AsyncMock(return_value=None)
        redis.set = AsyncMock()
        redis.setex = AsyncMock()
        redis.incr = AsyncMock(return_value=1)
        redis.expire = AsyncMock()
        redis.delete = AsyncMock()
        redis.ttl = AsyncMock(return_value=-1)
        return redis

    @pytest.fixture
    def service(self, mock_redis: MagicMock) -> BruteForceProtectionService:
        """
        Créer une instance du service avec mock Redis.

        Parameters
        ----------
        mock_redis : MagicMock
            Mock Redis.

        Returns
        -------
        BruteForceProtectionService
            Instance du service.
        """
        return BruteForceProtectionService(
            redis_client=mock_redis,
            max_attempts=5,
            block_duration=900,  # 15 minutes
            attempt_window=300,  # 5 minutes
        )

    async def test_is_blocked_returns_false_when_not_blocked(
        self, service: BruteForceProtectionService, mock_redis: MagicMock
    ) -> None:
        """
        Test que is_blocked retourne False quand l'utilisateur n'est pas bloqué.

        Given un utilisateur non bloqué
        When on vérifie s'il est bloqué
        Then is_blocked retourne False
        """
        # Arrange
        mock_redis.exists.return_value = False

        # Act
        is_blocked = await service.is_blocked(email="user@test.com", ip="192.168.1.1")

        # Assert
        assert is_blocked is False
        assert mock_redis.exists.call_count == 2  # email + ip

    async def test_is_blocked_returns_true_when_email_blocked(
        self, service: BruteForceProtectionService, mock_redis: MagicMock
    ) -> None:
        """
        Test que is_blocked retourne True quand l'email est bloqué.

        Given un email bloqué
        When on vérifie s'il est bloqué
        Then is_blocked retourne True
        """

        # Arrange
        async def mock_exists(key: str) -> bool:
            return "user@test.com" in key

        mock_redis.exists.side_effect = mock_exists

        # Act
        is_blocked = await service.is_blocked(email="user@test.com", ip="192.168.1.1")

        # Assert
        assert is_blocked is True

    async def test_record_failed_attempt_increments_counter(
        self, service: BruteForceProtectionService, mock_redis: MagicMock
    ) -> None:
        """
        Test l'incrémentation du compteur de tentatives.

        Given aucune tentative précédente
        When on enregistre une tentative échouée
        Then le compteur est incrémenté
        And l'expiration est définie
        """
        # Arrange
        mock_redis.incr.return_value = 1

        # Act
        result = await service.record_failed_attempt(email="user@test.com", ip="192.168.1.1")

        # Assert
        assert result["email"] is False  # Pas encore bloqué
        assert result["ip"] is False
        assert mock_redis.incr.call_count == 2  # email + ip
        assert mock_redis.expire.call_count == 2  # Expiration définie

    async def test_record_failed_attempt_blocks_after_max_attempts(
        self, service: BruteForceProtectionService, mock_redis: MagicMock
    ) -> None:
        """
        Test le blocage après dépassement du seuil.

        Given 4 tentatives échouées
        When on enregistre la 5ème tentative
        Then l'utilisateur est bloqué
        And le compteur est réinitialisé
        """
        # Arrange
        mock_redis.incr.return_value = 5  # 5ème tentative

        # Act
        result = await service.record_failed_attempt(email="user@test.com")

        # Assert
        assert result["email"] is True  # Bloqué
        assert mock_redis.setex.called  # Blocage enregistré
        assert mock_redis.delete.called  # Compteur réinitialisé

    async def test_reset_attempts_deletes_counters(
        self, service: BruteForceProtectionService, mock_redis: MagicMock
    ) -> None:
        """
        Test la réinitialisation après connexion réussie.

        Given des tentatives enregistrées
        When on réinitialise
        Then les compteurs sont supprimés
        """
        # Act
        await service.reset_attempts(email="user@test.com", ip="192.168.1.1")

        # Assert
        assert mock_redis.delete.call_count == 2  # email + ip

    async def test_get_remaining_block_time(
        self, service: BruteForceProtectionService, mock_redis: MagicMock
    ) -> None:
        """
        Test l'obtention du temps restant de blocage.

        Given un utilisateur bloqué
        When on demande le temps restant
        Then on obtient le TTL correct
        """
        # Arrange
        mock_redis.ttl.return_value = 600  # 10 minutes restantes

        # Act
        remaining = await service.get_remaining_block_time(email="user@test.com")

        # Assert
        assert remaining == 600

    async def test_get_attempt_count(
        self, service: BruteForceProtectionService, mock_redis: MagicMock
    ) -> None:
        """
        Test l'obtention du nombre de tentatives.

        Given 3 tentatives enregistrées
        When on demande le nombre de tentatives
        Then on obtient le bon compteur
        """

        # Arrange
        async def mock_get(key: str) -> bytes | None:
            if "user@test.com" in key:
                return b"3"
            if "192.168.1.1" in key:
                return b"2"
            return None

        mock_redis.get.side_effect = mock_get

        # Act
        counts = await service.get_attempt_count(email="user@test.com", ip="192.168.1.1")

        # Assert
        assert counts["email"] == 3
        assert counts["ip"] == 2

    async def test_unblock_removes_all_keys(
        self, service: BruteForceProtectionService, mock_redis: MagicMock
    ) -> None:
        """
        Test le déblocage manuel.

        Given un utilisateur bloqué
        When on débloque manuellement
        Then toutes les clés sont supprimées
        """
        # Act
        await service.unblock(email="user@test.com", ip="192.168.1.1")

        # Assert
        # 2 appels par identifiant (block_key + attempt_key)
        assert mock_redis.delete.call_count == 4

    async def test_get_block_info(
        self, service: BruteForceProtectionService, mock_redis: MagicMock
    ) -> None:
        """
        Test l'obtention des informations complètes.

        Given un utilisateur avec tentatives
        When on demande les infos
        Then on obtient un dict complet
        """

        # Arrange
        async def mock_get(key: str) -> bytes | None:
            if "attempts" in key:
                return b"3"
            if "blocked" in key:
                return b"2024-01-01T10:00:00"
            return None

        mock_redis.get.side_effect = mock_get
        mock_redis.ttl.return_value = 600

        # Act
        info = await service.get_block_info(email="user@test.com")

        # Assert
        assert "email" in info
        assert info["email"]["attempt_count"] == 3
        assert info["email"]["is_blocked"] is True
        assert info["email"]["remaining_block_time"] == 600
        assert info["email"]["attempts_remaining"] == 2  # 5 max - 3 utilisées

    async def test_block_by_email_only(
        self, service: BruteForceProtectionService, mock_redis: MagicMock
    ) -> None:
        """
        Test le blocage par email seulement.

        Given seulement un email fourni
        When on enregistre des tentatives
        Then seul l'email est traité
        """
        # Arrange
        mock_redis.incr.return_value = 5

        # Act
        result = await service.record_failed_attempt(email="user@test.com")

        # Assert
        assert "email" in result
        assert "ip" not in result
        assert result["email"] is True

    async def test_block_by_ip_only(
        self, service: BruteForceProtectionService, mock_redis: MagicMock
    ) -> None:
        """
        Test le blocage par IP seulement.

        Given seulement une IP fournie
        When on enregistre des tentatives
        Then seule l'IP est traitée
        """
        # Arrange
        mock_redis.incr.return_value = 5

        # Act
        result = await service.record_failed_attempt(ip="192.168.1.1")

        # Assert
        assert "ip" in result
        assert "email" not in result
        assert result["ip"] is True

    async def test_progressive_blocking(
        self, service: BruteForceProtectionService, mock_redis: MagicMock
    ) -> None:
        """
        Test le blocage progressif.

        Given des tentatives successives
        When on atteint le seuil
        Then le blocage est déclenché à la bonne tentative
        """
        # Arrange - Simuler progression: 1, 2, 3, 4, 5 (blocage)
        attempt_count = 0

        async def mock_incr(_key: str) -> int:
            nonlocal attempt_count
            attempt_count += 1
            return attempt_count

        mock_redis.incr.side_effect = mock_incr

        # Act & Assert
        # Tentatives 1-4: pas de blocage
        for i in range(4):
            result = await service.record_failed_attempt(email="user@test.com")
            assert result["email"] is False, f"Tentative {i+1} ne devrait pas bloquer"

        # Tentative 5: blocage
        result = await service.record_failed_attempt(email="user@test.com")
        assert result["email"] is True, "Tentative 5 devrait bloquer"


@pytest.mark.unit
class TestBruteForceProtectionHelpers:
    """Tests pour les méthodes helper du service."""

    def test_get_attempt_key_format(self) -> None:
        """Test le format de la clé de tentatives."""
        redis = MagicMock()
        service = BruteForceProtectionService(redis)

        key = service._get_attempt_key("user@test.com")

        assert key == "brute_force:attempts:user@test.com"
        assert key.startswith("brute_force:attempts:")

    def test_get_block_key_format(self) -> None:
        """Test le format de la clé de blocage."""
        redis = MagicMock()
        service = BruteForceProtectionService(redis)

        key = service._get_block_key("192.168.1.1")

        assert key == "brute_force:blocked:192.168.1.1"
        assert key.startswith("brute_force:blocked:")
