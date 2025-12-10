"""AES-256 encryption utilities for API key storage."""

import base64
import secrets

from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

from config import get_settings


def _get_key() -> bytes:
    """Get encryption key as bytes, padded or truncated to 32 bytes."""
    settings = get_settings()
    key = settings.encryption_key.encode("utf-8")
    # Ensure key is exactly 32 bytes for AES-256
    if len(key) < 32:
        key = key + b"\0" * (32 - len(key))
    elif len(key) > 32:
        key = key[:32]
    return key


def encrypt_value(plaintext: str) -> str:
    """
    Encrypt a plaintext string using AES-256-GCM.

    Args:
        plaintext: The string to encrypt

    Returns:
        Base64 encoded string containing IV + ciphertext + tag
    """
    key = _get_key()
    iv = secrets.token_bytes(12)  # 96-bit IV for GCM

    cipher = Cipher(algorithms.AES(key), modes.GCM(iv), backend=default_backend())
    encryptor = cipher.encryptor()

    ciphertext = encryptor.update(plaintext.encode("utf-8")) + encryptor.finalize()

    # Combine IV + ciphertext + tag for storage
    encrypted_data = iv + ciphertext + encryptor.tag

    return base64.b64encode(encrypted_data).decode("utf-8")


def decrypt_value(encrypted: str) -> str:
    """
    Decrypt an encrypted string using AES-256-GCM.

    Args:
        encrypted: Base64 encoded encrypted string

    Returns:
        Decrypted plaintext string

    Raises:
        ValueError: If decryption fails
    """
    key = _get_key()

    try:
        encrypted_data = base64.b64decode(encrypted.encode("utf-8"))

        # Extract IV (12 bytes), ciphertext, and tag (16 bytes)
        iv = encrypted_data[:12]
        tag = encrypted_data[-16:]
        ciphertext = encrypted_data[12:-16]

        cipher = Cipher(
            algorithms.AES(key), modes.GCM(iv, tag), backend=default_backend()
        )
        decryptor = cipher.decryptor()

        plaintext = decryptor.update(ciphertext) + decryptor.finalize()

        return plaintext.decode("utf-8")
    except Exception as e:
        raise ValueError(f"Decryption failed: {e}") from e
