"""Copie des sauvegardes hors de l'hébergeur (stockage distant en HTTPS).

Les fichiers envoyés sont DÉJÀ chiffrés (archive .tcbak et manifeste) : le stockage distant ne voit jamais de données en clair.
Activé seulement si BACKUP_OFFSITE_URL est défini. Une adresse sans HTTPS est refusée (sauf localhost pour les tests).
"""
import os
from urllib.parse import urlparse

FILES = ("sauvegarde.tcbak", "manifeste.json")
TIMEOUT = 60


def check_url(base_url: str) -> str:
    parsed = urlparse(base_url)
    local = parsed.hostname in ("localhost", "127.0.0.1")
    if parsed.scheme != "https" and not (parsed.scheme == "http" and local):
        raise ValueError("Adresse de copie refusée : HTTPS obligatoire")
    if not parsed.netloc:
        raise ValueError("Adresse de copie invalide")
    return base_url.rstrip("/")


def target_urls(base_url: str, backup_name: str) -> list:
    base = check_url(base_url)
    if "/" in backup_name or "\\" in backup_name or ".." in backup_name:
        raise ValueError("Nom de sauvegarde invalide")
    return [f"{base}/{backup_name}/{f}" for f in FILES]


def upload_backup(folder: str, base_url: str, token: str) -> int:
    """Envoie les fichiers chiffrés d'une sauvegarde. Retourne le nombre de fichiers envoyés."""
    import httpx  # chargé ici : la bibliothèque n'est nécessaire que pour l'envoi
    name = os.path.basename(folder.rstrip("/\\"))
    urls = target_urls(base_url, name)
    sent = 0
    for url, fname in zip(urls, FILES):
        with open(os.path.join(folder, fname), "rb") as f:
            content = f.read()
        resp = httpx.put(url, content=content, timeout=TIMEOUT,
                         headers={"Authorization": f"Bearer {token}", "Content-Type": "application/octet-stream"})
        if resp.status_code >= 300:
            raise RuntimeError(f"Copie refusée par le stockage distant (code {resp.status_code})")
        sent += 1
    return sent
