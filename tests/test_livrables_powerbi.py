import io
import json
import zipfile
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
THEME = RACINE / "powerbi" / "theme.json"
MESURES = RACINE / "powerbi" / "mesures.dax"
GUIDE = RACINE / "docs" / "guide_powerbi.md"
README = RACINE / "README.md"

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


def test_theme_lisible_en_video():
    textes = json.loads(THEME.read_text(encoding="utf-8"))["textClasses"]
    assert textes["label"]["fontSize"] >= 12
    assert textes["title"]["fontSize"] >= 16
    assert textes["header"]["fontSize"] >= 14


def test_barres_avec_valeurs_sans_axe():
    styles = json.loads(THEME.read_text(encoding="utf-8"))["visualStyles"]
    for visuel in ("clusteredBarChart", "barChart"):
        reglages = styles[visuel]["*"]
        assert reglages["labels"][0]["show"] is True, visuel
        assert reglages["valueAxis"][0]["show"] is False, visuel


def test_fond_de_page_colore_et_cartes_arrondies():
    styles = json.loads(THEME.read_text(encoding="utf-8"))["visualStyles"]
    fond = styles["page"]["*"]["background"][0]["color"]["solid"]["color"]
    assert fond.upper() not in ("#FFFFFF", "#F5F7FA")
    tous = styles["*"]["*"]
    assert tous["border"][0]["radius"] >= 8
    assert tous["dropShadow"][0]["show"] is True


def test_chiffres_et_titres_mis_en_avant():
    styles = json.loads(THEME.read_text(encoding="utf-8"))["visualStyles"]
    for visuel in ("cardVisual", "textbox"):
        fond = styles[visuel]["*"]["background"][0]["color"]["solid"]["color"]
        assert fond.upper() != "#FFFFFF", visuel


def test_aucun_fond_blanc():
    texte = THEME.read_text(encoding="utf-8").upper()
    assert "#FFFFFF" not in texte
    styles = json.loads(THEME.read_text(encoding="utf-8"))["visualStyles"]
    for visuel in ("tableEx", "pivotTable"):
        valeurs = styles[visuel]["*"]["values"][0]
        assert valeurs["backColorPrimary"]["solid"]["color"].upper() != "#FFFFFF", visuel


def test_couleurs_du_theme_au_format_power_bi():
    """Power BI refuse une couleur de visualStyles donnée en simple texte."""
    def verifier(noeud, chemin):
        if isinstance(noeud, dict):
            for cle, val in noeud.items():
                if "color" in cle.lower() and cle != "color":
                    assert isinstance(val, dict), f"{chemin}/{cle}"
                verifier(val, f"{chemin}/{cle}")
        elif isinstance(noeud, list):
            for i, val in enumerate(noeud):
                verifier(val, f"{chemin}/{i}")
    verifier(json.loads(THEME.read_text(encoding="utf-8"))["visualStyles"], "")


def test_mesures_presentes():
    texte = MESURES.read_text(encoding="utf-8")
    for nom in NOMS_MESURES:
        assert f"{nom} =" in texte, nom


def test_aucun_tiret_long():
    for fichier in (THEME, MESURES, GUIDE):
        assert "—" not in fichier.read_text(encoding="utf-8"), fichier.name


def test_readme_naturel():
    texte = README.read_text(encoding="utf-8")
    for signe in ("—", "→", "↔"):
        assert signe not in texte, signe
    lignes = [ligne.strip() for ligne in texte.splitlines()]
    assert "---" not in lignes and "***" not in lignes


def test_readme_montre_les_captures():
    texte = README.read_text(encoding="utf-8")
    for nom in ("1_vue_ensemble.png", "2_renovations.png", "3_methode.png"):
        assert f"powerbi/captures/{nom}" in texte, nom
        assert (RACINE / "powerbi" / "captures" / nom).exists(), nom


def test_aucun_chemin_local_publie():
    modele = RACINE / "powerbi" / "modele.tmdl"
    for fichier in (modele, GUIDE, README):
        assert r"C:\Projets" not in fichier.read_text(encoding="utf-8"), fichier.name
    assert r"C:\chemin\vers\Analyse" in modele.read_text(encoding="utf-8")


def _textes_du_pbix(chemin):
    """Renvoie le contenu lisible du .pbix, y compris le zip imbriqué de DataMashup."""
    archive = zipfile.ZipFile(chemin)
    for nom in archive.namelist():
        donnees = archive.read(nom)
        yield nom, donnees
        if nom == "DataMashup" and b"PK\x03\x04" in donnees:
            interne = zipfile.ZipFile(io.BytesIO(donnees[donnees.index(b"PK\x03\x04"):]))
            for sous_nom in interne.namelist():
                yield f"DataMashup/{sous_nom}", interne.read(sous_nom)


def test_pbix_sans_chemin_local():
    for nom, donnees in _textes_du_pbix(RACINE / "powerbi" / "saguenay_foncier.pbix"):
        for encodage in ("utf-8", "utf-16-le"):
            assert "Projets" not in donnees.decode(encodage, errors="ignore"), nom
