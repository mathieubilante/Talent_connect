"""Restauration depuis l'application (administrateur uniquement). Sécurisée :
1) on liste les sauvegardes ; 2) on les vérifie ; 3) on prépare la restauration sur confirmation explicite ;
4) elle est appliquée au prochain démarrage, l'ancienne base étant conservée. Chaque étape est journalisée."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from .. import models
from ..audit import audit
from ..config import BACKUP_DIR, DATA_ENCRYPTION_KEY, RESTORE_PENDING_DIR, DATABASE_URL
from ..database import get_db
from ..restore_rules import list_backups, prepare_restore
from ..secure_crypto import load_key
from ..security import require_role

router = APIRouter(prefix="/admin/backups", tags=["Restauration"])
CONFIRM_WORD = "RESTAURER"


class ConfirmIn(BaseModel):
    confirm: str


def _key():
    from ..config import DATA_ENCRYPTION_KEYS
    from ..secure_crypto import parse_keyring
    if DATA_ENCRYPTION_KEYS:
        return parse_keyring(DATA_ENCRYPTION_KEYS)
    if not DATA_ENCRYPTION_KEY:
        raise HTTPException(409, "Restauration impossible : aucune clé de chiffrement n'est définie.")
    return load_key(DATA_ENCRYPTION_KEY)


@router.get("")
def list_all(admin: models.User = Depends(require_role(models.Role.admin))):
    return list_backups(BACKUP_DIR)


@router.post("/{name}/verifier")
def verify(name: str, admin: models.User = Depends(require_role(models.Role.admin)), db: Session = Depends(get_db)):
    try:
        summary = prepare_restore(BACKUP_DIR, name, RESTORE_PENDING_DIR, _key(), verify_only=True)
    except ValueError as exc:
        raise HTTPException(400, f"Sauvegarde refusée : {exc}")
    except FileNotFoundError:
        raise HTTPException(404, "Sauvegarde introuvable")
    audit(admin.id, "verification_sauvegarde", name, {"fichiers": summary["count"]})
    return summary


@router.post("/{name}/restaurer")
def restore(name: str, data: ConfirmIn, admin: models.User = Depends(require_role(models.Role.admin)),
            db: Session = Depends(get_db)):
    if not DATABASE_URL.startswith("sqlite:///"):
        raise HTTPException(409, "La restauration depuis l'application ne concerne que SQLite. Pour PostgreSQL, utilisez les sauvegardes de l'hébergeur.")
    if data.confirm.strip() != CONFIRM_WORD:
        raise HTTPException(422, f"Pour confirmer, saisissez exactement {CONFIRM_WORD}.")
    try:
        summary = prepare_restore(BACKUP_DIR, name, RESTORE_PENDING_DIR, _key())
    except ValueError as exc:
        raise HTTPException(400, f"Sauvegarde refusée : {exc}")
    except FileNotFoundError:
        raise HTTPException(404, "Sauvegarde introuvable")
    audit(admin.id, "restauration_preparee", name, {"fichiers": summary["count"]})
    return {"message": "Restauration préparée. Elle sera appliquée au prochain redémarrage du service. "
                       "L'ancienne base est conservée.", "fichiers": summary["count"]}
