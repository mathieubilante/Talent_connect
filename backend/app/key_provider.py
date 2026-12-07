"""Gestion des clés de chiffrement : une source interchangeable.

Aujourd'hui : les variables d'environnement de l'hébergeur (source « env »).
Demain : un coffre-fort externe, en ajoutant une nouvelle source, sans changer le reste de l'application.

Usages :
- « backup » : sauvegardes et restauration (DATA_ENCRYPTION_KEYS ou DATA_ENCRYPTION_KEY)
- « kyc »    : documents d'identité (KYC_ENCRYPTION_KEYS ou KYC_ENCRYPTION_KEY)
Une clé n'est jamais affichée ni écrite dans les journaux : seul son usage est signalé, une fois par démarrage.
"""
import os
import secrets
from typing import Dict, Optional

from .secure_crypto import generate_key_b64, load_key, parse_keyring

PURPOSES = {
    "backup": ("DATA_ENCRYPTION_KEYS", "DATA_ENCRYPTION_KEY"),
    "kyc": ("KYC_ENCRYPTION_KEYS", "KYC_ENCRYPTION_KEY"),
}
_announced = set()


class EnvKeySource:
    """Lit les clés depuis les variables d'environnement (hébergeur ou fichier .env local)."""
    name = "env"

    def keyring(self, purpose: str) -> Optional[Dict[str, bytes]]:
        if purpose not in PURPOSES:
            raise ValueError(f"Usage de clé inconnu : {purpose}")
        multi, single = PURPOSES[purpose]
        spec = os.getenv(multi, "").strip()
        if spec:
            return parse_keyring(spec)
        one = os.getenv(single, "").strip()
        if one:
            return {"k1": load_key(one)}
        return None


def get_source():
    name = os.getenv("KEY_SOURCE", "env").strip().lower()
    if name == "env":
        return EnvKeySource()
    raise ValueError(f"Source de clés inconnue : {name}")


def keyring_for(purpose: str) -> Optional[Dict[str, bytes]]:
    """Anneau de clés pour un usage (ou None si rien n'est configuré). Signale l'usage une seule fois."""
    ring = get_source().keyring(purpose)
    if ring and purpose not in _announced:
        _announced.add(purpose)
        print(f"[CLÉS] usage « {purpose} » : {len(ring)} clé(s) chargée(s) depuis la source « {get_source().name} ».", flush=True)
    return ring


def new_key_id() -> str:
    return "k" + secrets.token_hex(4)          # identifiant court, sans caractère spécial


def rotation_spec(current_spec: str) -> str:
    """Nouvelle valeur à mettre dans la variable : une nouvelle clé en tête, les anciennes conservées après."""
    new_entry = f"{new_key_id()}:{generate_key_b64()}"
    return f"{new_entry},{current_spec}" if current_spec.strip() else new_entry


def validate_ring(ring: Dict[str, bytes]) -> list:
    """Contrôles d'un anneau : au moins une clé, identifiants valides, clés de 256 bits."""
    problems = []
    if not ring:
        problems.append("aucune clé")
    for kid, key in ring.items():
        if not kid.isalnum() or len(kid) > 16:
            problems.append(f"identifiant invalide : {kid}")
        if len(key) != 32:
            problems.append(f"clé « {kid} » : taille incorrecte")
    return problems
