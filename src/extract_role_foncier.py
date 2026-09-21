"""
extract_role_foncier.py

Parse un fichier XML de rôle d'évaluation foncière du Québec (format MEFQ,
diffusé par le MAMH sur Données Québec) en streaming, sans jamais charger
le fichier complet en mémoire.

Référence des codes utilisés (voir docs/repertoire_renseignements_prescrits.pdf) :
    RLM01A       Code géographique de la municipalité
    RLM02A       Millésime de l'année d'entrée en vigueur du rôle
    RL0103Ax     Matricule (identifiant unique de l'unité d'évaluation)
    RL0101Ax     Numéro civique (inférieur)
    RL0101Gx     Nom de la voie publique
    RL0105A      Code d'utilisation prédominante (CUBF)
    RL0302A      Superficie du terrain (m²)
    RL0306A      Nombre d'étages
    RL0307A      Année de construction originelle du bâtiment principal
    RL0308A      Aire d'étages du bâtiment principal (m²)
    RL0402A      Valeur du terrain inscrite au rôle en vigueur
    RL0403A      Valeur du/des bâtiment(s) inscrite au rôle en vigueur
    RL0404A      Valeur de l'immeuble inscrite au rôle en vigueur (total)
    RL0405A      Valeur du même immeuble inscrite au rôle antérieur

Usage :
    python src/extract_role_foncier.py data/raw/RL94068_2026.xml data/processed/role_2026.csv
"""

import sys
import csv
import argparse
import lxml.etree as ET


FIELDS = [
    "annee_role",           # RLM02A (millésime du rôle)
    "code_geo_municipalite",  # RLM01A
    "matricule",            # RL0103Ax -- ATTENTION : absent (0%) dans les rôles
                            # 2022/2024 de Saguenay, présent (99%) en 2026.
                            # Ne pas utiliser comme clé inter-années.
    "reference_cadastrale", # RL0104A-RL0104B-RL0104C -- clé stable, présente
                            # à 100% dans les 3 années : à utiliser pour le
                            # suivi d'une même unité d'évaluation dans le temps.
    "no_civique",           # RL0101Ax
    "nom_voie",             # RL0101Gx
    "cubf",                 # RL0105A
    "superficie_terrain",   # RL0302A
    "nb_etages",            # RL0306A
    "annee_construction",   # RL0307A
    "superficie_batiment",  # RL0308A
    "nb_logements",         # RL0311A
    "valeur_terrain",       # RL0402A
    "valeur_batiment",      # RL0403A
    "valeur_totale",        # RL0404A
    "valeur_anterieure",    # RL0405A
]


def parse_role(xml_path: str):
    """Générateur qui produit un dict par unité d'évaluation (RLUEx),
    en streaming (faible empreinte mémoire, adapté aux fichiers de 100+ Mo)."""

    # Lire les deux champs d'en-tête une seule fois (RLM01A, RLM02A)
    annee_role = None
    code_geo = None
    header_context = ET.iterparse(xml_path, events=("end",), tag=("RLM01A", "RLM02A"))
    for _, elem in header_context:
        if elem.tag == "RLM01A":
            code_geo = elem.text
        elif elem.tag == "RLM02A":
            annee_role = elem.text
        if annee_role and code_geo:
            break
    del header_context

    context = ET.iterparse(xml_path, events=("end",), tag="RLUEx")
    for _, elem in context:
        def g(xpath):
            e = elem.find(xpath)
            return e.text if e is not None else None

        div, sec, emp = g("RL0104/RL0104A"), g("RL0104/RL0104B"), g("RL0104/RL0104C")
        ref_cadastrale = f"{div}-{sec}-{emp}" if div and sec and emp else None

        yield {
            "annee_role": annee_role,
            "code_geo_municipalite": code_geo,
            "matricule": g("RL0103/RL0103x/RL0103Ax"),
            "reference_cadastrale": ref_cadastrale,
            "no_civique": g("RL0101/RL0101x/RL0101Ax"),
            "nom_voie": g("RL0101/RL0101x/RL0101Gx"),
            "cubf": g("RL0105A"),
            "superficie_terrain": g("RL0302A"),
            "nb_etages": g("RL0306A"),
            "annee_construction": g("RL0307A"),
            "superficie_batiment": g("RL0308A"),
            "nb_logements": g("RL0311A"),
            "valeur_terrain": g("RL0402A"),
            "valeur_batiment": g("RL0403A"),
            "valeur_totale": g("RL0404A"),
            "valeur_anterieure": g("RL0405A"),
        }

        elem.clear()
        while elem.getprevious() is not None:
            del elem.getparent()[0]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("xml_path", help="Chemin du fichier XML du rôle foncier")
    parser.add_argument("csv_path", help="Chemin du CSV de sortie")
    args = parser.parse_args()

    count = 0
    with open(args.csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        for row in parse_role(args.xml_path):
            writer.writerow(row)
            count += 1

    print(f"[OK] {count} unités d'évaluation extraites -> {args.csv_path}", file=sys.stderr)


if __name__ == "__main__":
    main()
