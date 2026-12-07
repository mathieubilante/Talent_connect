"""Sauvegarde automatique chiffrée : une fois par jour, à l'heure choisie.

Chaque sauvegarde est RELUE et VÉRIFIÉE juste après sa création (empreintes et déchiffrement).
Seules les N plus récentes sont conservées. Sans DATA_ENCRYPTION_KEY, rien n'est fait.
"""
import json
import os
import shutil
import threading
import time
from datetime import datetime, timedelta
from typing import Callable, Dict

from .backup_core import make_backup, restore_backup


def next_run(now: datetime, hour: int) -> datetime:
    """Prochaine date d'exécution à l'heure donnée (aujourd'hui si elle n'est pas passée, sinon demain)."""
    target = now.replace(hour=hour, minute=0, second=0, microsecond=0)
    if target <= now:
        target += timedelta(days=1)
    return target


def run_backup(out_root: str, key: bytes, files: Dict[str, bytes], now: datetime = None) -> str:
    """Crée une sauvegarde chiffrée, la relit et la vérifie. Retourne le dossier créé. Lève une erreur si la vérification échoue."""
    now = now or datetime.utcnow()
    folder = os.path.join(out_root, now.strftime("%Y%m%d_%H%M%S"))
    os.makedirs(folder, exist_ok=True)
    sealed, manifest = make_backup(files, key)
    archive_path = os.path.join(folder, "sauvegarde.tcbak")
    manifest_path = os.path.join(folder, "manifeste.json")
    with open(archive_path, "wb") as f:
        f.write(sealed)
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    # Vérification : on relit les fichiers écrits et on contrôle le contenu
    with open(archive_path, "rb") as f:
        sealed_back = f.read()
    with open(manifest_path, "r", encoding="utf-8") as f:
        manifest_back = json.load(f)
    restored = restore_backup(sealed_back, manifest_back, key)
    if restored != files:
        shutil.rmtree(folder, ignore_errors=True)
        raise ValueError("vérification de la sauvegarde échouée : sauvegarde supprimée")
    return folder


def prune_old(out_root: str, keep: int) -> int:
    """Supprime les sauvegardes les plus anciennes au-delà de « keep ». Retourne le nombre conservé."""
    if not os.path.isdir(out_root):
        return 0
    folders = sorted(d for d in os.listdir(out_root) if os.path.isdir(os.path.join(out_root, d)))
    if keep > 0:
        for old in folders[:-keep]:
            shutil.rmtree(os.path.join(out_root, old), ignore_errors=True)
        return min(len(folders), keep)
    return len(folders)


def start_scheduler(collect_files: Callable[[], Dict[str, bytes]], out_root: str, keys, hour: int, keep: int,
                    offsite_url: str = "", offsite_token: str = "") -> None:
    """Lance la sauvegarde quotidienne dans un fil d'exécution séparé (sans bloquer le site). « keys » : clé ou anneau."""

    def loop():
        while True:
            now = datetime.utcnow()
            time.sleep(max(60, (next_run(now, hour) - now).total_seconds()))
            try:
                folder = run_backup(out_root, keys, collect_files())
                prune_old(out_root, keep)
                print(f"[SAUVEGARDE] créée et vérifiée : {folder}", flush=True)
                if offsite_url:
                    from .offsite import upload_backup
                    upload_backup(folder, offsite_url, offsite_token)
                    print("[SAUVEGARDE] copie envoyée hors de l'hébergeur", flush=True)
            except Exception as exc:
                print(f"[SAUVEGARDE] échec : {exc}", flush=True)

    threading.Thread(target=loop, daemon=True, name="sauvegarde-quotidienne").start()
