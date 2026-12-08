# Guide : construire le rapport Power BI

Ce guide part d'un Power BI Desktop vide, en français. Compte environ 2 à 3 heures.
Les libellés des menus peuvent varier un peu selon ta version : si un nom ne correspond pas exactement, cherche le plus proche.

Fichiers utilisés, tous dans le dossier `powerbi/` du projet :

| Fichier | Rôle |
|---|---|
| `data/fait_evaluation.csv` | une ligne par unité d'évaluation et par année |
| `data/variation_2022_2024.csv` | une ligne par terrain suivi entre 2022 et 2024 |
| `data/dim_secteur.csv` | les 7 secteurs et « Non localisé » |
| `data/dim_usage.csv` | code CUBF et catégorie d'usage |
| `carte_secteurs.topojson` | les contours des secteurs |
| `theme.json` | les couleurs et les polices |
| `mesures.dax` | les 10 mesures à coller |

Si les CSV ou la carte manquent, régénère-les :

```powershell
.venv\Scripts\python src\export_powerbi.py
.venv\Scripts\python src\build_carte.py
```

## 1. Préparer Power BI

1. Installe Power BI Desktop depuis le Microsoft Store.
2. Ouvre-le et connecte-toi avec ton compte étudiant (en haut à droite).
3. La **Carte de formes** est directement dans le volet Visualisations des versions récentes. Si elle n'y est pas, active-la dans **Fichier > Options et paramètres > Options > Fonctionnalités en préversion**.
4. Enregistre tout de suite le fichier vide sous `powerbi/saguenay_foncier.pbix`.

## Raccourci : créer tout le modèle d'un coup (vue TMDL)

Les sections 2 à 5 peuvent se faire en une minute avec le script `powerbi/modele.tmdl`. Il crée le paramètre `DossierDonnees`, les 4 tables, les relations et les 10 mesures.

1. Ouvre `powerbi/modele.tmdl`. À la ligne 3, remplace `C:\chemin\vers\` par l'emplacement de ton clone du dépôt, en gardant la barre oblique finale. Copie ensuite tout le texte.
2. Dans Power BI, clique sur l'icône **TMDL** dans la barre de gauche, colle le script, puis clique sur **Appliquer**.
3. Clique sur **Actualiser maintenant** (ou **Appliquer les modifications**) dans le bandeau jaune pour charger les données.

Tu peux ensuite passer directement à la section 6. Les formats des mesures sont déjà réglés.

## 2. Le paramètre de dossier

Ce paramètre évite d'écrire le chemin complet dans chaque requête. Sur un autre PC, il suffira de le changer.

1. **Accueil > Transformer les données** pour ouvrir Power Query.
2. **Accueil > Gérer les paramètres > Nouveau paramètre**.
3. Nom : `DossierDonnees`. Type : **Texte**. Valeur actuelle : le chemin du dossier `data`, avec la barre oblique finale, par exemple `C:\chemin\vers\Analyse-de-donn-es-municipales\powerbi\data\`.

## 3. Importer les 4 tables

Pour chaque table : **Accueil > Nouvelle source > Requête vide**, puis **Accueil > Éditeur avancé**, colle le code, valide, et renomme la requête avec le nom indiqué.

**fait_evaluation**

```
let
    Source = Csv.Document(File.Contents(DossierDonnees & "fait_evaluation.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Entetes = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Types = Table.TransformColumnTypes(Entetes, {
        {"annee_snapshot", Int64.Type}, {"annee_role", Int64.Type}, {"id_secteur", Int64.Type},
        {"cubf", type text}, {"annee_construction", Int64.Type},
        {"superficie_terrain", Int64.Type}, {"superficie_batiment", Int64.Type},
        {"valeur_terrain", Int64.Type}, {"valeur_batiment", Int64.Type}, {"valeur_totale", Int64.Type}
    })
in
    Types
```

**variation_2022_2024**

```
let
    Source = Csv.Document(File.Contents(DossierDonnees & "variation_2022_2024.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Entetes = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Types = Table.TransformColumnTypes(Entetes, {
        {"reference_cadastrale", type text}, {"id_secteur", Int64.Type}, {"cubf", type text},
        {"valeur_2022", Int64.Type}, {"valeur_2024", Int64.Type},
        {"variation", Int64.Type}, {"en_hausse", Int64.Type}
    })
in
    Types
```

**dim_secteur**

```
let
    Source = Csv.Document(File.Contents(DossierDonnees & "dim_secteur.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Entetes = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Types = Table.TransformColumnTypes(Entetes, {
        {"id_secteur", Int64.Type}, {"secteur", type text}, {"arrondissement", type text}
    })
in
    Types
```

**dim_usage**

```
let
    Source = Csv.Document(File.Contents(DossierDonnees & "dim_usage.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Entetes = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Types = Table.TransformColumnTypes(Entetes, {
        {"cubf", type text}, {"categorie_usage", type text}
    })
in
    Types
```

Puis **Accueil > Fermer et appliquer**.

Vérification rapide : dans la vue Données, `fait_evaluation` doit avoir 179 212 lignes et `variation_2022_2024` 48 676 lignes (le nombre s'affiche en bas à gauche).

## 4. Les relations

Va dans la vue **Modèle** (troisième icône à gauche). Supprime les relations créées automatiquement si elles ne correspondent pas, puis crée ces 4 relations en glissant une colonne sur l'autre :

| De (plusieurs) | Vers (un) |
|---|---|
| `fait_evaluation[id_secteur]` | `dim_secteur[id_secteur]` |
| `fait_evaluation[cubf]` | `dim_usage[cubf]` |
| `variation_2022_2024[id_secteur]` | `dim_secteur[id_secteur]` |
| `variation_2022_2024[cubf]` | `dim_usage[cubf]` |

Toutes en cardinalité **Plusieurs à un (*:1)** et direction de filtre **Unique**.

Dans `dim_secteur`, sélectionne la colonne `secteur` puis **Outils de colonne > Trier par colonne > id_secteur**, pour garder le même ordre partout.

## 5. Les mesures

1. **Accueil > Entrer des données**, nomme la table `_Mesures`, laisse la colonne vide et charge.
2. Pour chaque mesure de `powerbi/mesures.dax` : clic droit sur `_Mesures` > **Nouvelle mesure**, colle le bloc (du nom jusqu'à la ligne vide suivante).
3. Supprime ensuite la colonne vide de `_Mesures` : la table passe en haut de la liste avec une icône de calculatrice.
4. Formats (onglet **Outils de mesure**) :
   - `Valeur totale`, `Valeur bâtie moyenne`, les deux hausses : **Devise**, 0 décimale, symbole $.
   - `Part non localisée`, `Croissance entre rôles`, `% terrains en hausse` : **Pourcentage**, 1 décimale.
   - `Nb unités`, `Nb terrains suivis`, `Nb terrains en hausse` : **Nombre entier** avec séparateur de milliers.

## 6. Le thème

**Affichage > Thèmes > Parcourir les thèmes**, choisis `powerbi/theme.json`.

Pour garder les mêmes couleurs partout, fixe celles des arrondissements dans chaque visuel qui les affiche (**Format > Couleurs des barres** ou **Couleurs des données**) :

| Arrondissement | Couleur |
|---|---|
| Chicoutimi | `#1F4E79` |
| Jonquière | `#2A9D8F` |
| La Baie | `#E9A23B` |
| Non localisé | `#A0A4A8` |

## 7. Page 1 : Vue d'ensemble

Renomme la page « Vue d'ensemble ». Dans le volet **Filtres**, ajoute `fait_evaluation[annee_snapshot]` dans **Filtres de cette page** et garde seulement 2026.

1. **Titre** (zone de texte) : « Le parc immobilier de Saguenay en 2026 ».
2. **Trois cartes** (visuel Carte) en haut : `Nb unités`, `Valeur totale`, `Part non localisée`. Renomme les étiquettes : « Unités d'évaluation », « Valeur foncière totale », « Unités sans secteur ».
3. **Carte de formes** (moitié gauche) :
   - Emplacement : `dim_secteur[secteur]`. Saturation des couleurs : `Valeur totale`.
   - **Format > Paramètres de la carte > Type de carte : Carte personnalisée**, puis charge `powerbi/carte_secteurs.topojson`.
   - Dans **Clés de la carte**, vérifie que les 7 secteurs sont bien associés. « Non localisé » n'a pas de forme, c'est normal.
4. **Graphique à barres groupées** : axe Y `dim_secteur[arrondissement]`, axe X `Valeur totale`. Titre « Valeur foncière par arrondissement ».
5. **Graphique à barres groupées** : axe Y `dim_usage[categorie_usage]`, axe X `Nb unités`, tri décroissant. Titre « Unités par type d'usage ».
6. **Segment** (slicer) sur `dim_secteur[arrondissement]`, en style **Mosaïque**.

## 8. Page 2 : Rénovations 2022 → 2024

C'est la page clé. Pas de filtre d'année ici : la table `variation_2022_2024` ne concerne que cette période.

1. **Titre** : « Où rénove-t-on à Saguenay ? (2022 → 2024) ».
2. **Zone de texte de constat** sous le titre, par exemple : « Les secteurs ruraux rénovent deux fois plus souvent : 10,8 % des terrains à Shipshaw contre 4,8 % à Chicoutimi. » Adapte la phrase si tes chiffres diffèrent.
3. **Trois cartes** : `% terrains en hausse`, `Hausse médiane (terrains en hausse)`, `Nb terrains suivis`. Étiquettes : « Terrains rénovés », « Hausse typique », « Terrains suivis ».
4. **Carte de formes** : même réglage qu'en page 1, mais Saturation des couleurs : `% terrains en hausse`.
5. **Graphique à barres groupées** : axe Y `dim_secteur[secteur]`, axe X `% terrains en hausse`, tri décroissant. Titre « Part des terrains rénovés par secteur ».
6. **Matrice** :
   - Lignes : `dim_secteur[secteur]`.
   - Valeurs : `Nb terrains en hausse`, `Hausse médiane (terrains en hausse)`, `Hausse moyenne (terrains en hausse)`.
   - Titre « Médiane ou moyenne : l'effet des gros projets ».
7. **Segment** sur `dim_usage[categorie_usage]`, pour comparer Résidentiel et le reste.

### Plan B si la carte de formes ne marche pas

Remplace les deux cartes de formes par un **graphique à barres groupées** : axe Y `dim_secteur[secteur]`, axe X la même mesure que la carte, tri décroissant, barres colorées par **Format > Barres > Couleur > fx** (dégradé du clair au foncé). Le reste du guide ne change pas.

## 9. Page 3 : Méthode et limites

Une page de texte, courte, dans une ou deux zones de texte. Proposition :

> **Données.** Rôle d'évaluation foncière de Saguenay (MAMH) pour 2022, 2024 et 2026, adresses ponctuelles et limites administratives de la Ville. Toutes en données ouvertes sur Données Québec.
>
> **Pourquoi pas les permis de construction ?** Saguenay ne les publie pas. On mesure donc les rénovations par la hausse de la valeur d'un bâtiment entre 2022 et 2024, deux fichiers du même rôle triennal.
>
> **Suivre un terrain dans le temps.** Le matricule est vide en 2022 et 2024. On utilise la référence cadastrale, en écartant les terrains qui portent plusieurs bâtiments.
>
> **Médiane plutôt que moyenne.** Quelques gros projets commerciaux tirent la moyenne vers le haut. La médiane décrit mieux la rénovation typique.
>
> **Limites.** Environ 19 % des unités n'ont pas pu être rattachées à un secteur (surtout des terrains sans adresse). La hausse de 34 % entre 2024 et 2026 vient du nouveau rôle, pas d'investissements.

Ajoute à droite une petite **table** : `fait_evaluation[annee_snapshot]`, `Valeur totale`, `Croissance entre rôles`. Elle montre le saut de 2026 dû au nouveau rôle. Ajoute en bas le lien vers le repo GitHub.

## 10. Vérifier avec les valeurs de contrôle

Compare tes visuels à ces chiffres, calculés directement depuis les CSV. Un écart veut presque toujours dire une relation manquante ou un filtre oublié.

**Par année (table de la page 3)**

| Année | Unités | Valeur totale | Croissance | Part non localisée |
|---|---|---|---|---|
| 2022 | 59 269 | 16 741 535 400 $ | | 20,0 % |
| 2024 | 59 759 | 17 196 808 500 $ | 2,7 % | 19,7 % |
| 2026 | 60 184 | 23 100 654 900 $ | 34,3 % | 19,3 % |

**Page 1 (2026)**

| Arrondissement | Unités | Valeur totale |
|---|---|---|
| Chicoutimi | 21 592 | 9 339 591 900 $ |
| Jonquière | 21 367 | 8 492 256 500 $ |
| La Baie | 5 615 | 2 500 560 700 $ |
| Non localisé | 11 610 | 2 768 245 800 $ |

Résidentiel : 49 731 unités. Terrains vacants et autres : 6 332. Valeur bâtie moyenne : 339 027 $.

**Page 2 (2022 → 2024)**

| Secteur | Terrains suivis | En hausse | % en hausse | Hausse médiane | Hausse moyenne |
|---|---|---|---|---|---|
| Shipshaw | 1 365 | 147 | 10,8 % | 17 500 $ | 28 850 $ |
| Laterrière | 1 976 | 196 | 9,9 % | 16 500 $ | 30 081 $ |
| Lac-Kénogami | 1 567 | 139 | 8,9 % | 29 600 $ | 76 495 $ |
| La Baie | 5 249 | 325 | 6,2 % | 16 400 $ | 46 270 $ |
| Non localisé | 3 536 | 224 | 6,3 % | 22 600 $ | 186 494 $ |
| Jonquière | 17 493 | 859 | 4,9 % | 16 100 $ | 62 833 $ |
| Chicoutimi | 16 561 | 799 | 4,8 % | 17 100 $ | 51 661 $ |
| Canton-Tremblay | 929 | 38 | 4,1 % | 20 400 $ | 26 811 $ |
| **Total** | **48 676** | **2 727** | **5,6 %** | **17 200 $** | **63 752 $** |

Résidentiel seulement : 5,5 % en hausse, médiane 16 400 $. Autres usages : 8,0 % en hausse, médiane 155 600 $, moyenne 431 903 $.

## 11. Captures pour le README

Masque les volets de droite (Filtres, Visualisations, Données) pour que la page prenne toute la largeur, puis capture chaque page avec l'outil Capture d'écran de Windows (`Windows + Maj + S`).

Enregistre dans `powerbi/captures/` :

- `1_vue_ensemble.png`
- `2_renovations.png`
- `3_methode.png`

## 12. Publier (facultatif)

**Accueil > Publier**, choisis **Mon espace de travail**. Dans le service Power BI, ouvre le rapport puis **Fichier > Incorporer le rapport > Publier sur le web (public)**. Si l'option est grisée, ton université l'a désactivée : la vidéo et les captures suffiront.
