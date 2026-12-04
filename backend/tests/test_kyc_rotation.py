import base64
import hashlib

import pytest
from cryptography.fernet import Fernet, InvalidToken

import app.crypto as crypto
from app.secure_crypto import generate_key_b64


def _set(name, value):
    old = getattr(crypto, name)
    setattr(crypto, name, value)
    return old


def test_nouveau_document_chiffre_et_relisible():
    data = b"%PDF-1.7 CIN confidentielle"
    enc = crypto.encrypt_bytes(data)
    assert enc.startswith(b"TC2") and b"confidentielle" not in enc
    assert crypto.decrypt_bytes(enc) == data


def test_ancien_document_fernet_toujours_lisible():
    dev = hashlib.sha256(("kyc:" + crypto.SECRET_KEY).encode()).digest()
    old_token = Fernet(base64.urlsafe_b64encode(dev)).encrypt(b"ancien document")
    assert crypto.decrypt_bytes(old_token) == b"ancien document"


def test_rotation_des_cles_pour_les_documents():
    old_key, new_key = generate_key_b64(), generate_key_b64()
    prev_keys, prev_kyc = _set("KYC_ENCRYPTION_KEYS", ""), None
    try:
        # avant la rotation : clé ancienne
        crypto.KYC_ENCRYPTION_KEYS = f"ancienne:{old_key}"
        enc_old = crypto.encrypt_bytes(b"doc v1")
        # après la rotation : nouvelle clé en tête, ancienne conservée
        crypto.KYC_ENCRYPTION_KEYS = f"nouvelle:{new_key},ancienne:{old_key}"
        assert crypto.decrypt_bytes(enc_old) == b"doc v1"
        enc_new = crypto.encrypt_bytes(b"doc v2")
        assert crypto.decrypt_bytes(enc_new) == b"doc v2"
    finally:
        crypto.KYC_ENCRYPTION_KEYS = prev_keys


def test_document_dont_la_cle_a_ete_retiree_est_refuse():
    k1, k2 = generate_key_b64(), generate_key_b64()
    prev = crypto.KYC_ENCRYPTION_KEYS
    try:
        crypto.KYC_ENCRYPTION_KEYS = f"a:{k1}"
        enc = crypto.encrypt_bytes(b"x")
        crypto.KYC_ENCRYPTION_KEYS = f"b:{k2}"
        with pytest.raises(InvalidToken):
            crypto.decrypt_bytes(enc)
    finally:
        crypto.KYC_ENCRYPTION_KEYS = prev


def test_fichier_altere_detecte_comme_avant():
    enc = bytearray(crypto.encrypt_bytes(b"document"))
    enc[-5] ^= 0x01
    with pytest.raises(InvalidToken):
        crypto.decrypt_bytes(bytes(enc))
