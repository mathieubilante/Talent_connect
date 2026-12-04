import csv
import io
from datetime import datetime

from app.export_rules import to_csv_bytes, to_xlsx_bytes


def test_csv_avec_bom_et_separateur_point_virgule():
    data = to_csv_bytes(["Titre", "Lieu"], [["Stage Python", "Lomé"]])
    assert data.startswith("\ufeff".encode("utf-8"))
    rows = list(csv.reader(io.StringIO(data.decode("utf-8-sig")), delimiter=";"))
    assert rows == [["Titre", "Lieu"], ["Stage Python", "Lomé"]]


def test_accents_conserves():
    data = to_csv_bytes(["Nom"], [["Éléonore Ménard"]]).decode("utf-8-sig")
    assert "Éléonore Ménard" in data


def test_injection_de_formule_neutralisee():
    data = to_csv_bytes(["Titre"], [["=HYPERLINK(\"http://x\")"], ["+1+1"], ["@SUM(A1)"], ["-2"]]).decode("utf-8-sig")
    assert "'=HYPERLINK" in data and "'+1+1" in data and "'@SUM" in data and "'-2" in data


def test_valeurs_vides_et_nombres():
    data = to_csv_bytes(["A", "B"], [[None, 42]]).decode("utf-8-sig")
    assert data.splitlines()[1] == ";42" or data.splitlines()[1] == ";42\r"


def test_xlsx_lisible_avec_en_tetes_et_donnees():
    from openpyxl import load_workbook
    data = to_xlsx_bytes(["Titre", "Date"], [["Stage Python", "01/12/2026"], ["=2+2", "x"]], "Offres")
    ws = load_workbook(io.BytesIO(data)).active
    assert ws.title == "Offres"
    assert ws["A1"].value == "Titre" and ws["A2"].value == "Stage Python"
    assert ws["A3"].value == "'=2+2"          # formule neutralisée
