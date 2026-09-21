-- 02_agregation.sql
-- Niveau 2 : agrégations (SUM, AVG, GROUP BY)

-- Valeur totale du bâti par secteur (rôle 2026)
SELECT
    ds.secteur,
    ds.arrondissement,
    SUM(fe.valeur_batiment)                       AS valeur_batiment_totale,
    ROUND(AVG(fe.valeur_batiment), 0)              AS valeur_batiment_moyenne,
    COUNT(*)                                       AS nb_unites
FROM fait_evaluation fe
JOIN dim_secteur ds ON ds.id_secteur = fe.id_secteur
WHERE fe.annee_snapshot = '2026'
  AND fe.valeur_batiment IS NOT NULL
GROUP BY ds.secteur, ds.arrondissement
ORDER BY valeur_batiment_totale DESC;

-- Valeur moyenne par catégorie d'usage (CUBF), rôle 2026
SELECT
    du.categorie_usage,
    COUNT(*)                          AS nb_unites,
    ROUND(AVG(fe.valeur_totale), 0)   AS valeur_moyenne
FROM fait_evaluation fe
JOIN dim_usage_cubf du ON du.cubf = fe.cubf
WHERE fe.annee_snapshot = '2026'
GROUP BY du.categorie_usage
ORDER BY valeur_moyenne DESC;
