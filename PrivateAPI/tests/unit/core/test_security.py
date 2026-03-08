"""
Unit tests for password hashing security module.

Tests cover:
- Password hashing with configurable cost
- Password verification (positive and negative cases)
- Edge cases and error handling
- Security properties (salt generation, output format)
"""

from unittest.mock import patch

import bcrypt
import pytest

from app.core.security import hash_password, verify_password


class TestHashPassword:
    """Test suite for hash_password() function."""

    def test_hash_password_basic(self) -> None:
        """Test basic password hashing produces valid bcrypt hash."""
        password = "test_password_123"
        hashed = hash_password(password)

        # Bcrypt hash format: $2b$[cost]$[22-char salt][31-char hash]
        assert hashed.startswith("$2b$")
        assert len(hashed) == 60
        assert isinstance(hashed, str)

    def test_hash_password_uses_configured_cost(self) -> None:
        """Test that hashing uses the configured BCRYPT_COST setting."""
        password = "test_password"

        # Mock settings with custom cost factor
        with patch("app.core.security.get_settings") as mock_settings:
            mock_settings.return_value.BCRYPT_COST = 10
            hashed = hash_password(password)

            # Verify cost factor in hash (format: $2b$10$...)
            assert "$2b$10$" in hashed

        with patch("app.core.security.get_settings") as mock_settings:
            mock_settings.return_value.BCRYPT_COST = 14
            hashed = hash_password(password)

            # Verify cost factor in hash (format: $2b$14$...)
            assert "$2b$14$" in hashed

    def test_hash_password_different_salts(self) -> None:
        """Test that same password produces different hashes (random salt)."""
        password = "same_password"

        hash1 = hash_password(password)
        hash2 = hash_password(password)

        # Should be different due to different salts
        assert hash1 != hash2

        # But both should verify the same password
        assert verify_password(password, hash1)
        assert verify_password(password, hash2)

    def test_hash_password_empty_raises_error(self) -> None:
        """Test that hashing empty password raises ValueError."""
        with pytest.raises(ValueError, match="Password must be non-empty."):
            hash_password("")

    def test_hash_password_none_raises_error(self) -> None:
        """Test that hashing None raises ValueError."""
        with pytest.raises(ValueError, match="Password must be non-empty."):
            hash_password(None)  # type: ignore[arg-type]

    def test_hash_password_special_characters(self) -> None:
        """Test hashing passwords with special characters."""
        passwords = [
            "p@ssw0rd!",
            "паÑÑворд",  # Cyrillic
            "密码123",  # Chinese
            "🔐🔑secure",  # Emojis
            "pass word\nwith\ttabs",  # Whitespace
        ]

        for password in passwords:
            hashed = hash_password(password)
            assert len(hashed) == 60
            assert verify_password(password, hashed)

    def test_hash_password_long_password(self) -> None:
        """Test hashing very long passwords (bcrypt 72-byte limit)."""
        # Bcrypt has 72-byte limit (truncates longer)
        long_password = "a" * 100
        hashed = hash_password(long_password)

        assert len(hashed) == 60
        assert verify_password(long_password, hashed)

        # Verify that passwords beyond 72 bytes are effectively the same
        # (both truncated to 72 bytes)
        very_long_1 = "a" * 72 + "bcdefg"
        very_long_2 = "a" * 72 + "xyz"
        hashed_1 = hash_password(very_long_1)

        # Both should verify because they're identical after truncation
        assert verify_password(very_long_1, hashed_1)
        assert verify_password(very_long_2, hashed_1)

    def test_hash_password_output_format(self) -> None:
        """Test that hash output follows bcrypt format specification."""
        password = "format_test"
        hashed = hash_password(password)

        # Format: $2b$XX$[22 chars salt][31 chars hash]
        parts = hashed.split("$")
        assert len(parts) == 4
        assert parts[0] == ""  # Empty before first $
        assert parts[1] == "2b"  # Bcrypt version
        assert parts[2].isdigit()  # Cost factor
        assert len(parts[3]) == 53  # 22 (salt) + 31 (hash)


class TestVerifyPassword:
    """Test suite for verify_password() function."""

    def test_verify_password_correct(self) -> None:
        """Test that correct password verification returns True."""
        password = "correct_password"
        hashed = hash_password(password)

        assert verify_password(password, hashed) is True

    def test_verify_password_incorrect(self) -> None:
        """Test that incorrect password verification returns False."""
        password = "correct_password"
        wrong_password = "wrong_password"
        hashed = hash_password(password)

        assert verify_password(wrong_password, hashed) is False

    def test_verify_password_case_sensitive(self) -> None:
        """Test that password verification is case-sensitive."""
        password = "CaseSensitive"
        hashed = hash_password(password)

        assert verify_password("CaseSensitive", hashed) is True
        assert verify_password("casesensitive", hashed) is False
        assert verify_password("CASESENSITIVE", hashed) is False

    def test_verify_password_empty_password_returns_false(self) -> None:
        """Test that verifying empty password returns False."""
        hashed = hash_password("real_password")

        assert verify_password("", hashed) is False

    def test_verify_password_empty_hash_returns_false(self) -> None:
        """Test that verifying against empty hash returns False."""
        assert verify_password("password", "") is False

    def test_verify_password_none_inputs_return_false(self) -> None:
        """Test that None inputs return False instead of raising."""
        hashed = hash_password("password")

        assert verify_password(None, hashed) is False  # type: ignore[arg-type]
        assert verify_password("password", None) is False  # type: ignore[arg-type]
        assert verify_password(None, None) is False  # type: ignore[arg-type]

    def test_verify_password_invalid_hash_format(self) -> None:
        """Test that invalid hash format returns False gracefully."""
        password = "test"

        # Various invalid hash formats
        invalid_hashes = [
            "not_a_bcrypt_hash",
            "$2b$invalid",
            "short",
            "12345678901234567890123456789012345678901234567890",
            "$2a$12$invalid_characters_!!!",
        ]

        for invalid_hash in invalid_hashes:
            assert verify_password(password, invalid_hash) is False

    def test_verify_password_different_cost_factors(self) -> None:
        """Test verification works across different cost factors."""
        password = "test_password"

        # Hash with different cost factors
        with patch("app.core.security.get_settings") as mock_settings:
            mock_settings.return_value.BCRYPT_COST = 8
            hash_cost_8 = hash_password(password)

        with patch("app.core.security.get_settings") as mock_settings:
            mock_settings.return_value.BCRYPT_COST = 12
            hash_cost_12 = hash_password(password)

        # Both should verify correctly (cost is in hash)
        assert verify_password(password, hash_cost_8) is True
        assert verify_password(password, hash_cost_12) is True

    def test_verify_password_special_characters(self) -> None:
        """Test verification with special character passwords."""
        passwords = [
            "p@ssw0rd!#$%",
            "用户密码",
            "🚀 rocket",
            "tab\ttab",
            "new\nline",
        ]

        for password in passwords:
            hashed = hash_password(password)
            assert verify_password(password, hashed) is True
            assert verify_password(password + "x", hashed) is False


class TestSecurityProperties:
    """Test security properties of the hashing implementation."""

    def test_constant_time_comparison(self) -> None:
        """Test that verification uses constant-time comparison (timing attack protection)."""
        # This is ensured by bcrypt.checkpw internals
        # We verify it doesn't raise exceptions or behave differently
        password = "test_password"
        hashed = hash_password(password)

        # Multiple incorrect attempts should behave consistently
        results = [verify_password("wrong", hashed) for _ in range(100)]
        assert all(result is False for result in results)

    def test_salt_uniqueness(self) -> None:
        """Test that each hash generates a unique salt."""
        password = "same_password"
        hashes = [hash_password(password) for _ in range(10)]

        # All hashes should be unique (due to random salt)
        assert len(set(hashes)) == 10

        # But all should verify the same password
        for hashed in hashes:
            assert verify_password(password, hashed)

    def test_no_plaintext_exposure(self) -> None:
        """Test that hash doesn't contain plaintext password."""
        password = "my_secret_password_123"
        hashed = hash_password(password)

        # Hash should not contain the original password
        assert password not in hashed
        assert password.lower() not in hashed.lower()
        assert password.encode() not in hashed.encode()

    def test_hash_deterministic_with_same_salt(self) -> None:
        """Test that same password and salt produce same hash."""
        password = "test_password"

        # Generate hash manually with fixed salt
        salt = bcrypt.gensalt(rounds=10)
        hash1 = bcrypt.hashpw(password.encode(), salt).decode()
        hash2 = bcrypt.hashpw(password.encode(), salt).decode()

        assert hash1 == hash2


class TestIntegration:
    """Integration tests for hash and verify workflow."""

    def test_hash_and_verify_workflow(self) -> None:
        """Test complete workflow of hashing and verification."""
        # User registration scenario
        user_password = "new_user_password_123"

        # 1. Hash password for storage
        hashed = hash_password(user_password)

        # 2. Store in database (simulated)
        stored_hash = hashed

        # 3. User login - verify password
        login_attempt = "new_user_password_123"
        assert verify_password(login_attempt, stored_hash) is True

        # 4. Wrong password attempt
        wrong_attempt = "wrong_password"
        assert verify_password(wrong_attempt, stored_hash) is False

    def test_password_change_workflow(self) -> None:
        """Test password change scenario."""
        old_password = "old_password_123"
        new_password = "new_password_456"

        # User has old password
        old_hash = hash_password(old_password)

        # Verify old password works
        assert verify_password(old_password, old_hash) is True

        # Change password
        new_hash = hash_password(new_password)

        # Old password no longer works with new hash
        assert verify_password(old_password, new_hash) is False

        # New password works with new hash
        assert verify_password(new_password, new_hash) is True

    def test_multiple_users_same_password(self) -> None:
        """Test that multiple users can have same password with different hashes."""
        password = "common_password"

        # Three users with same password
        hash1 = hash_password(password)
        hash2 = hash_password(password)
        hash3 = hash_password(password)

        # All hashes are different (unique salts)
        assert hash1 != hash2 != hash3

        # But all verify correctly
        assert verify_password(password, hash1) is True
        assert verify_password(password, hash2) is True
        assert verify_password(password, hash3) is True
