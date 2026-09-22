-- Première version buguée : la référence cadastrale n'est pas unique pour ~1,3% des lots
-- (plusieurs bâtiments sur un même terrain), ce qui créait de faux appariements et des
-- baisses de valeur artificielles de centaines de millions $. Corrigé en ne comparant que
-- les lots à un seul bâtiment dans les deux années.

WITH refs_uniques_2022 AS (
    SELECT reference_cadastrale
    FROM fait_evaluation
    WHERE annee_snapshot = '2022' AND reference_cadastrale IS NOT NULL
    GROUP BY reference_cadastrale
    HAVING COUNT(*) = 1
),
refs_uniques_2024 AS (
    SELECT reference_cadastrale
    FROM fait_evaluation
    WHERE annee_snapshot = '2024' AND reference_cadastrale IS NOT NULL
    GROUP BY reference_cadastrale
    HAVING COUNT(*) = 1
),
par_unite AS (
    SELECT
        reference_cadastrale,
        id_secteur,
        annee_snapshot,
        valeur_batiment
    FROM fait_evaluation
    WHERE valeur_batiment IS NOT NULL
      AND reference_cadastrale IN (SELECT reference_cadastrale FROM refs_uniques_2022)
      AND reference_cadastrale IN (SELECT reference_cadastrale FROM refs_uniques_2024)
),
variation_intra_cycle AS (
    SELECT
        a.reference_cadastrale,
        a.id_secteur,
        a.valeur_batiment AS valeur_2022,
        b.valeur_batiment AS valeur_2024,
        (b.valeur_batiment - a.valeur_batiment) AS variation
    FROM par_unite a
    JOIN par_unite b
        ON a.reference_cadastrale = b.reference_cadastrale
        AND a.annee_snapshot = '2022'
        AND b.annee_snapshot = '2024'
),
agrege_secteur AS (
    SELECT
        id_secteur,
        COUNT(*) AS nb_unites_suivies,
        SUM(CASE WHEN variation > 0 THEN 1 ELSE 0 END) AS nb_unites_en_hausse,
        ROUND(SUM(variation), 0) AS variation_totale,
        ROUND(AVG(variation), 0) AS variation_moyenne
    FROM variation_intra_cycle
    GROUP BY id_secteur
)
SELECT
    ds.secteur,
    ds.arrondissement,
    ag.nb_unites_suivies,
    ag.nb_unites_en_hausse,
    ROUND(100.0 * ag.nb_unites_en_hausse / ag.nb_unites_suivies, 1) AS pct_unites_en_hausse,
    ag.variation_totale,
    ag.variation_moyenne
FROM agrege_secteur ag
JOIN dim_secteur ds ON ds.id_secteur = ag.id_secteur
ORDER BY variation_totale DESC;