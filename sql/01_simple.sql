-- 01_simple.sql
-- Niveau 1 : requêtes simples (comptage, filtres)

-- Nombre d'unités d'évaluation par arrondissement, pour le rôle 2026
SELECT
    ds.arrondissement,
    COUNT(*) AS nb_unites
FROM fait_evaluation fe
JOIN dim_secteur ds ON ds.id_secteur = fe.id_secteur
WHERE fe.annee_snapshot = '2026'
GROUP BY ds.arrondissement
ORDER BY nb_unites DESC;

-- Nombre de propriétés par année de construction (par décennie), tous rôles confondus
SELECT
    (CAST(annee_construction AS INT) / 10) * 10 AS decennie_construction,
    COUNT(*) AS nb_batiments
FROM fait_evaluation
WHERE annee_construction IS NOT NULL
  AND annee_snapshot = '2026'
GROUP BY decennie_construction
ORDER BY decennie_construction;
