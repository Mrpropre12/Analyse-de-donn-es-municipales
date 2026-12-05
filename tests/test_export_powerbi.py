from pathlib import Path

import pandas as pd
import pytest

from export_powerbi import ID_NON_LOCALISE, NOM_NON_LOCALISE, exporter

DB = Path(__file__).resolve().parent.parent / "data" / "saguenay_foncier.db"
FICHIERS = {"dim_secteur.csv", "dim_usage.csv", "fait_evaluation.csv", "variation_2022_2024.csv"}


class Sortie:
    def __init__(self, dossier, compte):
        self.dossier = dossier
        self.compte = compte

    def lire(self, nom):
        return pd.read_csv(self.dossier / nom, encoding="utf-8-sig", dtype=str)


@pytest.fixture(scope="module")
def sortie(tmp_path_factory):
    dossier = tmp_path_factory.mktemp("powerbi")
    return Sortie(dossier, exporter(DB, dossier))


def test_fichiers_produits(sortie):
    assert set(sortie.compte) == FICHIERS
    assert {p.name for p in sortie.dossier.iterdir()} == FICHIERS


def test_non_localise_present(sortie):
    dim = sortie.lire("dim_secteur.csv")
    assert len(dim) == 8
    ligne = dim[dim["id_secteur"] == str(ID_NON_LOCALISE)].iloc[0]
    assert ligne["secteur"] == NOM_NON_LOCALISE
    assert ligne["arrondissement"] == NOM_NON_LOCALISE


def test_aucune_unite_perdue(sortie):
    fait = sortie.lire("fait_evaluation.csv")
    assert fait["annee_snapshot"].value_counts().to_dict() == {"2026": 60184, "2024": 59759, "2022": 59269}
    assert fait["id_secteur"].notna().all()


def test_cles_dimensions_uniques(sortie):
    assert sortie.lire("dim_usage.csv")["cubf"].is_unique
    assert sortie.lire("dim_secteur.csv")["id_secteur"].is_unique


def test_aucune_decimale(sortie):
    for nom in ("fait_evaluation.csv", "variation_2022_2024.csv"):
        table = sortie.lire(nom).drop(columns=["reference_cadastrale"], errors="ignore")
        for colonne in table.columns:
            assert not table[colonne].dropna().str.contains(".", regex=False).any(), f"{nom}:{colonne}"


def test_utf8_bom(sortie):
    for nom in FICHIERS:
        assert (sortie.dossier / nom).read_bytes()[:3] == b"\xef\xbb\xbf", nom


def test_variation_coherente_avec_sql05(sortie):
    variation = sortie.lire("variation_2022_2024.csv")
    secteurs = sortie.lire("dim_secteur.csv").set_index("id_secteur")["secteur"]
    compte = variation["id_secteur"].map(secteurs).value_counts().to_dict()
    attendu = {
        "Jonquière": 17493, "Chicoutimi": 16561, "La Baie": 5249, "Laterrière": 1976,
        "Lac-Kénogami": 1567, "Shipshaw": 1365, "Canton-Tremblay": 929,
    }
    assert {k: v for k, v in compte.items() if k != NOM_NON_LOCALISE} == attendu


def test_en_hausse(sortie):
    variation = sortie.lire("variation_2022_2024.csv")
    hausse = variation["variation"].astype(int) > 0
    assert (variation["en_hausse"].astype(int) == hausse.astype(int)).all()
    secteurs = sortie.lire("dim_secteur.csv").set_index("id_secteur")["secteur"]
    jonquiere = variation[variation["id_secteur"].map(secteurs) == "Jonquière"]
    assert jonquiere["en_hausse"].astype(int).sum() == 859
