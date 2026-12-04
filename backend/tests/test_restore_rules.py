import os
import shutil
import tempfile
from datetime import datetime

import pytest

from app.backup_scheduler import run_backup
from app.restore_rules import PENDING_MARKER, apply_pending_restore, list_backups, prepare_restore
from app.secure_crypto import generate_key_b64, load_key

KEY = load_key(generate_key_b64())
FILES = {"database/talentconnect.db": b"base sauvegardee", "documents/cin.enc": b"doc chiffre"}


def _tmp():
    return tempfile.mkdtemp()


def test_liste_des_sauvegardes_les_plus_recentes_d_abord():
    root = _tmp()
    try:
        run_backup(root, KEY, FILES, now=datetime(2026, 11, 1, 2))
        run_backup(root, KEY, FILES, now=datetime(2026, 11, 3, 2))
        names = [b["name"] for b in list_backups(root)]
        assert names == ["20261103_020000", "20261101_020000"]
    finally:
        shutil.rmtree(root, ignore_errors=True)


def test_verification_sans_ecriture():
    root, pending = _tmp(), _tmp()
    try:
        run_backup(root, KEY, FILES, now=datetime(2026, 11, 1, 2))
        summary = prepare_restore(root, "20261101_020000", pending, KEY, verify_only=True)
        assert summary["count"] == 2
        assert not os.path.exists(os.path.join(pending, PENDING_MARKER))
    finally:
        shutil.rmtree(root, ignore_errors=True)
        shutil.rmtree(pending, ignore_errors=True)


def test_nom_dangereux_refuse():
    root, pending = _tmp(), _tmp()
    try:
        with pytest.raises(ValueError):
            prepare_restore(root, "../secret", pending, KEY)
    finally:
        shutil.rmtree(root, ignore_errors=True)
        shutil.rmtree(pending, ignore_errors=True)


def test_application_conserve_l_ancienne_base():
    root, pending = _tmp(), _tmp()
    db_dir = _tmp()
    try:
        db_path = os.path.join(db_dir, "talentconnect.db")
        with open(db_path, "wb") as f:
            f.write(b"ancienne base")
        docs = os.path.join(db_dir, "kyc")
        os.makedirs(docs)
        run_backup(root, KEY, FILES, now=datetime(2026, 11, 1, 2))
        prepare_restore(root, "20261101_020000", pending, KEY)
        assert apply_pending_restore(pending, db_path, docs, "STAMP")
        with open(db_path, "rb") as f:
            assert f.read() == b"base sauvegardee"
        assert any("avant_restauration" in n for n in os.listdir(db_dir)), "l'ancienne base doit être conservée"
        assert not os.path.exists(pending)
    finally:
        shutil.rmtree(root, ignore_errors=True)
        shutil.rmtree(pending, ignore_errors=True)
        shutil.rmtree(db_dir, ignore_errors=True)


def test_sans_restauration_en_attente_rien_ne_change():
    pending = _tmp()
    try:
        assert apply_pending_restore(pending, "/inexistant.db", "/inexistant", "S") is False
    finally:
        shutil.rmtree(pending, ignore_errors=True)
