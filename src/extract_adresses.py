"""
extract_adresses.py

Normalise le fichier "Adresse ponctuelle" de la Ville de Saguenay
(Données Québec) pour le rendre joignable au rôle d'évaluation foncière :
- clé de jointure normalisée sur (no_civique, nom_voie)
- accents/majuscules/espaces uniformisés

Usage :
    python src/extract_adresses.py data/raw/sag_adresseponctuelle.csv data/processed/adresses.csv
"""

import sys
import argparse
import re
import unicodedata
import pandas as pd


def normalize_text(s):
    if pd.isna(s):
        return None
    s = str(s).strip().upper()
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode("ascii")
    s = re.sub(r"[^A-Z0-9 ]", "", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv_in", help="Fichier CSV brut des adresses ponctuelles")
    parser.add_argument("csv_out", help="Fichier CSV normalisé de sortie")
    args = parser.parse_args()

    df = pd.read_csv(args.csv_in, dtype=str)

    df["cle_civique"] = df["no_civique"].astype(str).str.strip()
    df["cle_voie"] = df["nom_voie"].apply(normalize_text)

    cols = [
        "no_civique", "nom_voie", "type_voie", "lien_voie", "orientation",
        "secteur", "arrondissement", "latitude", "longitude",
        "cle_civique", "cle_voie",
    ]
    df[cols].to_csv(args.csv_out, index=False)
    print(f"[OK] {len(df)} adresses normalisées -> {args.csv_out}", file=sys.stderr)


if __name__ == "__main__":
    main()
