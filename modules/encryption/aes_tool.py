"""
AES-256-GCM file encryption/decryption.

Uses:
  - PBKDF2-HMAC-SHA256 for key derivation from password
  - AES-256-GCM for authenticated encryption
  - Random 16-byte salt + 12-byte nonce per operation

File format (encrypted):
  [4 bytes: magic "FUTIL"]
  [1 byte: version]
  [16 bytes: salt]
  [12 bytes: nonce]
  [16 bytes: GCM tag]
  [N bytes: ciphertext]
"""
import os
import struct
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes

_MAGIC   = b"FUTIL"
_VERSION = b"\x01"
_ITERATIONS = 480_000  # NIST recommended minimum 2024


def _derive_key(password: str, salt: bytes) -> bytes:
    """Derive 32-byte AES key from password using PBKDF2."""
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=_ITERATIONS,
    )
    return kdf.derive(password.encode("utf-8"))


def encrypt_file(input_path: str, output_path: str, password: str):
    """Encrypt file with AES-256-GCM."""
    salt  = os.urandom(16)
    nonce = os.urandom(12)
    key   = _derive_key(password, salt)
    aesgcm = AESGCM(key)

    with open(input_path, "rb") as f:
        plaintext = f.read()

    # AES-GCM returns ciphertext + 16-byte tag appended
    ciphertext_with_tag = aesgcm.encrypt(nonce, plaintext, None)
    ciphertext = ciphertext_with_tag[:-16]
    tag        = ciphertext_with_tag[-16:]

    with open(output_path, "wb") as f:
        f.write(_MAGIC)
        f.write(_VERSION)
        f.write(salt)
        f.write(nonce)
        f.write(tag)
        f.write(ciphertext)


def decrypt_file(input_path: str, output_path: str, password: str):
    """Decrypt file encrypted with encrypt_file()."""
    with open(input_path, "rb") as f:
        data = f.read()

    # Validate magic
    if data[:5] != _MAGIC:
        raise ValueError("Not a FileUtil encrypted file (bad magic bytes).")

    # Parse header
    offset = 5
    version = data[offset:offset+1]; offset += 1
    salt    = data[offset:offset+16]; offset += 16
    nonce   = data[offset:offset+12]; offset += 12
    tag     = data[offset:offset+16]; offset += 16
    ciphertext = data[offset:]

    key = _derive_key(password, salt)
    aesgcm = AESGCM(key)

    try:
        plaintext = aesgcm.decrypt(nonce, ciphertext + tag, None)
    except Exception:
        raise ValueError("Decryption failed — wrong password or corrupted file.")

    with open(output_path, "wb") as f:
        f.write(plaintext)


def is_encrypted(filepath: str) -> bool:
    """Check if file was encrypted by this tool."""
    try:
        with open(filepath, "rb") as f:
            return f.read(5) == _MAGIC
    except Exception:
        return False