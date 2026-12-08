"""
build_database.py

Construit la base SQLite à partir des fichiers de data/processed/ :
les trois rôles fonciers (2022, 2024, 2026) et les adresses normalisées.

Modèle en étoile :

    dim_secteur      (id_secteur, secteur, arrondissement)
    dim_usage_cubf   (cubf, categorie_usage)
    fait_evaluation  (matricule, reference_cadastrale, annee_snapshot, annee_role,
                      id_secteur, cubf, annee_construction, superficie_terrain,
                      superficie_batiment, valeur_terrain, valeur_batiment,
                      valeur_totale, valeur_anterieure, no_civique, nom_voie)

La catégorie d'usage vient du premier chiffre du code CUBF.
Pour suivre un terrain d'une année à l'autre, on utilise la référence
cadastrale : le matricule est vide dans les fichiers 2022 et 2024.

Usage :
    python src/build_database.py
"""

import sqlite3
import re
import unicodedata
import pandas as pd
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
PROCESSED = BASE / "data" / "processed"
DB_PATH = BASE / "data" / "saguenay_foncier.db"

ROLE_FILES = {
    "2022": PROCESSED / "role_2022.csv",
    "2024": PROCESSED / "role_2024.csv",
    "2026": PROCESSED / "role_2026.csv",
}
ADRESSES_FILE = PROCESSED / "adresses.csv"


def normalize_text(s):
    if pd.isna(s):
        return None
    s = str(s).strip().upper()
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode("ascii")
    s = re.sub(r"[^A-Z0-9 ]", "", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def categorie_cubf(cubf):
    """Regroupe le CUBF (4 chiffres) en grande catégorie selon le 1er chiffre,
    conformément au Manuel d'évaluation foncière du Québec."""
    if pd.isna(cubf) or len(str(cubf)) == 0:
        return "Inconnu"
    premier = str(cubf)[0]
    mapping = {
        "1": "Résidentiel",
        "2": "Industriel",  # 2 et 3 : industries manufacturières
        "3": "Industriel",
        "4": "Transports et services publics",
        "5": "Commercial",
        "6": "Services",
        "7": "Culture et loisirs",
        "8": "Agriculture, forêt et ressources",
        "9": "Terrains vacants et autres",
    }
    return mapping.get(premier, "Autres")


def main():
    # ---- Charger et empiler les 3 rôles fonciers ----
    # NOTE IMPORTANTE : "annee_snapshot" (2022/2024/2026) = l'année du fichier
    # téléchargé sur Données Québec (l'axe temporel de notre analyse).
    # "annee_role" (RLM02A, déjà dans le CSV) = le millésime de la base
    # d'évaluation triennale en vigueur. Les fichiers 2022 et 2024 partagent
    # la même base triennale (RLM02A=2022) : ce sont deux photos successives
    # du même cycle, ce qui est justement ce qu'on veut pour détecter les
    # variations de valeur en cours de cycle (rénovations/agrandissements).
    frames = []
    for annee_snapshot, path in ROLE_FILES.items():
        df = pd.read_csv(path, dtype=str)
        df["annee_snapshot"] = annee_snapshot
        frames.append(df)
    role = pd.concat(frames, ignore_index=True)

    # Typage numérique
    num_cols = [
        "no_civique", "superficie_terrain", "nb_etages", "annee_construction",
        "superficie_batiment", "nb_logements", "valeur_terrain",
        "valeur_batiment", "valeur_totale", "valeur_anterieure",
    ]
    for c in num_cols:
        role[c] = pd.to_numeric(role[c], errors="coerce")

    role["cle_civique"] = role["no_civique"].astype("Int64").astype(str)
    role["cle_voie"] = role["nom_voie"].apply(normalize_text)
    role["categorie_usage"] = role["cubf"].apply(categorie_cubf)

    # ---- Charger les adresses et joindre ----
    adr = pd.read_csv(ADRESSES_FILE, dtype=str)
    adr_join = adr[["cle_civique", "cle_voie", "secteur", "arrondissement"]].drop_duplicates(
        subset=["cle_civique", "cle_voie"]
    )

    role = role.merge(adr_join, on=["cle_civique", "cle_voie"], how="left")

    # ---- Dimension géographique (granularité = secteur, avec arrondissement
    #      comme niveau de hiérarchie supérieur dans la même table) ----
    dim_secteur = (
        role[["secteur", "arrondissement"]]
        .dropna(subset=["secteur"])
        .drop_duplicates()
        .reset_index(drop=True)
    )
    dim_secteur.insert(0, "id_secteur", range(1, len(dim_secteur) + 1))

    role = role.merge(dim_secteur, on=["secteur", "arrondissement"], how="left")

    # ---- Dimension usage CUBF ----
    dim_usage = role[["cubf", "categorie_usage"]].dropna(subset=["cubf"]).drop_duplicates()

    # ---- Table de faits ----
    fait_cols = [
        "matricule", "reference_cadastrale", "annee_snapshot", "annee_role", "id_secteur", "cubf",
        "annee_construction", "superficie_terrain", "superficie_batiment",
        "valeur_terrain", "valeur_batiment", "valeur_totale", "valeur_anterieure",
        "no_civique", "nom_voie",
    ]
    fait = role[fait_cols].copy()

    # ---- Écriture SQLite ----
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    if DB_PATH.exists():
        DB_PATH.unlink()

    conn = sqlite3.connect(DB_PATH)

    dim_secteur.to_sql("dim_secteur", conn, index=False)
    dim_usage.to_sql("dim_usage_cubf", conn, index=False)
    fait.to_sql("fait_evaluation", conn, index=False)

    # Index pour accélérer les jointures / group by
    cur = conn.cursor()
    cur.execute("CREATE INDEX idx_fait_annee ON fait_evaluation(annee_snapshot);")
    cur.execute("CREATE INDEX idx_fait_secteur ON fait_evaluation(id_secteur);")
    cur.execute("CREATE INDEX idx_fait_cubf ON fait_evaluation(cubf);")
    cur.execute("CREATE INDEX idx_fait_matricule ON fait_evaluation(matricule);")
    cur.execute("CREATE INDEX idx_fait_ref_cad ON fait_evaluation(reference_cadastrale);")
    conn.commit()

    # ---- Rapport de contrôle ----
    total = len(fait)
    matched = fait["id_secteur"].notna().sum()
    print(f"[OK] Base créée : {DB_PATH}")
    print(f"     Lignes dans fait_evaluation : {total}")
    print(f"     Rattachées à un secteur : {matched} ({100*matched/total:.1f}%)")
    print(f"     Secteurs (avec arrondissement parent) :")
    for _, r in dim_secteur.iterrows():
        print(f"       - {r['secteur']} -> {r['arrondissement']}")
    print(f"     Catégories d'usage : {dim_usage['categorie_usage'].unique().tolist()}")

    conn.close()


if __name__ == "__main__":
    main()
