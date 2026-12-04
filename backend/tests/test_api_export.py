from tests.helpers import H, create_offer, register


def test_entreprise_exporte_ses_offres_en_csv(client):
    _, comp = register(client, role="company", name="Entreprise Export SARL")
    create_offer(client, comp, title="Stage Export Test")
    r = client.get("/export/offers?format=csv", headers=H(comp))
    assert r.status_code == 200
    assert "attachment" in r.headers["content-disposition"]
    assert "Stage Export Test" in r.content.decode("utf-8-sig")


def test_entreprise_exporte_en_xlsx(client):
    _, comp = register(client, role="company", name="Entreprise Excel SARL")
    create_offer(client, comp, title="Stage Excel Test")
    r = client.get("/export/offers?format=xlsx", headers=H(comp))
    assert r.status_code == 200 and r.content[:2] == b"PK"


def test_candidatures_exportees(client):
    _, comp = register(client, role="company", name="Entreprise Candidatures SARL")
    create_offer(client, comp, title="Stage Candidatures Test")
    r = client.get("/export/applications?format=csv", headers=H(comp))
    assert r.status_code == 200 and "Candidat" in r.content.decode("utf-8-sig")


def test_candidat_ne_peut_pas_exporter(client):
    _, cand = register(client)
    assert client.get("/export/offers?format=csv", headers=H(cand)).status_code == 403


def test_format_inconnu_refuse(client):
    _, comp = register(client, role="company", name="Entreprise Format SARL")
    assert client.get("/export/offers?format=pdf", headers=H(comp)).status_code == 400
