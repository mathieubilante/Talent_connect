"""Exports de données (CSV et Excel) : fonctions pures, sans base de données.

Protection : une cellule qui commence par = + - @ peut être interprétée comme une formule par Excel
(injection de formule). Elle est préfixée par une apostrophe pour rester du texte.
"""
import csv
import io
import zipfile
from typing import Iterable, List, Sequence
from xml.sax.saxutils import escape

CSV_SEPARATOR = ";"          # séparateur utilisé par Excel en français


def _cell(value) -> str:
    text = "" if value is None else str(value)
    if text[:1] in ("=", "+", "-", "@"):
        text = "'" + text
    return text


def to_csv_bytes(headers: Sequence[str], rows: Iterable[Sequence]) -> bytes:
    """CSV encodé en UTF-8 avec marque d'ordre (BOM) : Excel affiche correctement les accents."""
    buf = io.StringIO()
    writer = csv.writer(buf, delimiter=CSV_SEPARATOR, lineterminator="\r\n")
    writer.writerow(list(headers))
    for row in rows:
        writer.writerow([_cell(v) for v in row])
    return ("\ufeff" + buf.getvalue()).encode("utf-8")


def to_xlsx_bytes(headers: Sequence[str], rows: Iterable[Sequence], sheet_title: str = "Export") -> bytes:
    from openpyxl import Workbook                   # dépendance listée dans requirements.txt
    from openpyxl.styles import Font
    wb = Workbook()
    ws = wb.active
    ws.title = sheet_title[:31]
    ws.append(list(headers))
    for cell in ws[1]:
        cell.font = Font(bold=True)
    for row in rows:
        ws.append([_cell(v) if isinstance(v, str) else v for v in row])
    ws.freeze_panes = "A2"
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


ODS_MIME = "application/vnd.oasis.opendocument.spreadsheet"


def to_ods_bytes(headers: Sequence[str], rows: Iterable[Sequence], sheet_title: str = "Export") -> bytes:
    """Tableur ODS (LibreOffice, OpenOffice). Le fichier 'mimetype' est placé en premier et non compressé, comme l'exige le format."""
    def cell(value) -> str:
        text = escape(_cell(value))
        return f'<table:table-cell office:value-type="string"><text:p>{text}</text:p></table:table-cell>'
    body = "".join("<table:table-row>" + "".join(cell(v) for v in r) + "</table:table-row>"
                   for r in [list(headers)] + [list(r) for r in rows])
    content = ('<?xml version="1.0" encoding="UTF-8"?>'
               '<office:document-content xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" '
               'xmlns:table="urn:oasis:names:tc:opendocument:xmlns:table:1.0" '
               'xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0" office:version="1.2">'
               '<office:body><office:spreadsheet>'
               f'<table:table table:name="{escape(sheet_title[:31])}">{body}</table:table>'
               '</office:spreadsheet></office:body></office:document-content>')
    manifest = ('<?xml version="1.0" encoding="UTF-8"?>'
                '<manifest:manifest xmlns:manifest="urn:oasis:names:tc:opendocument:xmlns:manifest:1.0" manifest:version="1.2">'
                f'<manifest:file-entry manifest:full-path="/" manifest:media-type="{ODS_MIME}"/>'
                '<manifest:file-entry manifest:full-path="content.xml" manifest:media-type="text/xml"/>'
                '</manifest:manifest>')
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        mime_info = zipfile.ZipInfo("mimetype")
        mime_info.compress_type = zipfile.ZIP_STORED
        z.writestr(mime_info, ODS_MIME)
        z.writestr("META-INF/manifest.xml", manifest, compress_type=zipfile.ZIP_DEFLATED)
        z.writestr("content.xml", content, compress_type=zipfile.ZIP_DEFLATED)
    return buf.getvalue()


def to_yaml_bytes(headers: Sequence[str], rows: Iterable[Sequence]) -> bytes:
    """YAML : une liste d'enregistrements (une entrée par ligne). Écriture uniquement, avec PyYAML."""
    try:
        import yaml
    except ImportError:
        raise ValueError("Export YAML indisponible sur le serveur (PyYAML non installé)")
    records = [{str(h): _cell(v) if isinstance(v, str) else v for h, v in zip(headers, r)} for r in rows]
    return yaml.safe_dump(records, allow_unicode=True, sort_keys=False).encode("utf-8")
