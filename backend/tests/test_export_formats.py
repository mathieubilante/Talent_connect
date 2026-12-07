import io
import zipfile

import pytest

from app.export_rules import to_ods_bytes, to_yaml_bytes
from app.import_rules import read_ods

HEADERS = ["Titre", "Lieu"]
ROWS = [["Stage Python", "Lomé"], ["Comptable", "Kara & Co"]]


def test_ods_mimetype_en_premier_et_non_compresse():
    data = to_ods_bytes(HEADERS, ROWS)
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        first = z.infolist()[0]
        assert first.filename == "mimetype" and first.compress_type == zipfile.ZIP_STORED
        assert z.read("mimetype").startswith(b"application/vnd.oasis.opendocument.spreadsheet")


def test_ods_relisible_par_notre_import():
    headers, rows = read_ods(to_ods_bytes(HEADERS, ROWS))
    assert headers == ["titre", "lieu"]
    assert rows[1][1] == {"titre": "Comptable", "lieu": "Kara & Co"}


def test_ods_protege_contre_les_formules():
    headers, rows = read_ods(to_ods_bytes(["Titre"], [["=HYPERLINK(\"x\")"]]))
    assert rows[0][1]["titre"].startswith("'=")


def test_yaml_aller_retour():
    yaml = pytest.importorskip("yaml")
    data = yaml.safe_load(to_yaml_bytes(HEADERS, ROWS).decode("utf-8"))
    assert data[0] == {"Titre": "Stage Python", "Lieu": "Lomé"}
    assert len(data) == 2
