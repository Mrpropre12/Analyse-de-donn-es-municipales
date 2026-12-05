import json
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
THEME = RACINE / "powerbi" / "theme.json"
MESURES = RACINE / "powerbi" / "mesures.dax"
GUIDE = RACINE / "docs" / "guide_powerbi.md"

NOMS_MESURES = [
    "Nb unités",
    "Valeur totale",
    "Valeur bâtie moyenne",
    "Part non localisée",
    "Croissance entre rôles",
    "Nb terrains suivis",
    "Nb terrains en hausse",
    "% terrains en hausse",
    "Hausse médiane (terrains en hausse)",
    "Hausse moyenne (terrains en hausse)",
]


def test_theme_valide():
    theme = json.loads(THEME.read_text(encoding="utf-8"))
    assert theme["name"]
    assert 1 <= len(theme["dataColors"]) <= 8


def test_mesures_presentes():
    texte = MESURES.read_text(encoding="utf-8")
    for nom in NOMS_MESURES:
        assert f"{nom} =" in texte, nom


def test_aucun_tiret_long():
    for fichier in (THEME, MESURES, GUIDE):
        assert "—" not in fichier.read_text(encoding="utf-8"), fichier.name
