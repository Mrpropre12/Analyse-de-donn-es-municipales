"""
build_carte.py

Prépare la carte des secteurs pour le visuel « Carte de formes » de Power BI,
qui demande un fichier TopoJSON.

On part de limite_administrative.geojson et on ne garde que les polygones
de type « secteur ». Canton-Tremblay y figure en deux morceaux : on les
fusionne pour n'avoir qu'une forme par secteur. Le nom du secteur est
identique à celui de dim_secteur, ce qui sert de clé dans Power BI.

Usage :
    python src/build_carte.py
"""

import json
from collections import defaultdict
from pathlib import Path

import topojson
from shapely.geometry import MultiPolygon, mapping, shape

BASE = Path(__file__).resolve().parent.parent
GEOJSON = BASE / "data" / "processed" / "limite_administrative.geojson"
SORTIE = BASE / "powerbi" / "carte_secteurs.topojson"

# Environ 50 m : assez pour alléger le fichier sans déformer les contours.
TOLERANCE = 0.0005


def _polygones(geometrie):
    return list(geometrie.geoms) if geometrie.geom_type == "MultiPolygon" else [geometrie]


def construire_carte(geojson: Path, sortie: Path) -> list[str]:
    """Écrit le TopoJSON des secteurs et renvoie leurs noms."""
    source = json.loads(geojson.read_text(encoding="utf-8"))

    morceaux = defaultdict(list)
    for feature in source["features"]:
        if feature["properties"]["type"] == "secteur":
            nom = feature["properties"]["nom"]
            morceaux[nom].extend(_polygones(shape(feature["geometry"])))

    features = []
    for nom, polygones in morceaux.items():
        geometrie = polygones[0] if len(polygones) == 1 else MultiPolygon(polygones)
        features.append({
            "type": "Feature",
            "properties": {"secteur": nom},
            "geometry": mapping(geometrie),
        })

    collection = {"type": "FeatureCollection", "features": features}
    topo = topojson.Topology(
        collection,
        object_name="secteurs",
        toposimplify=TOLERANCE,
        prequantize=True,
    )
    sortie.parent.mkdir(parents=True, exist_ok=True)
    sortie.write_text(topo.to_json(), encoding="utf-8")
    return list(morceaux)


def main():
    noms = construire_carte(GEOJSON, SORTIE)
    taille = SORTIE.stat().st_size / 1024
    print(f"Carte écrite : {SORTIE} ({taille:.0f} Ko)")
    print("Secteurs : " + ", ".join(noms))


if __name__ == "__main__":
    main()
