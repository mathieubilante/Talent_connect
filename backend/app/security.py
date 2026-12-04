from datetime import datetime, timedelta
from typing import Optional

import bcrypt
import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from . import models
from .account_rules import subscription_required, trial_info
from .accounts import account_payload, get_or_create_account
from .billing import refresh_subscription
from .config import ALGORITHM, SECRET_KEY, SESSION_MAX_HOURS
from .database import get_db
from .sessions import validate_session

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


# Argon2id (recommandé) quand la bibliothèque argon2-cffi est installée ; bcrypt sinon, et pour les anciens comptes.
try:
    from argon2 import PasswordHasher
    from argon2.exceptions import InvalidHashError, VerifyMismatchError
    _ARGON2 = PasswordHasher()
except ImportError:  # bibliothèque absente : on garde bcrypt, sans rien casser
    _ARGON2 = None


def argon2_available() -> bool:
    return _ARGON2 is not None


def hash_password(password: str) -> str:
    if _ARGON2 is not None:
        return _ARGON2.hash(password)            # Argon2id, sel unique généré automatiquement
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, hashed: str) -> bool:
    if hashed.startswith("$argon2"):
        if _ARGON2 is None:
            return False                         # compte Argon2 sans bibliothèque : on ne peut pas vérifier
        try:
            return _ARGON2.verify(hashed, password)
        except (VerifyMismatchError, InvalidHashError):
            return False
    return bcrypt.checkpw(password.encode(), hashed.encode())


def needs_rehash(hashed: str) -> bool:
    """Vrai si le mot de passe doit être recalculé avec Argon2id (ancien bcrypt, ou paramètres dépassés)."""
    if _ARGON2 is None:
        return False
    if not hashed.startswith("$argon2"):
        return True
    try:
        return _ARGON2.check_needs_rehash(hashed)
    except InvalidHashError:
        return True


def create_access_token(user_id: int, role: str, sid: str) -> str:
    """Jeton signé qui contient l'identifiant de la session (sid) : fermer la session invalide le jeton."""
    expire = datetime.utcnow() + timedelta(hours=SESSION_MAX_HOURS)
    return jwt.encode({"sub": str(user_id), "role": role, "sid": sid, "exp": expire},
                      SECRET_KEY, algorithm=ALGORITHM)


def current_sid(token: str) -> Optional[str]:
    try:
        return jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM]).get("sid")
    except jwt.PyJWTError:
        return None


def get_user_unrestricted(token: str = Depends(oauth2_scheme),
                          db: Session = Depends(get_db)) -> models.User:
    """Utilisateur authentifié, SANS contrôle du statut du compte.
    Réservé à /account/* et aux notifications, pour qu'un essai épuisé puisse voir son état."""
    error = HTTPException(status.HTTP_401_UNAUTHORIZED, "Identifiants invalides",
                          headers={"WWW-Authenticate": "Bearer"})
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user = db.get(models.User, int(payload["sub"]))
    except (jwt.PyJWTError, KeyError, ValueError):
        raise error
    if not user:
        raise error
    sid = payload.get("sid")
    if not sid:                       # jeton sans session (ancien format) : reconnexion nécessaire
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "SESSION_REVOKED: Reconnectez-vous.")
    validate_session(db, sid, user.id)   # fermée, expirée ou inactive : 401
    return user


def get_current_user(user: models.User = Depends(get_user_unrestricted),
                     db: Session = Depends(get_db)) -> models.User:
    """Utilisateur authentifié ET autorisé (compte actif, ou essai non épuisé)."""
    if user.role == models.Role.admin:
        return user
    acc = get_or_create_account(db, user)
    info = trial_info(acc.status, acc.trial_logins_used, acc.trial_limit)
    info["message"] = account_payload(acc)["message"]
    if not info["access_allowed"]:
        raise HTTPException(status.HTTP_403_FORBIDDEN, f"ACCOUNT_REJECTED: {info['message']}")
    now = datetime.utcnow()
    if subscription_required(acc.status, acc.created_at, now):
        raise HTTPException(status.HTTP_403_FORBIDDEN,
                            "SUBSCRIPTION_REQUIRED: Votre période d'utilisation gratuite est terminée. Abonnez-vous pour continuer.")
    # dernière activité (écriture limitée à 1 fois par minute)
    if acc.last_activity_at is None or (now - acc.last_activity_at).total_seconds() > 60:
        acc.last_activity_at = now
        db.commit()
        if acc.status == "active":
            refresh_subscription(db, user)      # un abonnement échu remet le compte à « validé »
    return user


def require_role(*roles: models.Role):
    def checker(user: models.User = Depends(get_current_user)) -> models.User:
        if user.role not in roles:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Accès refusé pour ce rôle")
        return user
    return checker
