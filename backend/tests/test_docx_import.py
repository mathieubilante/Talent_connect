import io
import zipfile

import pytest

from app.import_rules import detect_format, read_docx

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"


def _docx(rows, with_table=True):
    cells = "".join(
        "<w:tr>" + "".join(f"<w:tc><w:p><w:r><w:t>{v}</w:t></w:r></w:p></w:tc>" for v in r) + "</w:tr>"
        for r in rows)
    body = f"<w:tbl>{cells}</w:tbl>" if with_table else "<w:p><w:r><w:t>texte seul</w:t></w:r></w:p>"
    xml = f'<?xml version="1.0" encoding="UTF-8"?><w:document xmlns:w="{W}"><w:body>{body}</w:body></w:document>'
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("[Content_Types].xml", "<Types/>")
        z.writestr("word/document.xml", xml)
    return buf.getvalue()


def test_detection_docx_avant_le_zip():
    assert detect_format(_docx([["titre"], ["Stage"]])) == "docx"


def test_lecture_du_tableau():
    headers, rows = read_docx(_docx([["Titre", "Lieu"], ["Stage Python", "Lomé"], ["Comptable", "Kara"]]))
    assert headers == ["titre", "lieu"]
    assert rows[0][1] == {"titre": "Stage Python", "lieu": "Lomé"}
    assert len(rows) == 2


def test_document_sans_tableau_refuse():
    with pytest.raises(ValueError):
        read_docx(_docx([], with_table=False))
