#!/usr/bin/env python3
"""
Generate RSA key pair for JWT RS256 algorithm with timestamped filenames.

Usage:
    python scripts/generate_keys.py
    python scripts/generate_keys.py --output-dir keys/
    python scripts/generate_keys.py --key-size 4096
"""

import argparse
from datetime import datetime
from pathlib import Path

from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa


def generate_rsa_keys(
    key_size: int = 2048,
    output_dir: Path = Path("keys"),
) -> None:
    """
    Generate RSA key pair and save to files with timestamp.

    Parameters
    ----------
    key_size : int
        RSA key size in bits (2048 or 4096 recommended).
    output_dir : Path
        Directory to save keys.
    """
    # Create output directory if it doesn't exist
    output_dir.mkdir(parents=True, exist_ok=True)

    # Generate timestamp
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    private_key_filename = f"{timestamp}_jwt_private.pem"
    public_key_filename = f"{timestamp}_jwt_public.pem"

    print(f"Generating {key_size}-bit RSA key pair...")

    # Generate private key
    private_key = rsa.generate_private_key(
        public_exponent=65537, key_size=key_size, backend=default_backend()
    )

    # Serialize private key to PEM format
    private_pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )

    # Serialize public key to PEM format
    public_pem = private_key.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    )

    # Save private key
    private_key_path = output_dir / private_key_filename
    private_key_path.write_bytes(private_pem)
    private_key_path.chmod(0o600)  # Restrict permissions
    print(f"✓ Private key saved to: {private_key_path}")

    # Save public key
    public_key_path = output_dir / public_key_filename
    public_key_path.write_bytes(public_pem)
    public_key_path.chmod(0o644)
    print(f"✓ Public key saved to: {public_key_path}")

    print("\nConfiguration:")
    print("  JWT_ALGORITHM=RS256")
    print(f"  JWT_PRIVATE_KEY_PATH={private_key_path}")
    print(f"  JWT_PUBLIC_KEY_PATH={public_key_path}")
    print("\nOr use inline keys in .env:")
    print("  JWT_ALGORITHM=RS256")
    print(f'  JWT_PRIVATE_KEY="$(cat {private_key_path})"')
    print(f'  JWT_PUBLIC_KEY="$(cat {public_key_path})"')


def main() -> None:
    """Main entry point."""
    parser = argparse.ArgumentParser(description="Generate RSA key pair for JWT RS256 algorithm")
    parser.add_argument(
        "--key-size",
        type=int,
        default=2048,
        choices=[2048, 4096],
        help="RSA key size in bits (default: 2048)",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("keys"),
        help="Output directory for keys (default: keys/)",
    )

    args = parser.parse_args()

    generate_rsa_keys(
        key_size=args.key_size,
        output_dir=args.output_dir,
    )


if __name__ == "__main__":
    main()
