"""
Security utilities for kifekwa framework.

This module provides password hashing and verification using bcrypt,
as well as recovery code generation for account recovery.
The bcrypt cost factor is configurable via settings for flexibility
between security and performance.
"""

from __future__ import annotations

import secrets

import bcrypt

from app.config.settings import get_settings

BCRYPT_BYTE_LIMIT = 72  # Bcrypt maximum input length in bytes


def hash_password(password: str) -> str:
    """
    Hash a password using bcrypt with configurable cost factor.

    The cost factor determines the number of hashing iterations (2^cost).
    Higher values provide better security but slower performance.
    Default is 12 rounds, configurable via BCRYPT_COST setting.

    Parameters
    ----------
    password : str
        Plain text password to hash. Must be non-empty.

    Returns
    -------
    str
        Bcrypt hashed password as a UTF-8 string.

    Raises
    ------
    ValueError
        If password is empty or None.

    Examples
    --------
    >>> hashed = hash_password("my_secure_password")
    >>> print(hashed[:7])
    $2b$12$
    >>> len(hashed)
    60

    Notes
    -----
    - Bcrypt automatically generates a salt for each hash
    - Output format: $2b$[cost]$[22-char salt][31-char hash]
    - Always 60 characters long
    - Safe to store in database
    - Bcrypt has a 72-byte limit; longer passwords are truncated
    """
    if not password:
        raise ValueError(password, "Password must be non-empty.")

    settings = get_settings()

    # Encode password to bytes
    password_bytes = password.encode("utf-8")

    # Bcrypt has a 72-byte limit, truncate if necessary
    if len(password_bytes) > BCRYPT_BYTE_LIMIT:
        password_bytes = password_bytes[:BCRYPT_BYTE_LIMIT]

    # Generate salt with configured cost factor
    salt = bcrypt.gensalt(rounds=settings.BCRYPT_COST)

    # Hash password with salt
    hashed = bcrypt.hashpw(password_bytes, salt)

    # Return as UTF-8 string for storage
    return hashed.decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Verify a plain password against a bcrypt hash.

    Uses constant-time comparison to prevent timing attacks.
    Works with any bcrypt cost factor (reads from hash).

    Parameters
    ----------
    plain_password : str
        Plain text password to verify.
    hashed_password : str
        Bcrypt hashed password to compare against.

    Returns
    -------
    bool
        True if password matches hash, False otherwise.

    Examples
    --------
    >>> hashed = hash_password("secret123")
    >>> verify_password("secret123", hashed)
    True
    >>> verify_password("wrong_password", hashed)
    False

    Notes
    -----
    - Returns False for invalid inputs rather than raising exceptions
    - Safe against timing attacks (constant-time comparison)
    - Cost factor is embedded in hash, no configuration needed
    """
    if not plain_password or not hashed_password:
        return False

    try:
        # Encode strings to bytes
        password_bytes = plain_password.encode("utf-8")
        hashed_bytes = hashed_password.encode("utf-8")

        # Bcrypt has a 72-byte limit, truncate if necessary (match hashing behavior)
        if len(password_bytes) > BCRYPT_BYTE_LIMIT:
            password_bytes = password_bytes[:BCRYPT_BYTE_LIMIT]

        # Verify password (constant-time comparison)
        return bcrypt.checkpw(password_bytes, hashed_bytes)
    except (ValueError, AttributeError):
        # Invalid hash format or encoding issues
        return False


def generate_recovery_code(length: int = 8) -> str:
    """
    Generate a cryptographically secure recovery code.

    Creates an alphanumeric recovery code displayed once at registration.
    The code uses uppercase letters and digits for readability.
    Format: XXXX-XXXX (with hyphen separator).

    Parameters
    ----------
    length : int, optional
        Total number of characters (excluding hyphen). Default is 8.

    Returns
    -------
    str
        Recovery code in format XXXX-XXXX (e.g., "A3B7-K9M2").

    Examples
    --------
    >>> code = generate_recovery_code()
    >>> print(code)
    'A3B7-K9M2'
    >>> len(code)
    9  # 8 chars + 1 hyphen

    Notes
    -----
    - Uses secrets module for cryptographic randomness
    - Excludes ambiguous characters (0/O, 1/I/L) for clarity
    - Code should be hashed before storage (without hyphen)
    - Displayed to user ONCE at registration
    """
    # Alphabet excludes ambiguous characters: 0/O, 1/I/L
    alphabet = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"
    code = "".join(secrets.choice(alphabet) for _ in range(length))

    # Format with hyphen for readability: XXXX-XXXX
    midpoint = length // 2
    return f"{code[:midpoint]}-{code[midpoint:]}"
