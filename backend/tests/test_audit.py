from app.audit import audit_details_text, MAX_DETAILS


def test_details_masques_pour_les_donnees_sensibles():
    text = audit_details_text({"decision": "approved", "password": "secret1", "otp_code": "123456"})
    assert "secret1" not in text and "123456" not in text
    assert "approved" in text


def test_details_vides():
    assert audit_details_text(None) == ""
    assert audit_details_text({}) == ""


def test_details_longueur_limitee():
    assert len(audit_details_text({"x": "a" * 2000})) <= MAX_DETAILS
