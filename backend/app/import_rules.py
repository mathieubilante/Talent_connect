"""Règles pures de l'import d'offres (CSV, XLSX) : détection du format, lecture, validation ligne par ligne."""
import csv
import io
import re
from datetime import date, datetime
from typing import Optional

MAX_IMPORT_BYTES = 1 * 1024 * 1024
MAX_ROWS = 500
REQUIRED_COLUMNS = ["titre", "description", "type"]
OPTIONAL_COLUMNS = ["competences", "lieu", "date_limite"]
OFFER_TYPES = {"emploi", "stage"}


def detect_format(content: bytes) -> Optional[str]:
    """Format réel du fichier d'après son contenu (jamais d'après l'extension)."""
    if content.startswith(b"PK\x03\x04"):
        if _is_ods(content):
            return "ods"
        if _is_docx(content):
            return "docx"
        if _is_xlsx(content):
            return "xlsx"
        return "zip"                     # archive : on en extrait un fichier de données (voir extract_from_zip)
    if b"\x00" in content[:1024]:
        return None                      # binaire inconnu (ex. ancien XLS, exécutable renommé)
    try:
        text = content.decode("utf-8-sig").lstrip()
    except UnicodeDecodeError:
        return None
    if text.startswith(("{", "[")):
        return "json"
    if re.match(r"^(---|[A-Za-z_][\w-]*\s*:|-\s)", text) and "\n" in text:
        return "yaml"
    if text.startswith("<"):
        return "xml"
    return "csv"


def read_json(content: bytes) -> tuple:
    """JSON : une liste d'objets, ou un objet {"offres": [...]}. Clés et valeurs converties en texte."""
    import json
    data = json.loads(content.decode("utf-8-sig"))
    if isinstance(data, dict):
        data = data.get("offres", data.get("offers", []))
    if not isinstance(data, list):
        raise ValueError("JSON : une liste d'offres est attendue")
    headers, rows = [], []
    for i, obj in enumerate(data, start=1):
        if not isinstance(obj, dict):
            raise ValueError("JSON : chaque offre doit être un objet")
        item = {}
        for k, v in obj.items():
            key = _norm_header(k)
            if key not in headers:
                headers.append(key)
            item[key] = "" if v is None else str(v).strip()
        rows.append((i + 1, item))
    return headers, rows


def read_xml(content: bytes) -> tuple:
    """XML : <offres><offre><titre>…</titre>…</offre></offres>. Balises converties en en-têtes."""
    import xml.etree.ElementTree as ET
    root = ET.fromstring(content)
    headers, rows = [], []
    for i, node in enumerate(list(root), start=1):
        if not len(node):
            continue
        item = {}
        for child in node:
            key = _norm_header(child.tag)
            if key not in headers:
                headers.append(key)
            item[key] = (child.text or "").strip()
        rows.append((i + 1, item))
    return headers, rows


def _norm_header(h) -> str:
    return re.sub(r"\s+", "_", str(h or "").strip().lower())


def read_csv(content: bytes) -> tuple:
    text = content.decode("utf-8-sig")
    sample = text[:2000]
    delimiter = ";" if sample.count(";") > sample.count(",") else ","
    reader = csv.reader(io.StringIO(text), delimiter=delimiter)
    rows = [r for r in reader if any(c.strip() for c in r)]
    return _to_dicts(rows)


def read_xlsx(content: bytes) -> tuple:
    from openpyxl import load_workbook          # dépendance listée dans requirements.txt
    wb = load_workbook(io.BytesIO(content), read_only=True, data_only=True)
    sheet = wb.worksheets[0]
    rows = [[("" if c is None else str(c)) for c in r] for r in sheet.iter_rows(values_only=True)]
    rows = [r for r in rows if any(c.strip() for c in r)]
    return _to_dicts(rows)


def _to_dicts(rows: list) -> tuple:
    """Retourne (en-têtes normalisés, liste de dictionnaires avec le numéro de ligne Excel/CSV)."""
    if not rows:
        return [], []
    headers = [_norm_header(h) for h in rows[0]]
    data = []
    for line_no, row in enumerate(rows[1:], start=2):
        item = {headers[i]: (row[i].strip() if i < len(row) and row[i] is not None else "")
                for i in range(len(headers)) if headers[i]}
        data.append((line_no, item))
    return headers, data


def missing_headers(headers: list) -> list:
    return [c for c in REQUIRED_COLUMNS if c not in headers]


def parse_deadline(raw: str) -> Optional[date]:
    raw = (raw or "").strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(raw, fmt).date()
        except ValueError:
            continue
    return None


def validate_row(item: dict, today: date) -> tuple:
    """Retourne (offre propre ou None, liste des erreurs)."""
    errors = []
    title = item.get("titre", "")
    desc = item.get("description", "")
    kind = item.get("type", "").lower()
    if not (3 <= len(title) <= 150):
        errors.append("titre : entre 3 et 150 caractères")
    if not (10 <= len(desc) <= 5000):
        errors.append("description : entre 10 et 5000 caractères")
    if kind not in OFFER_TYPES:
        errors.append("type : « emploi » ou « stage » attendu")
    location = item.get("lieu", "")[:150]
    skills = ", ".join(s.strip() for s in re.split(r"[,;]", item.get("competences", "")) if s.strip())[:1000]
    deadline = None
    if item.get("date_limite", ""):
        deadline = parse_deadline(item["date_limite"])
        if deadline is None:
            errors.append("date_limite : format AAAA-MM-JJ ou JJ/MM/AAAA attendu")
        elif deadline < today:
            errors.append("date_limite : déjà passée")
    if errors:
        return None, errors
    return {"title": title, "description": desc, "offer_type": kind, "location": location,
            "required_skills": skills, "deadline": deadline}, []


def duplicate_key(offer: dict) -> tuple:
    return (offer["title"].strip().lower(), offer["location"].strip().lower())


ODS_T = "urn:oasis:names:tc:opendocument:xmlns:table:1.0"
ODS_TX = "urn:oasis:names:tc:opendocument:xmlns:text:1.0"


def _is_ods(content: bytes) -> bool:
    import zipfile
    try:
        with zipfile.ZipFile(io.BytesIO(content)) as z:
            return z.read("mimetype").startswith(b"application/vnd.oasis.opendocument.spreadsheet")
    except (KeyError, zipfile.BadZipFile):
        return False


def read_ods(content: bytes) -> tuple:
    """Tableur ODS (LibreOffice, OpenOffice) : première feuille, lignes et cellules répétées gérées."""
    import xml.etree.ElementTree as ET
    import zipfile
    with zipfile.ZipFile(io.BytesIO(content)) as z:
        root = ET.fromstring(z.read("content.xml"))
    table = root.find(f".//{{{ODS_T}}}table")
    if table is None:
        return [], []
    rows = []
    for row in table.iter(f"{{{ODS_T}}}table-row"):
        repeat = min(int(row.get(f"{{{ODS_T}}}number-rows-repeated", "1")), 100)
        values = []
        for cell in row:
            if cell.tag not in (f"{{{ODS_T}}}table-cell", f"{{{ODS_T}}}covered-table-cell"):
                continue
            repeat_cols = min(int(cell.get(f"{{{ODS_T}}}number-columns-repeated", "1")), 50)
            text = "\n".join("".join(p.itertext()) for p in cell.findall(f"{{{ODS_TX}}}p"))
            values.extend([text] * repeat_cols)
        if any(v.strip() for v in values):
            rows.extend([values] * repeat)
    return _to_dicts(rows)


# ---------------------------------------------------------------------------
# Archives ZIP : un fichier de données est extrait, avec des limites strictes (protection contre les archives piégées)
# ---------------------------------------------------------------------------
MAX_ZIP_ENTRIES = 20
MAX_ZIP_UNCOMPRESSED = 5 * 1024 * 1024           # 5 Mo après décompression
MAX_ZIP_RATIO = 100                              # un fichier qui se compresse plus de 100 fois est suspect
DATA_EXTENSIONS = (".csv", ".xlsx", ".ods", ".json", ".xml")


def _is_xlsx(content: bytes) -> bool:
    import zipfile
    try:
        with zipfile.ZipFile(io.BytesIO(content)) as z:
            return "xl/workbook.xml" in z.namelist()
    except zipfile.BadZipFile:
        return False


def _safe_name(name: str) -> bool:
    return not (name.startswith(("/", "\\")) or ".." in name.replace("\\", "/").split("/") or ":" in name)


def extract_from_zip(content: bytes) -> tuple:
    """Retourne (contenu, format) du premier fichier de données de l'archive. Lève ValueError si l'archive est refusée."""
    import zipfile
    try:
        z = zipfile.ZipFile(io.BytesIO(content))
    except zipfile.BadZipFile:
        raise ValueError("Archive ZIP illisible")
    with z:
        entries = [i for i in z.infolist() if not i.is_dir() and not i.filename.startswith("__MACOSX/")]
        if len(entries) > MAX_ZIP_ENTRIES:
            raise ValueError(f"Archive refusée : plus de {MAX_ZIP_ENTRIES} fichiers")
        if sum(i.file_size for i in entries) > MAX_ZIP_UNCOMPRESSED:
            raise ValueError("Archive refusée : contenu trop volumineux après décompression")
        for i in entries:
            if not _safe_name(i.filename):
                raise ValueError("Archive refusée : chemin de fichier dangereux")
            if i.compress_size and i.file_size / i.compress_size > MAX_ZIP_RATIO:
                raise ValueError("Archive refusée : taux de compression suspect")
        for i in entries:
            if not i.filename.lower().endswith(DATA_EXTENSIONS):
                continue
            data = z.read(i)
            fmt = detect_format(data)
            if fmt in (None, "zip"):
                continue
            return data, fmt
    raise ValueError("Aucun fichier de données (CSV, XLSX, ODS, JSON ou XML) dans l'archive")


def read_yaml(content: bytes) -> tuple:
    """YAML : une liste d'offres, ou un objet {offres: [...]}. Lecture SÛRE uniquement (safe_load : aucun code exécuté)."""
    try:
        import yaml
    except ImportError:
        raise ValueError("Import YAML indisponible sur le serveur (bibliothèque PyYAML non installée)")
    data = yaml.safe_load(content.decode("utf-8-sig"))
    if isinstance(data, dict):
        data = data.get("offres", data.get("offers", []))
    if not isinstance(data, list):
        raise ValueError("YAML : une liste d'offres est attendue")
    records = [r for r in data if isinstance(r, dict)]
    headers = []
    for r in records:
        for k in r.keys():
            key = str(k)
            if key not in headers:
                headers.append(key)

    def text(value):
        if value is None:
            return ""
        if isinstance(value, (list, tuple)):
            return ", ".join(str(v) for v in value)
        return str(value)

    rows = [headers] + [[text(r.get(h)) for h in headers] for r in records]
    return _to_dicts(rows)


WORD_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"


def _is_docx(content: bytes) -> bool:
    import zipfile
    try:
        with zipfile.ZipFile(io.BytesIO(content)) as z:
            return "word/document.xml" in z.namelist()
    except zipfile.BadZipFile:
        return False


def read_docx(content: bytes) -> tuple:
    """Document Word : le premier tableau du document. Les cellules fusionnées sont lues telles quelles."""
    import xml.etree.ElementTree as ET
    import zipfile
    with zipfile.ZipFile(io.BytesIO(content)) as z:
        root = ET.fromstring(z.read("word/document.xml"))
    table = root.find(f".//{{{WORD_NS}}}tbl")
    if table is None:
        raise ValueError("Aucun tableau trouvé dans le document Word")
    rows = []
    for tr in table.findall(f"{{{WORD_NS}}}tr"):
        cells = []
        for tc in tr.findall(f"{{{WORD_NS}}}tc"):
            cells.append("\n".join(
                "".join(t.text or "" for t in p.iter(f"{{{WORD_NS}}}t"))
                for p in tc.findall(f"{{{WORD_NS}}}p")))
        if any(c.strip() for c in cells):
            rows.append(cells)
    return _to_dicts(rows)
