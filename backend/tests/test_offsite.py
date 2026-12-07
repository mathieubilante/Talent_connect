import os
import shutil
import sys
import tempfile
import types

import pytest

import app.offsite as offsite


def test_https_accepte():
    assert offsite.check_url("https://stockage.exemple.tg/sauv/") == "https://stockage.exemple.tg/sauv"


def test_http_distant_refuse():
    with pytest.raises(ValueError):
        offsite.check_url("http://stockage.exemple.tg")


def test_localhost_accepte_pour_les_tests():
    assert offsite.check_url("http://localhost:9000") == "http://localhost:9000"


def test_nom_dangereux_refuse():
    with pytest.raises(ValueError):
        offsite.target_urls("https://stockage.exemple.tg", "../secret")


def test_envoi_des_fichiers_chiffres_uniquement():
    folder = tempfile.mkdtemp()
    saved = sys.modules.get("httpx")
    try:
        with open(os.path.join(folder, "sauvegarde.tcbak"), "wb") as f:
            f.write(b"chiffre")
        with open(os.path.join(folder, "manifeste.json"), "w") as f:
            f.write("{}")
        sent = []

        class Resp:
            status_code = 201

        fake = types.ModuleType("httpx")

        def fake_put(url, content, timeout, headers):
            sent.append((url, content, headers["Authorization"]))
            return Resp()

        fake.put = fake_put
        sys.modules["httpx"] = fake
        count = offsite.upload_backup(folder, "https://stockage.exemple.tg", "JETON")
        assert count == 2
        assert {c for _, c, _ in sent} == {b"chiffre", b"{}"}
        assert all(auth == "Bearer JETON" for _, _, auth in sent)
    finally:
        if saved is None:
            sys.modules.pop("httpx", None)
        else:
            sys.modules["httpx"] = saved
        shutil.rmtree(folder, ignore_errors=True)
