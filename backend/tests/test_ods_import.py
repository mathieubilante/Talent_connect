import io
import zipfile

from app.import_rules import detect_format, read_ods


def _ods(rows):
    cells = ""
    for r in rows:
        cells += "<table:table-row>" + "".join(
            f'<table:table-cell office:value-type="string"><text:p>{v}</text:p></table:table-cell>' for v in r
        ) + "</table:table-row>"
    content = ('<?xml version="1.0" encoding="UTF-8"?>'
               '<office:document-content xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" '
               'xmlns:table="urn:oasis:names:tc:opendocument:xmlns:table:1.0" '
               'xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0"><office:body><office:spreadsheet>'
               f'<table:table table:name="Offres">{cells}</table:table></office:spreadsheet></office:body></office:document-content>')
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("mimetype", "application/vnd.oasis.opendocument.spreadsheet")
        z.writestr("content.xml", content)
    return buf.getvalue()


def test_reconnaissance_du_format_ods():
    assert detect_format(_ods([["titre"], ["Stage"]])) == "ods"


def test_lecture_des_lignes_et_en_tetes():
    headers, rows = read_ods(_ods([["Titre", "Type"], ["Stage Python", "stage"], ["Comptable", "emploi"]]))
    assert headers == ["titre", "type"]
    assert rows[0][1] == {"titre": "Stage Python", "type": "stage"}
    assert len(rows) == 2


def test_ligne_vide_ignoree():
    headers, rows = read_ods(_ods([["Titre"], [""], ["Stage"]]))
    assert len(rows) == 1
