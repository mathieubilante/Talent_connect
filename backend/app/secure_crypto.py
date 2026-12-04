"""Chiffrement AES-256-GCM (confidentialité + intégrité) et masquage des données sensibles dans les journaux.

Format d'un message chiffré : VERSION (3 octets) + nonce aléatoire (12 octets) + texte chiffré et étiquette GCM.
Le « contexte » (ex. "backup") est lié au chiffrement : un fichier chiffré pour un usage ne peut pas être déchiffré
pour un autre. Toute modification du fichier, ou une mauvaise clé, est détectée et refusée.
"""
import base64
import hashlib
import os
from typing import Any

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

VERSION = b"TC1"
NONCE_BYTES = 12
SENSITIVE_WORDS = ("password", "mot_de_passe", "token", "secret", "code", "key", "cle", "iban", "card", "carte", "cin", "otp")


def load_key(b64: str) -> bytes:
    """Clé de 256 bits, fournie en base64 (32 octets une fois décodée)."""
    try:
        raw = base64.urlsafe_b64decode(b64.strip().encode())
    except Exception as exc:
        raise ValueError("Clé de chiffrement invalide (base64 attendu)") from exc
    if len(raw) != 32:
        raise ValueError("La clé doit faire 256 bits (32 octets) une fois décodée")
    return raw


def generate_key_b64() -> str:
    return base64.urlsafe_b64encode(os.urandom(32)).decode()


def encrypt(plaintext: bytes, key: bytes, context: str) -> bytes:
    nonce = os.urandom(NONCE_BYTES)
    ciphertext = AESGCM(key).encrypt(nonce, plaintext, context.encode())
    return VERSION + nonce + ciphertext


def decrypt(blob: bytes, key: bytes, context: str) -> bytes:
    if not blob.startswith(VERSION) or len(blob) < len(VERSION) + NONCE_BYTES + 16:
        raise ValueError("Format de données chiffrées non reconnu")
    nonce = blob[len(VERSION):len(VERSION) + NONCE_BYTES]
    body = blob[len(VERSION) + NONCE_BYTES:]
    try:
        return AESGCM(key).decrypt(nonce, body, context.encode())
    except InvalidTag as exc:
        raise ValueError("Données altérées, clé incorrecte ou mauvais contexte") from exc


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def redact(data: Any) -> Any:
    """Copie d'un dictionnaire où les valeurs sensibles sont masquées, pour les journaux."""
    if isinstance(data, dict):
        out = {}
        for k, v in data.items():
            low = str(k).lower()
            out[k] = "***" if any(w in low for w in SENSITIVE_WORDS) else redact(v)
        return out
    if isinstance(data, list):
        return [redact(x) for x in data]
    return data


# ---------------------------------------------------------------------------
# Gestion des clés : rotation. Chaque donnée porte l'identifiant de la clé qui l'a chiffrée.
# Un anneau de clés (DATA_ENCRYPTION_KEYS = "id1:clé1,id2:clé2") : la PREMIÈRE est la clé active
# (utilisée pour chiffrer) ; les autres servent à déchiffrer les anciennes données.
# ---------------------------------------------------------------------------
VERSION2 = b"TC2"


def parse_keyring(spec: str) -> dict:
    """Lit « id1:clé1,id2:clé2 ». Lève une erreur si le format ou une clé est invalide."""
    ring = {}
    for item in [x.strip() for x in (spec or "").split(",") if x.strip()]:
        if ":" not in item:
            raise ValueError("Format attendu : identifiant:clé, séparés par des virgules")
        kid, b64 = item.split(":", 1)
        if not kid.isalnum() or len(kid) > 16:
            raise ValueError("Identifiant de clé invalide (lettres et chiffres, 16 caractères maximum)")
        if kid in ring:
            raise ValueError("Identifiant de clé en double")
        ring[kid] = load_key(b64)
    if not ring:
        raise ValueError("Aucune clé fournie")
    return ring


def seal(plaintext: bytes, keys, context: str) -> bytes:
    """Chiffre avec la clé active. « keys » : une clé (bytes, format TC1) ou un anneau (dict, format TC2)."""
    if isinstance(keys, bytes):
        return encrypt(plaintext, keys, context)
    kid, key = next(iter(keys.items()))
    kid_b = kid.encode()
    nonce = os.urandom(NONCE_BYTES)
    ciphertext = AESGCM(key).encrypt(nonce, plaintext, context.encode() + b"|" + kid_b)
    return VERSION2 + bytes([len(kid_b)]) + kid_b + nonce + ciphertext


def open_sealed(blob: bytes, keys, context: str) -> bytes:
    """Déchiffre un message TC1 ou TC2, avec la clé correspondante de l'anneau."""
    if blob.startswith(VERSION):
        key = keys if isinstance(keys, bytes) else next(iter(keys.values()))
        return decrypt(blob, key, context)
    if blob.startswith(VERSION2):
        if isinstance(keys, bytes):
            raise ValueError("Cette donnée a été chiffrée avec une clé nommée : l'anneau de clés est requis")
        n = blob[3]
        kid = blob[4:4 + n].decode("ascii", errors="replace")
        if kid not in keys:
            raise ValueError(f"Clé « {kid} » absente de l'anneau : rotation incomplète")
        body = blob[4 + n:]
        nonce, ciphertext = body[:NONCE_BYTES], body[NONCE_BYTES:]
        try:
            return AESGCM(keys[kid]).decrypt(nonce, ciphertext, context.encode() + b"|" + kid.encode())
        except InvalidTag as exc:
            raise ValueError("Données altérées, clé incorrecte ou mauvais contexte") from exc
    raise ValueError("Format de données chiffrées non reconnu")
