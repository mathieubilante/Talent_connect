"""Restauration sûre : la restauration est PRÉPARÉE, puis APPLIQUÉE au démarrage, avant l'ouverture de la base.

Principe :
- prepare_restore() écrit la sauvegarde vérifiée dans un dossier « en attente » (la base active n'est pas touchée) ;
- apply_pending_restore() (appelée avant la création de la connexion) remplace la base et les documents,
  en conservant l'ancienne base sous un autre nom. Une restauration ne peut pas être perdue : l'ancienne reste là.
"""
import json
import os
import shutil
from datetime import datetime
from typing import Dict, List

PENDING_MARKER = "RESTAURATION_EN_ATTENTE.json"


def list_backups(backup_dir: str) -> List[Dict]:
    """Sauvegardes disponibles (dossiers contenant une archive), les plus récentes d'abord."""
    if not os.path.isdir(backup_dir):
        return []
    out = []
    for name in sorted(os.listdir(backup_dir), reverse=True):
        folder = os.path.join(backup_dir, name)
        archive = os.path.join(folder, "sauvegarde.tcbak")
        if os.path.isfile(archive):
            out.append({"name": name, "size": os.path.getsize(archive)})
    return out


def prepare_restore(backup_dir: str, name: str, pending_dir: str, key: bytes, verify_only: bool = False) -> Dict:
    """Vérifie une sauvegarde puis, sauf demande de simple vérification, la prépare pour le prochain démarrage."""
    from .backup_core import restore_backup
    # Refus de tout nom qui pourrait sortir du dossier des sauvegardes (sous Windows comme sous Linux)
    if not name or name in (".", "..") or ".." in name or "/" in name or "\\" in name or ":" in name:
        raise ValueError("Nom de sauvegarde invalide")
    folder = os.path.join(backup_dir, name)
    if os.path.commonpath([os.path.realpath(folder), os.path.realpath(backup_dir)]) != os.path.realpath(backup_dir):
        raise ValueError("Nom de sauvegarde invalide")
    with open(os.path.join(folder, "sauvegarde.tcbak"), "rb") as f:
        sealed = f.read()
    with open(os.path.join(folder, "manifeste.json"), "r", encoding="utf-8") as f:
        manifest = json.load(f)
    files = restore_backup(sealed, manifest, key)          # lève une erreur si altérée ou mauvaise clé
    summary = {"name": name, "files": sorted(files.keys()), "count": len(files)}
    if verify_only:
        return summary
    if os.path.isdir(pending_dir):
        shutil.rmtree(pending_dir)
    for rel, content in files.items():
        target = os.path.join(pending_dir, rel)
        os.makedirs(os.path.dirname(target), exist_ok=True)
        with open(target, "wb") as f:
            f.write(content)
    with open(os.path.join(pending_dir, PENDING_MARKER), "w", encoding="utf-8") as f:
        json.dump({"source": name, "prepared_at": datetime.utcnow().isoformat(), "files": summary["files"]}, f, indent=2)
    return summary


def apply_pending_restore(pending_dir: str, db_path: str, docs_dir: str, stamp: str) -> bool:
    """Applique une restauration préparée. L'ancienne base et les anciens documents sont CONSERVÉS. Retourne True si appliquée."""
    marker = os.path.join(pending_dir, PENDING_MARKER)
    if not os.path.isfile(marker):
        return False
    new_db = os.path.join(pending_dir, "database", "talentconnect.db")
    if os.path.isfile(new_db) and db_path:
        if os.path.isfile(db_path):
            shutil.copy2(db_path, f"{db_path}.avant_restauration_{stamp}")
        shutil.copy2(new_db, db_path)
    new_docs = os.path.join(pending_dir, "documents")
    if os.path.isdir(new_docs):
        if os.path.isdir(docs_dir):
            shutil.move(docs_dir, f"{docs_dir}_avant_restauration_{stamp}")
        shutil.copytree(new_docs, docs_dir)
    shutil.rmtree(pending_dir, ignore_errors=True)
    print(f"[RESTAURATION] appliquée depuis la sauvegarde {stamp}. L'ancienne base est conservée.", flush=True)
    return True
