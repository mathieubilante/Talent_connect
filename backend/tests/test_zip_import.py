import io
import zipfile

from app.import_rules import detect_format, extract_from_zip


def _zip(files: dict, compress=zipfile.ZIP_DEFLATED) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compress) as z:
        for name, data in files.items():
            z.writestr(name, data)
    return buf.getvalue()


CSV = "titre;type\nStage Python;stage\n".encode("utf-8")


def _refused(content, expected):
    try:
        extract_from_zip(content)
    except ValueError as exc:
        assert expected in str(exc), str(exc)
        return
    raise AssertionError("attendu : refus")


def test_archive_detectee_comme_zip():
    assert detect_format(_zip({"offres.csv": CSV})) == "zip"


def test_fichier_csv_extrait_de_l_archive():
    data, fmt = extract_from_zip(_zip({"docs/readme.txt": b"x", "offres.csv": CSV}))
    assert fmt == "csv" and data == CSV


def test_chemin_qui_sort_du_dossier_refuse():
    _refused(_zip({"../../evil.csv": CSV}), "dangereux")


def test_trop_de_fichiers_refuse():
    _refused(_zip({f"f{i}.csv": CSV for i in range(25)}), "fichiers")


def test_archive_piegee_refusee():
    bomb = _zip({"offres.csv": b"0" * (3 * 1024 * 1024)})
    try:
        extract_from_zip(bomb)
        raise AssertionError("attendu : refus")
    except ValueError as exc:
        assert "compression" in str(exc) or "volumineux" in str(exc)


def test_archive_sans_donnees_refusee():
    _refused(_zip({"image.png": b"\x89PNG"}), "Aucun fichier")


def test_archive_imbriquee_non_acceptee_comme_donnee():
    inner = _zip({"offres.csv": CSV})
    _refused(_zip({"interne.zip": inner}), "Aucun fichier")
