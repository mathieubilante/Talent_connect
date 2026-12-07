import pytest

from app.social_login import authorize_url, make_state, parse_state

SECRET = "secret-de-test-tres-long-0123456789"


def test_aller_retour_de_l_etat():
    state = make_state("github", "company", SECRET)
    assert parse_state(state, SECRET, "github") == "company"


def test_etat_falsifie_refuse():
    state = make_state("linkedin", "candidate", SECRET)
    body, sig = state.rsplit(".", 1)
    with pytest.raises(ValueError):
        parse_state(body + "." + "0" * len(sig), SECRET, "linkedin")


def test_etat_d_un_autre_fournisseur_refuse():
    state = make_state("github", "candidate", SECRET)
    with pytest.raises(ValueError):
        parse_state(state, SECRET, "linkedin")


def test_etat_expire_refuse():
    state = make_state("github", "candidate", SECRET, now=1_000_000)
    with pytest.raises(ValueError):
        parse_state(state, SECRET, "github", now=1_000_000 + 601)


def test_autre_cle_refusee():
    state = make_state("github", "candidate", SECRET)
    with pytest.raises(ValueError):
        parse_state(state, "une-autre-cle-tres-longue-0123456789", "github")


def test_role_inconnu_refuse():
    with pytest.raises(ValueError):
        make_state("github", "administrateur", SECRET)


def test_url_d_autorisation_contient_scope_et_etat():
    url = authorize_url("linkedin", "CID", "https://api.exemple/auth/oauth/linkedin/callback", "ETAT")
    assert url.startswith("https://www.linkedin.com/oauth/v2/authorization?")
    assert "scope=openid+profile+email" in url and "state=ETAT" in url and "client_id=CID" in url
    assert "response_type=code" in url
