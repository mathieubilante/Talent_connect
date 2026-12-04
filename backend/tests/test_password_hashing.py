import pytest

from app.security import argon2_available, hash_password, needs_rehash, verify_password

try:
    import argon2  # noqa: F401
    HAS_ARGON = True
except ImportError:
    HAS_ARGON = False


def test_mot_de_passe_correct_et_faux():
    h = hash_password("MotDePasse123!")
    assert verify_password("MotDePasse123!", h) is True
    assert verify_password("mauvais", h) is False


def test_ancien_bcrypt_toujours_verifie():
    import bcrypt
    legacy = bcrypt.hashpw(b"ancien123", bcrypt.gensalt()).decode()
    assert verify_password("ancien123", legacy) is True
    assert verify_password("autre", legacy) is False


def test_ancien_bcrypt_a_mettre_a_niveau_quand_argon2_est_present():
    import bcrypt
    legacy = bcrypt.hashpw(b"ancien123", bcrypt.gensalt()).decode()
    if argon2_available():
        assert needs_rehash(legacy) is True


@pytest.mark.skipif(not HAS_ARGON, reason="argon2-cffi non installé : installer avec pip install argon2-cffi")
def test_argon2id_utilise_et_sel_unique():
    a, b = hash_password("Meme123!"), hash_password("Meme123!")
    assert a.startswith("$argon2id$") and b.startswith("$argon2id$")
    assert a != b                                  # sel différent à chaque hachage
    assert verify_password("Meme123!", a) is True
    assert needs_rehash(a) is False
