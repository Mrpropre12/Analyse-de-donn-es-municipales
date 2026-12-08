import json
from pathlib import Path

import pandas as pd
import pytest

from build_carte import construire_carte

RACINE = Path(__file__).resolve().parent.parent
GEOJSON = RACINE / "data" / "processed" / "limite_administrative.geojson"
DIM_SECTEUR = RACINE / "powerbi" / "data" / "dim_secteur.csv"


@pytest.fixture(scope="module")
def carte(tmp_path_factory):
    sortie = tmp_path_factory.mktemp("carte") / "carte_secteurs.topojson"
    construire_carte(GEOJSON, sortie)
    return json.loads(sortie.read_text(encoding="utf-8"))


def _geometries(carte):
    return carte["objects"]["secteurs"]["geometries"]


def test_sept_secteurs(carte):
    assert len(_geometries(carte)) == 7


def test_canton_tremblay_fusionne(carte):
    canton = [g for g in _geometries(carte) if g["properties"]["secteur"] == "Canton-Tremblay"]
    assert len(canton) == 1
    assert canton[0]["type"] == "MultiPolygon"


def test_noms_identiques_a_dim_secteur(carte):
    dim = pd.read_csv(DIM_SECTEUR, encoding="utf-8-sig")
    attendus = set(dim["secteur"]) - {"Non localisé"}
    assert {g["properties"]["secteur"] for g in _geometries(carte)} == attendus


def test_topojson_valide(carte):
    assert carte["type"] == "Topology"
    assert len(carte["arcs"]) > 0
