"""Connexion avec GitHub et LinkedIn (OAuth 2.0). Fonctions pures : aucune requête réseau ici.

Sécurité :
- le paramètre « state » est signé (HMAC) et daté : il empêche qu'une réponse soit détournée ou rejouée ;
- le rôle choisi (candidat ou entreprise) est transporté dans ce paramètre signé.
"""
import base64
import hashlib
import hmac
import json
import secrets
import time
import urllib.parse

PROVIDERS = {
    "github": {
        "authorize": "https://github.com/login/oauth/authorize",
        "token": "https://github.com/login/oauth/access_token",
        "scope": "read:user user:email",
    },
    "linkedin": {
        "authorize": "https://www.linkedin.com/oauth/v2/authorization",
        "token": "https://www.linkedin.com/oauth/v2/accessToken",
        "scope": "openid profile email",
    },
}
STATE_TTL_SECONDS = 600
ROLES = ("candidate", "company")


def _sign(body: str, secret: str) -> str:
    return hmac.new(secret.encode(), body.encode(), hashlib.sha256).hexdigest()


def make_state(provider: str, role: str, secret: str, now: float = None) -> str:
    if provider not in PROVIDERS or role not in ROLES:
        raise ValueError("fournisseur ou rôle invalide")
    payload = {"p": provider, "r": role, "t": int(now or time.time()), "n": secrets.token_urlsafe(8)}
    body = base64.urlsafe_b64encode(json.dumps(payload, separators=(",", ":")).encode()).decode().rstrip("=")
    return f"{body}.{_sign(body, secret)}"


def parse_state(state: str, secret: str, provider: str, now: float = None) -> str:
    """Retourne le rôle si l'état est authentique, du bon fournisseur et encore valable. Lève ValueError sinon."""
    try:
        body, signature = state.rsplit(".", 1)
    except (ValueError, AttributeError):
        raise ValueError("Réponse de connexion invalide. Recommencez.")
    if not hmac.compare_digest(signature, _sign(body, secret)):
        raise ValueError("Réponse de connexion invalide. Recommencez.")
    data = json.loads(base64.urlsafe_b64decode(body + "=" * (-len(body) % 4)))
    if data.get("p") != provider:
        raise ValueError("Réponse de connexion invalide. Recommencez.")
    if int(now or time.time()) - int(data.get("t", 0)) > STATE_TTL_SECONDS:
        raise ValueError("La connexion a expiré. Recommencez.")
    if data.get("r") not in ROLES:
        raise ValueError("Rôle invalide. Recommencez.")
    return data["r"]


def authorize_url(provider: str, client_id: str, redirect_uri: str, state: str) -> str:
    query = urllib.parse.urlencode({
        "response_type": "code",
        "client_id": client_id,
        "redirect_uri": redirect_uri,
        "scope": PROVIDERS[provider]["scope"],
        "state": state,
    })
    return f"{PROVIDERS[provider]['authorize']}?{query}"
