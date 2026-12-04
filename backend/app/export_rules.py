"""Exports de données (CSV et Excel) : fonctions pures, sans base de données.

Protection : une cellule qui commence par = + - @ peut être interprétée comme une formule par Excel
(injection de formule). Elle est préfixée par une apostrophe pour rester du texte.
"""
import csv
import io
from typing import Iterable, List, Sequence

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
