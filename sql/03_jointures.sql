-- 03_jointures.sql
-- Niveau 3 : jointures multi-tables
-- (remplace le plan initial "permis + rôle foncier" : ici on croise
--  secteur géographique ET catégorie d'usage pour voir où se concentre
--  la valeur bâtie résidentielle par rapport au terrain, un indicateur
--  du dynamisme de construction par secteur)

SELECT
    ds.arrondissement,
    ds.secteur,
    du.categorie_usage,
    COUNT(*)                                                   AS nb_unites,
    ROUND(SUM(fe.valeur_terrain), 0)                           AS valeur_terrain_totale,
    ROUND(SUM(fe.valeur_batiment), 0)                          AS valeur_batiment_totale,
    ROUND(SUM(fe.valeur_batiment) * 1.0 / NULLIF(SUM(fe.valeur_terrain), 0), 2)
                                                                AS ratio_batiment_terrain
FROM fait_evaluation fe
JOIN dim_secteur ds     ON ds.id_secteur = fe.id_secteur
JOIN dim_usage_cubf du  ON du.cubf = fe.cubf
WHERE fe.annee_snapshot = '2026'
GROUP BY ds.arrondissement, ds.secteur, du.categorie_usage
HAVING nb_unites >= 20
ORDER BY ratio_batiment_terrain DESC;
