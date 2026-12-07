"""Connexion avec GitHub et LinkedIn : départ (redirection) et retour (échange du code, puis session)."""
import base64
import json
from urllib.parse import quote

import httpx
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from ..config import (FRONTEND_URL, GITHUB_CLIENT_ID, GITHUB_CLIENT_SECRET, LINKEDIN_CLIENT_ID,
                      LINKEDIN_CLIENT_SECRET, PUBLIC_API_URL, SECRET_KEY)
from ..database import get_db
from ..social_login import PROVIDERS, authorize_url, make_state, parse_state
from .auth import social_login

router = APIRouter(prefix="/auth/oauth", tags=["Connexion sociale"])
HTTP_TIMEOUT = 15


def _credentials(provider: str):
    if provider == "github":
        return GITHUB_CLIENT_ID, GITHUB_CLIENT_SECRET
    if provider == "linkedin":
        return LINKEDIN_CLIENT_ID, LINKEDIN_CLIENT_SECRET
    raise HTTPException(404, "Fournisseur inconnu")


def _redirect_uri(provider: str) -> str:
    return f"{PUBLIC_API_URL}/auth/oauth/{provider}/callback"


@router.get("/{provider}/start")
def start(provider: str, role: str = "candidate"):
    client_id, _ = _credentials(provider)
    if not client_id:
        raise HTTPException(503, "Cette méthode de connexion n'est pas configurée sur le serveur.")
    try:
        state = make_state(provider, role, SECRET_KEY)
    except ValueError:
        raise HTTPException(400, "Rôle invalide")
    return RedirectResponse(authorize_url(provider, client_id, _redirect_uri(provider), state))


def _fetch_email_and_name(provider: str, code: str):
    client_id, client_secret = _credentials(provider)
    token_resp = httpx.post(PROVIDERS[provider]["token"], timeout=HTTP_TIMEOUT,
                            headers={"Accept": "application/json"},
                            data={"client_id": client_id, "client_secret": client_secret, "code": code,
                                  "redirect_uri": _redirect_uri(provider), "grant_type": "authorization_code"})
    access = token_resp.json().get("access_token")
    if not access:
        raise ValueError("jeton absent")
    if provider == "github":
        headers = {"Authorization": f"Bearer {access}", "Accept": "application/vnd.github+json"}
        user = httpx.get("https://api.github.com/user", headers=headers, timeout=HTTP_TIMEOUT).json()
        emails = httpx.get("https://api.github.com/user/emails", headers=headers, timeout=HTTP_TIMEOUT).json()
        email = next((e["email"] for e in emails if e.get("primary") and e.get("verified")), None)
        return email, user.get("name") or user.get("login")
    info = httpx.get("https://api.linkedin.com/v2/userinfo", headers={"Authorization": f"Bearer {access}"},
                     timeout=HTTP_TIMEOUT).json()
    email = info.get("email") if info.get("email_verified") else None
    return email, info.get("name")


def _back_to_site(fragment: str) -> RedirectResponse:
    return RedirectResponse(f"{FRONTEND_URL}/oauth-retour#{fragment}", status_code=302)


@router.get("/{provider}/callback")
def callback(provider: str, request: Request, code: str = "", state: str = "", error: str = "",
             db: Session = Depends(get_db)):
    if error or not code:
        return _back_to_site("erreur=" + quote("Connexion annulée ou refusée."))
    try:
        role = parse_state(state, SECRET_KEY, provider)
    except ValueError as exc:
        return _back_to_site("erreur=" + quote(str(exc)))
    try:
        email, name = _fetch_email_and_name(provider, code)
    except Exception:
        return _back_to_site("erreur=" + quote("Impossible de récupérer une adresse e-mail vérifiée. Réessayez."))
    if not email:
        return _back_to_site("erreur=" + quote("Votre adresse e-mail n'est pas vérifiée chez ce fournisseur."))
    try:
        token = social_login(db, request, email, name, role)
    except HTTPException as exc:
        return _back_to_site("erreur=" + quote(str(exc.detail)))
    # Dates converties en texte (format identique à la connexion Google) : sinon JSON ne peut pas les écrire
    data = token.model_dump(mode="json") if hasattr(token, "model_dump") else json.loads(json.dumps(dict(token), default=str))
    payload = base64.urlsafe_b64encode(json.dumps(data).encode()).decode()
    return _back_to_site("r=" + payload)
