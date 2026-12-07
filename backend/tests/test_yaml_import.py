import pytest

from app.import_rules import detect_format, read_yaml

yaml = pytest.importorskip("yaml", reason="PyYAML non installé : pip install pyyaml")

DOC = b"""
- titre: Stage Python
  type: stage
  competences: [python, sql]
  lieu: Lome
- titre: Comptable
  type: emploi
  lieu: Kara
"""


def test_detection_yaml():
    assert detect_format(DOC) == "yaml"


def test_lecture_des_offres_yaml():
    headers, rows = read_yaml(DOC)
    assert "titre" in headers
    assert rows[0][1]["titre"] == "Stage Python"
    assert rows[0][1]["competences"] == "python, sql"
    assert len(rows) == 2


def test_yaml_dangereux_non_execute():
    malicious = b"!!python/object/apply:os.system ['echo pwned']\n"
    with pytest.raises(Exception):
        read_yaml(malicious)
