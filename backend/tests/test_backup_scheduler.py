import os
import shutil
import tempfile
from datetime import datetime, timedelta

import pytest

from app.backup_scheduler import next_run, prune_old, run_backup
from app.backup_core import make_backup
from app.secure_crypto import generate_key_b64, load_key

KEY = load_key(generate_key_b64())
FILES = {"database/talentconnect.db": b"donnees de test", "documents/cin.enc": b"document chiffre"}


def test_prochaine_execution_aujourdhui_ou_demain():
    assert next_run(datetime(2026, 11, 30, 1, 0), 2) == datetime(2026, 11, 30, 2, 0)
    assert next_run(datetime(2026, 11, 30, 3, 0), 2) == datetime(2026, 12, 1, 2, 0)
    assert next_run(datetime(2026, 11, 30, 2, 0), 2) == datetime(2026, 12, 1, 2, 0)


def test_sauvegarde_creee_et_verifiee():
    root = tempfile.mkdtemp()
    try:
        folder = run_backup(root, KEY, FILES, now=datetime(2026, 11, 30, 2, 0))
        assert os.path.isfile(os.path.join(folder, "sauvegarde.tcbak"))
        assert os.path.isfile(os.path.join(folder, "manifeste.json"))
    finally:
        shutil.rmtree(root, ignore_errors=True)


def test_sauvegarde_sans_la_bonne_cle_est_refusee():
    root = tempfile.mkdtemp()
    try:
        other = load_key(generate_key_b64())
        sealed, manifest = make_backup(FILES, KEY)
        with pytest.raises(ValueError):
            from app.backup_core import restore_backup
            restore_backup(sealed, manifest, other)
    finally:
        shutil.rmtree(root, ignore_errors=True)


def test_ne_garde_que_les_plus_recentes():
    root = tempfile.mkdtemp()
    try:
        for day in range(1, 6):
            run_backup(root, KEY, FILES, now=datetime(2026, 11, day, 2, 0))
        kept = prune_old(root, keep=3)
        remaining = sorted(os.listdir(root))
        assert kept == 3
        assert remaining == ["20261103_020000", "20261104_020000", "20261105_020000"]
    finally:
        shutil.rmtree(root, ignore_errors=True)
