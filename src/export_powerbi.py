"""
export_powerbi.py

Exporte depuis la base SQLite les tables lues par le rapport Power BI.
Les fichiers sont écrits dans powerbi/data/ :

    dim_secteur.csv           les 7 secteurs, plus « Non localisé »
    dim_usage.csv             code CUBF et catégorie d'usage
    fait_evaluation.csv       une ligne par unité d'évaluation et par année
    variation_2022_2024.csv   une ligne par terrain suivi entre 2022 et 2024

Choix pour Power BI en français :
- UTF-8 avec BOM, pour que les accents passent sans réglage ;
- aucune décimale, pour éviter la confusion entre point et virgule ;
- les unités sans secteur reçoivent le secteur 0 au lieu d'un vide.

Usage :
    python src/export_powerbi.py
"""

import sqlite3
from pathlib import Path

import pandas as pd

BASE = Path(__file__).resolve().parent.parent
DB_PATH = BASE / "data" / "saguenay_foncier.db"
DOSSIER_SORTIE = BASE / "powerbi" / "data"

ID_NON_LOCALISE = 0
NOM_NON_LOCALISE = "Non localisé"

# Même logique que sql/05_cte.sql : on ne garde que les références
# cadastrales uniques dans les deux années, sinon un terrain avec plusieurs
# bâtiments crée de faux appariements.
REQUETE_VARIATION = """
WITH refs_uniques_2022 AS (
    SELECT reference_cadastrale FROM fait_evaluation
    WHERE annee_snapshot = '2022' AND reference_cadastrale IS NOT NULL
    GROUP BY reference_cadastrale HAVING COUNT(*) = 1
),
refs_uniques_2024 AS (
    SELECT reference_cadastrale FROM fait_evaluation
    WHERE annee_snapshot = '2024' AND reference_cadastrale IS NOT NULL
    GROUP BY reference_cadastrale HAVING COUNT(*) = 1
),
par_unite AS (
    SELECT reference_cadastrale, id_secteur, cubf, annee_snapshot, valeur_batiment
    FROM fait_evaluation
    WHERE valeur_batiment IS NOT NULL
      AND reference_cadastrale IN (SELECT reference_cadastrale FROM refs_uniques_2022)
      AND reference_cadastrale IN (SELECT reference_cadastrale FROM refs_uniques_2024)
)
SELECT
    a.reference_cadastrale,
    a.id_secteur,
    a.cubf,
    a.valeur_batiment AS valeur_2022,
    b.valeur_batiment AS valeur_2024,
    b.valeur_batiment - a.valeur_batiment AS variation,
    CASE WHEN b.valeur_batiment > a.valeur_batiment THEN 1 ELSE 0 END AS en_hausse
FROM par_unite a
JOIN par_unite b
    ON a.reference_cadastrale = b.reference_cadastrale
   AND a.annee_snapshot = '2022'
   AND b.annee_snapshot = '2024'
"""

COLONNES_FAIT = [
    "annee_snapshot", "annee_role", "id_secteur", "cubf", "annee_construction",
    "superficie_terrain", "superficie_batiment",
    "valeur_terrain", "valeur_batiment", "valeur_totale",
]


def _en_entiers(table, colonnes):
    """Arrondit à l'unité et garde les vides (type Int64 de pandas)."""
    for colonne in colonnes:
        table[colonne] = pd.to_numeric(table[colonne], errors="coerce").round().astype("Int64")
    return table


def _localiser(table):
    table["id_secteur"] = table["id_secteur"].fillna(ID_NON_LOCALISE)
    return _en_entiers(table, ["id_secteur"])


def exporter(db_path: Path, dossier: Path) -> dict[str, int]:
    """Écrit les 4 CSV dans `dossier` et renvoie le nombre de lignes par fichier."""
    dossier.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db_path) as conn:
        dim_secteur = pd.read_sql("SELECT id_secteur, secteur, arrondissement FROM dim_secteur", conn)
        dim_usage = pd.read_sql("SELECT cubf, categorie_usage FROM dim_usage_cubf", conn)
        fait = pd.read_sql(f"SELECT {', '.join(COLONNES_FAIT)} FROM fait_evaluation", conn)
        variation = pd.read_sql(REQUETE_VARIATION, conn)

    non_localise = pd.DataFrame([{
        "id_secteur": ID_NON_LOCALISE,
        "secteur": NOM_NON_LOCALISE,
        "arrondissement": NOM_NON_LOCALISE,
    }])
    dim_secteur = pd.concat([dim_secteur, non_localise], ignore_index=True)

    fait = _localiser(fait)
    fait = _en_entiers(fait, COLONNES_FAIT[4:])
    variation = _localiser(variation)
    variation = _en_entiers(variation, ["valeur_2022", "valeur_2024", "variation"])

    tables = {
        "dim_secteur.csv": dim_secteur,
        "dim_usage.csv": dim_usage,
        "fait_evaluation.csv": fait,
        "variation_2022_2024.csv": variation,
    }
    for nom, table in tables.items():
        table.to_csv(dossier / nom, index=False, encoding="utf-8-sig")
    return {nom: len(table) for nom, table in tables.items()}


def main():
    compte = exporter(DB_PATH, DOSSIER_SORTIE)
    print(f"Fichiers écrits dans {DOSSIER_SORTIE}")
    for nom, lignes in compte.items():
        print(f"  {nom} : {lignes} lignes")


if __name__ == "__main__":
    main()
