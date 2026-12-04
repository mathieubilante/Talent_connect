"""Journal d'audit : enregistre les opérations sensibles dans leur propre transaction.

Une entrée est écrite même si l'opération principale échoue. Les détails sont masqués
(mots de passe, codes) avant d'être enregistrés.
"""
from datetime import datetime
from typing import Optional

from .secure_crypto import redact

MAX_DETAILS = 500


def audit_details_text(details: Optional[dict]) -> str:
    """Texte court et sûr des détails : données sensibles masquées, longueur limitée."""
    if not details:
        return ""
    return str(redact(details))[:MAX_DETAILS]


def audit(actor_id: Optional[int], action: str, target="", details: Optional[dict] = None) -> None:
    from .database import SessionLocal
    from . import models
    db = SessionLocal()
    try:
        db.add(models.AuditLog(actor_id=actor_id, action=action[:60], target=str(target)[:200],
                               details=audit_details_text(details), created_at=datetime.utcnow()))
        db.commit()
    except Exception as exc:
        db.rollback()
        print(f"[AUDIT] écriture impossible : {exc}", flush=True)
    finally:
        db.close()
