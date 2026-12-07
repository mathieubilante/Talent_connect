import os

import pytest

from app.key_provider import EnvKeySource, rotation_spec, validate_ring, get_source
from app.secure_crypto import generate_key_b64, load_key

ENV_KEYS = ("DATA_ENCRYPTION_KEYS", "DATA_ENCRYPTION_KEY", "KEY_SOURCE")


def _env(**values):
    """Positionne les variables d'environnement pour un test, puis les restaure."""
    saved = {k: os.environ.get(k) for k in ENV_KEYS}
    for k in ENV_KEYS:
        os.environ.pop(k, None)
    for k, v in values.items():
        os.environ[k] = v
    return saved


def _restore(saved):
    for k, v in saved.items():
        if v is None:
            os.environ.pop(k, None)
        else:
            os.environ[k] = v


def test_une_seule_cle():
    saved = _env(DATA_ENCRYPTION_KEY=generate_key_b64())
    try:
        ring = EnvKeySource().keyring("backup")
        assert list(ring) == ["k1"] and len(ring["k1"]) == 32
    finally:
        _restore(saved)


def test_anneau_garde_l_ordre():
    a, b = generate_key_b64(), generate_key_b64()
    saved = _env(DATA_ENCRYPTION_KEYS=f"nouvelle:{a},ancienne:{b}")
    try:
        assert list(EnvKeySource().keyring("backup")) == ["nouvelle", "ancienne"]
    finally:
        _restore(saved)


def test_rien_de_configure():
    saved = _env()
    try:
        assert EnvKeySource().keyring("backup") is None
    finally:
        _restore(saved)


def test_usage_inconnu_refuse():
    with pytest.raises(ValueError):
        EnvKeySource().keyring("inconnu")


def test_source_inconnue_refusee():
    saved = _env(KEY_SOURCE="coffre-imaginaire")
    try:
        with pytest.raises(ValueError):
            get_source()
    finally:
        _restore(saved)


def test_rotation_met_la_nouvelle_cle_en_tete():
    old = f"ancienne:{generate_key_b64()}"
    spec = rotation_spec(old)
    assert spec.endswith("," + old)
    first = spec.split(",")[0].split(":")[0]
    assert first.startswith("k") and first != "ancienne"


def test_rotation_sans_cle_precedente():
    spec = rotation_spec("")
    assert "," not in spec and ":" in spec


def test_validation_d_un_anneau():
    assert validate_ring({"k1": load_key(generate_key_b64())}) == []
    assert "aucune clé" in validate_ring({})
    assert any("identifiant" in p for p in validate_ring({"mauvais-id!": load_key(generate_key_b64())}))
