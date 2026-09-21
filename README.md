# Analyse comparative des investissements en construction par arrondissement — Ville de Saguenay

Projet portfolio de modélisation SQL et de visualisation Power BI, basé sur les
données ouvertes de Saguenay et du Québec, dans le but de comparer le
dynamisme de construction/rénovation par arrondissement.

## Contexte et adaptation du plan initial

Le plan initial visait à croiser des **permis de construction** avec le
**rôle d'évaluation foncière**. Après vérification, **Saguenay ne publie
aucun jeu de données "permis de construction" en données ouvertes**
(vérifié sur les 27 jeux de données de la ville sur Données Québec).

Le projet a donc été adapté pour utiliser le **rôle d'évaluation foncière**
sur plusieurs années comme proxy de l'investissement en construction :
une hausse de la valeur du bâtiment **en cours de cycle triennal**
(entre deux mises à jour du même rôle de base) reflète le plus souvent une
rénovation ou un agrandissement déclaré — c'est le signal le plus proche
d'un "permis" qu'on puisse extraire de cette source.

## Sources de données

| Jeu de données | Producteur | Format | Usage |
|---|---|---|---|
| [Rôle d'évaluation foncière du Québec](https://www.donneesquebec.ca/recherche/dataset/roles-d-evaluation-fonciere-du-quebec) | MAMH | XML (par municipalité) | Table de faits : valeurs, année de construction, CUBF |
| [Adresse ponctuelle](https://www.donneesquebec.ca/recherche/dataset/sag_adresse_ponctuelle) | Ville de Saguenay | CSV | Rattachement adresse → secteur/arrondissement |
| [Limite administrative](https://www.donneesquebec.ca/recherche/dataset/sag_limite_administrative) | Ville de Saguenay | GeoJSON | Polygones pour la carte Power BI |

Municipalité ciblée : **Saguenay**, code géographique **94068**
(ne pas confondre avec Petit-Saguenay, une municipalité distincte).

Trois années de rôle foncier ont été utilisées :

| Fichier | Millésime du rôle (RLM02A) | Nb unités d'évaluation |
|---|---|---|
| `RL94068_2022.xml` | 2022 | 59 269 |
| `RL94068_2024.xml` | 2022 (même cycle triennal) | 59 759 |
| `RL94068_2026.xml` | 2025 (nouveau cycle) | 60 184 |

## Modèle de données (schéma en étoile)

```
dim_secteur (id_secteur, secteur, arrondissement)
dim_usage_cubf (cubf, categorie_usage)
fait_evaluation (
    matricule, reference_cadastrale, annee_snapshot, annee_role,
    id_secteur, cubf, annee_construction,
    superficie_terrain, superficie_batiment,
    valeur_terrain, valeur_batiment, valeur_totale, valeur_anterieure,
    no_civique, nom_voie
)
```

**Notes importantes sur la qualité des données** (voir aussi les
commentaires dans le code) :
- Le champ **matricule** (`RL0103Ax`) n'est rempli que dans le fichier 2026
  (99%) — il est **absent (0%)** dans les fichiers 2022 et 2024 de Saguenay.
  La clé stable utilisée pour suivre une même unité foncière dans le temps
  est donc la **référence cadastrale** (`RL0104A`-`RL0104B`-`RL0104C`),
  présente à 100% dans les trois fichiers.
- La jointure rôle foncier ↔ adresses ponctuelles (sur numéro civique +
  nom de voie normalisé) réussit pour **~80%** des unités d'évaluation.
  Les non-appariées sont en grande majorité des terrains sans adresse
  civique (lots vacants), ce qui est cohérent avec l'objectif du projet.

## Structure du projet

```
├── data/
│   ├── raw/            fichiers sources tels que téléchargés (non versionnés, voir .gitignore)
│   ├── processed/      CSV nettoyés générés par les scripts
│   └── saguenay_foncier.db   base SQLite finale
├── src/
│   ├── extract_role_foncier.py   parsing XML → CSV (streaming, faible mémoire)
│   ├── extract_adresses.py       normalisation du CSV d'adresses
│   └── build_database.py         construction du schéma en étoile SQLite
├── sql/
│   ├── 01_simple.sql
│   ├── 02_agregation.sql
│   ├── 03_jointures.sql
│   ├── 04_window_functions.sql
│   └── 05_cte.sql
└── docs/
```

## Reproduire le pipeline

```bash
pip install -r requirements.txt

# 1. Placer les fichiers sources dans data/raw/ (voir liens ci-dessus)

# 2. Extraire chaque rôle foncier (XML -> CSV)
python src/extract_role_foncier.py data/raw/RL94068_2026.xml data/processed/role_2026.csv
python src/extract_role_foncier.py data/raw/RL94068_2024.xml data/processed/role_2024.csv
python src/extract_role_foncier.py data/raw/RL94068_2022.xml data/processed/role_2022.csv

# 3. Normaliser les adresses
python src/extract_adresses.py data/raw/sag_adresseponctuelle.csv data/processed/adresses.csv

# 4. Construire la base SQLite
python src/build_database.py
```

## Requêtes SQL (dossier `sql/`)

Progression pédagogique en 5 niveaux : simple → agrégation → jointures →
fonctions de fenêtrage (LAG, RANK) → CTE multi-étapes. Voir chaque fichier
pour le détail et les résultats attendus.

## Power BI

*(à venir — Étape 4 du projet)*

## Auteur

Jérémie Arno — projet réalisé dans le cadre d'une transition vers un rôle
d'analyste de données.
