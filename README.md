# Où rénove-t-on à Saguenay ?

Analyse du rôle d'évaluation foncière de Saguenay (2022, 2024 et 2026) avec Python, SQL et Power BI.
Le but : voir quels secteurs de la ville rénovent le plus, à partir de données ouvertes.

![Vue d'ensemble](powerbi/captures/1_vue_ensemble.png)

## Ce que montrent les données

- Saguenay compte 60 184 unités d'évaluation en 2026, pour une valeur totale de 23,1 milliards de dollars.
- Entre 2022 et 2024, 5,6 % des terrains ont vu la valeur de leur bâtiment augmenter. La hausse médiane est de 17 200 $.
- Les secteurs ruraux rénovent deux fois plus souvent : 10,8 % des terrains à Shipshaw contre 4,8 % à Chicoutimi.
- La hausse de 34 % de la valeur totale en 2026 vient du nouveau rôle, pas d'une vague d'investissements.

![Rénovations](powerbi/captures/2_renovations.png)

## Pourquoi le rôle foncier

Saguenay ne publie pas ses permis de construction en données ouvertes. J'ai vérifié les 27 jeux de données de la ville sur Données Québec.

Le rôle d'évaluation sert donc d'indicateur. Les fichiers 2022 et 2024 appartiennent au même rôle triennal. Si la valeur d'un bâtiment monte entre les deux, c'est le plus souvent une rénovation ou un agrandissement.

## Sources

| Jeu de données | Producteur | Format |
| --- | --- | --- |
| [Rôle d'évaluation foncière du Québec](https://www.donneesquebec.ca/recherche/dataset/roles-d-evaluation-fonciere-du-quebec) | MAMH | XML |
| [Adresse ponctuelle](https://www.donneesquebec.ca/recherche/dataset/sag_adresse_ponctuelle) | Ville de Saguenay | CSV |
| [Limite administrative](https://www.donneesquebec.ca/recherche/dataset/sag_limite_administrative) | Ville de Saguenay | GeoJSON |

Saguenay porte le code géographique 94068, à ne pas confondre avec Petit-Saguenay.

| Fichier | Rôle | Unités |
| --- | --- | --- |
| `RL94068_2022.xml` | 2022 | 59 269 |
| `RL94068_2024.xml` | 2022, même cycle | 59 759 |
| `RL94068_2026.xml` | 2025, nouveau cycle | 60 184 |

## Modèle de données

Un schéma en étoile dans SQLite, repris tel quel dans Power BI.

```
dim_secteur      (id_secteur, secteur, arrondissement)
dim_usage_cubf   (cubf, categorie_usage)
fait_evaluation  (matricule, reference_cadastrale, annee_snapshot, annee_role,
                  id_secteur, cubf, annee_construction,
                  superficie_terrain, superficie_batiment,
                  valeur_terrain, valeur_batiment, valeur_totale, valeur_anterieure,
                  no_civique, nom_voie)
```

Quelques choix liés à la qualité des données :

- Le matricule est vide dans les fichiers 2022 et 2024. Chaque terrain est donc suivi par sa référence cadastrale, présente à 100 % dans les trois années.
- Le lien entre le rôle et les adresses se fait sur le numéro civique et le nom de rue normalisé. Il fonctionne pour environ 80 % des unités. Les autres sont surtout des terrains vacants sans adresse. Ils restent dans l'analyse sous « Non localisé ».
- La médiane est préférée à la moyenne, car quelques gros projets commerciaux tirent la moyenne vers le haut.

## Requêtes SQL

Le dossier `sql/` suit une progression en six fichiers : requêtes simples, agrégations, jointures, fonctions de fenêtrage (`LAG`, `RANK`), CTE, puis la comparaison résidentiel et commercial.

## Rapport Power BI

Le rapport `powerbi/saguenay_foncier.pbix` a trois pages : vue d'ensemble, rénovations, méthode et limites.

![Méthode et limites](powerbi/captures/3_methode.png)

Les fichiers qui l'accompagnent :

- `powerbi/data/` : les tables exportées pour Power BI
- `powerbi/modele.tmdl` : le modèle (tables, colonnes et relations)
- `powerbi/mesures.dax` : les mesures DAX
- `powerbi/theme.json` : le thème de couleurs
- `powerbi/carte_secteurs.topojson` : la carte des secteurs

Le guide `docs/guide_powerbi.md` explique comment refaire le rapport pas à pas.

## Reproduire le projet

```bash
pip install -r requirements.txt

# Placer les fichiers sources dans data/raw/ (voir les liens plus haut)

python src/extract_role_foncier.py data/raw/RL94068_2022.xml data/processed/role_2022.csv
python src/extract_role_foncier.py data/raw/RL94068_2024.xml data/processed/role_2024.csv
python src/extract_role_foncier.py data/raw/RL94068_2026.xml data/processed/role_2026.csv
python src/extract_adresses.py data/raw/sag_adresseponctuelle.csv data/processed/adresses.csv

python src/build_database.py
python src/export_powerbi.py
python src/build_carte.py

pytest
```

## Organisation du dépôt

```
data/      données sources et base SQLite
src/       scripts Python d'extraction et d'export
sql/       requêtes d'analyse
powerbi/   rapport, thème, mesures, carte et captures
docs/      plan du projet et guide Power BI
tests/     tests pytest
```
