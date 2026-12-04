"""Chiffrement des documents KYC. Les fichiers ne sont JAMAIS stockés en clair sur le disque.

- Nouveaux documents : AES-256-GCM avec rotation des clés (format TC2), clé active = première de KYC_ENCRYPTION_KEYS
  (ou KYC_ENCRYPTION_KEY, ou clé de développement dérivée de SECRET_KEY).
- Anciens documents (Fernet) : toujours lisibles avec l'ancienne clé KYC_ENCRYPTION_KEY, tant qu'elle est définie.
"""
import base64
import hashlib

from cryptography.fernet import Fernet, InvalidToken

from .config import KYC_ENCRYPTION_KEY, KYC_ENCRYPTION_KEYS, SECRET_KEY
from .secure_crypto import load_key, open_sealed, parse_keyring, seal

KYC_CONTEXT = "kyc-document"


def _dev_key() -> bytes:
    return hashlib.sha256(("kyc:" + SECRET_KEY).encode()).digest()


def _keyring() -> dict:
    if KYC_ENCRYPTION_KEYS:
        return parse_keyring(KYC_ENCRYPTION_KEYS)
    if KYC_ENCRYPTION_KEY:
        return {"kyc1": load_key(KYC_ENCRYPTION_KEY)}
    return {"kyc1": _dev_key()}


def _legacy_fernet() -> Fernet:
    if KYC_ENCRYPTION_KEY:
        return Fernet(KYC_ENCRYPTION_KEY.encode())
    return Fernet(base64.urlsafe_b64encode(_dev_key()))


def encrypt_bytes(data: bytes) -> bytes:
    return seal(data, _keyring(), KYC_CONTEXT)


def decrypt_bytes(token: bytes) -> bytes:
    """Lève InvalidToken si le fichier est altéré, ou si sa clé n'est plus connue."""
    if token.startswith(b"TC2"):
        try:
            return open_sealed(token, _keyring(), KYC_CONTEXT)
        except ValueError as exc:
            raise InvalidToken() from exc
    return _legacy_fernet().decrypt(token)   # ancien format


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()
