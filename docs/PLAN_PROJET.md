# Plan du projet — Analyse comparative des investissements en construction par arrondissement, Ville de Saguenay

## Étape 1 — Données (terminée)
- Recherche sur Données Québec (organisation Ville de Saguenay, 27 jeux de données)
- Constat : aucun jeu "permis de construction" publié -> adaptation du plan
- Jeux retenus : rôle d'évaluation foncière (3 années), adresse ponctuelle, limite administrative

## Étape 2 — Modélisation et import SQL (terminée)
- Schéma en étoile : fait_evaluation + dim_secteur + dim_usage_cubf
- Découverte : le matricule n'est pas fiable comme clé inter-années (0% rempli
  en 2022/2024) -> utilisation de la référence cadastrale à la place
- Jointure rôle foncier <-> adresses : ~80% de correspondance

## Étape 3 — Requêtes SQL progressives (terminée)
1. Simple (comptages)
2. Agrégation (SUM/AVG/GROUP BY)
3. Jointures multi-tables
4. Fonctions de fenêtrage (LAG, RANK)
5. CTE multi-étapes (variation intra-cycle triennal par secteur)

## Étape 4 — Power BI (à venir)
- Connexion directe à saguenay_foncier.db
- Modèle étoile, mesures DAX (croissance YoY, moyenne mobile)
- Dashboard 2-3 pages avec carte par arrondissement (limite administrative GeoJSON)
