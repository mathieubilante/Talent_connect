import pytest

from app.backup_core import make_backup, restore_backup
from app.secure_crypto import generate_key_b64, load_key, open_sealed, parse_keyring, seal

K1 = load_key(generate_key_b64())
K2 = load_key(generate_key_b64())
FILES = {"database/talentconnect.db": b"donnees", "documents/a.enc": b"doc"}


def test_donnee_scellee_avec_une_cle_nommee_se_relit_avec_l_anneau():
    blob = seal(b"secret", {"k2": K2, "k1": K1}, "test")
    assert open_sealed(blob, {"k2": K2, "k1": K1}, "test") == b"secret"


def test_ancienne_donnee_relisible_apres_rotation():
    old = seal(b"ancien", K1, "test")                      # format TC1, avec l'ancienne clé
    assert open_sealed(old, {"k1": K1, "k2": K2}, "test") == b"ancien"   # K1 doit rester dans l'anneau


def test_cle_retiree_de_l_anneau_refuse_la_donnee():
    blob = seal(b"x", {"k2": K2}, "test")
    with pytest.raises(ValueError):
        open_sealed(blob, {"k1": K1}, "test")


def test_mauvais_contexte_refuse():
    blob = seal(b"x", {"k2": K2}, "backup")
    with pytest.raises(ValueError):
        open_sealed(blob, {"k2": K2}, "kyc")


def test_sauvegarde_avec_anneau_puis_restauration():
    ring = {"k2": K2, "k1": K1}
    sealed, manifest = make_backup(FILES, ring)
    assert restore_backup(sealed, manifest, ring) == FILES


def test_sauvegarde_ancienne_restaurable_avec_anneau_ou_cle_seule():
    sealed, manifest = make_backup(FILES, K1)              # ancienne façon, une seule clé
    assert restore_backup(sealed, manifest, K1) == FILES


def test_anneau_mal_forme_refuse():
    with pytest.raises(ValueError):
        parse_keyring("pas_de_separateur")
    with pytest.raises(ValueError):
        parse_keyring("")
    with pytest.raises(ValueError):
        parse_keyring(f"a:{generate_key_b64()},a:{generate_key_b64()}")
