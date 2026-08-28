"""Cryptographic utilities for encrypting/decrypting steganographic payloads.

Uses PBKDF2-HMAC-SHA256 for key derivation and AES-256-GCM for authenticated encryption.
"""

import os
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes

SALT_SIZE = 16  # 128-bit salt
NONCE_SIZE = 12  # 96-bit standard AES-GCM nonce
KEY_SIZE = 32  # 256-bit AES key
PBKDF2_ITERATIONS = 100_000


def derive_key(password: str, salt: bytes) -> bytes:
    """Derives a 256-bit AES key from a password and salt using PBKDF2-HMAC-SHA256."""
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=KEY_SIZE,
        salt=salt,
        iterations=PBKDF2_ITERATIONS,
    )
    return kdf.derive(password.encode("utf-8"))


def encrypt_payload(data: bytes, password: str) -> bytes:
    """Encrypts raw payload bytes using AES-256-GCM with a password-derived key.

    Returns:
        bytes: salt (16B) + nonce (12B) + ciphertext with 16B authentication tag
    """
    salt = os.urandom(SALT_SIZE)
    key = derive_key(password, salt)
    nonce = os.urandom(NONCE_SIZE)
    aesgcm = AESGCM(key)
    ciphertext = aesgcm.encrypt(nonce, data, None)
    return salt + nonce + ciphertext


def decrypt_payload(encrypted_data: bytes, password: str) -> bytes:
    """Decrypts AES-256-GCM payload using the provided password.

    Args:
        encrypted_data: salt (16B) + nonce (12B) + ciphertext (includes tag)
        password: The user-supplied password string

    Returns:
        bytes: Decrypted original payload bytes

    Raises:
        ValueError: If password is wrong or ciphertext is corrupted/tampered.
    """
    min_len = SALT_SIZE + NONCE_SIZE + 16  # 16 bytes minimum for GCM auth tag
    if len(encrypted_data) < min_len:
        raise ValueError("Encrypted data is too short or malformed.")

    salt = encrypted_data[:SALT_SIZE]
    nonce = encrypted_data[SALT_SIZE:SALT_SIZE + NONCE_SIZE]
    ciphertext = encrypted_data[SALT_SIZE + NONCE_SIZE:]

    key = derive_key(password, salt)
    aesgcm = AESGCM(key)

    try:
        decrypted = aesgcm.decrypt(nonce, ciphertext, None)
        return decrypted
    except Exception as e:
        raise ValueError(
            "Decryption failed: Incorrect password or corrupted payload."
        ) from e
