-- 06_residentiel_vs_commercial.sql
-- La moyenne des hausses restait faussée par une poignée de gros projets commerciaux
-- (jusqu'à 1,8M$), même après la correction de 05_cte.sql. On sépare résidentiel/
-- non-résidentiel et on ajoute la médiane, plus fidèle à "la rénovation typique".


WITH refs_uniques_2022 AS (
    SELECT reference_cadastrale FROM fait_evaluation
    WHERE annee_snapshot = '2022' AND reference_cadastrale IS NOT NULL
    GROUP BY reference_cadastrale HAVING COUNT(*) = 1
),
refs_uniques_2024 AS (
    SELECT reference_cadastrale FROM fait_evaluation
    WHERE annee_snapshot = '2024' AND reference_cadastrale IS NOT NULL
    GROUP BY reference_cadastrale HAVING COUNT(*) = 1
),
par_unite AS (
    SELECT reference_cadastrale, id_secteur, annee_snapshot, valeur_batiment, cubf
    FROM fait_evaluation
    WHERE valeur_batiment IS NOT NULL
      AND reference_cadastrale IN (SELECT reference_cadastrale FROM refs_uniques_2022)
      AND reference_cadastrale IN (SELECT reference_cadastrale FROM refs_uniques_2024)
),
variation_hausse AS (
    -- On ne garde que les hausses (variation > 0) : c'est le signal
    -- d'investissement en construction/rénovation qui nous intéresse ici
    SELECT
        ds.secteur,
        CASE WHEN a.cubf LIKE '1%' THEN 'Résidentiel' ELSE 'Non-résidentiel' END AS categorie,
        (b.valeur_batiment - a.valeur_batiment) AS variation
    FROM par_unite a
    JOIN par_unite b
        ON a.reference_cadastrale = b.reference_cadastrale
        AND a.annee_snapshot = '2022'
        AND b.annee_snapshot = '2024'
    JOIN dim_secteur ds ON ds.id_secteur = a.id_secteur
    WHERE (b.valeur_batiment - a.valeur_batiment) > 0
),
rangs AS (
    -- Rang de chaque valeur (triée croissant) et taille du groupe,
    -- nécessaires pour repérer la ou les valeurs du milieu
    SELECT
        secteur,
        categorie,
        variation,
        ROW_NUMBER() OVER (PARTITION BY secteur, categorie ORDER BY variation) AS rang,
        COUNT(*)     OVER (PARTITION BY secteur, categorie)                   AS nb_total
    FROM variation_hausse
),
mediane AS (
    -- La médiane = moyenne des rangs (nb_total+1)/2 et (nb_total+2)/2
    -- (division entière) : si nb_total est impair, les deux rangs sont
    -- identiques (la valeur centrale) ; s'il est pair, ce sont les deux
    -- valeurs centrales, dont AVG() donne la vraie médiane.
    SELECT secteur, categorie, AVG(variation) AS mediane_hausse
    FROM rangs
    WHERE rang IN ((nb_total + 1) / 2, (nb_total + 2) / 2)
    GROUP BY secteur, categorie
)
SELECT
    vh.secteur,
    vh.categorie,
    COUNT(*)                        AS nb_hausses,
    ROUND(AVG(vh.variation), 0)     AS moyenne_hausse,
    ROUND(m.mediane_hausse, 0)      AS mediane_hausse,
    ROUND(MAX(vh.variation), 0)     AS max_hausse
FROM variation_hausse vh
JOIN mediane m ON m.secteur = vh.secteur AND m.categorie = vh.categorie
GROUP BY vh.secteur, vh.categorie
ORDER BY vh.secteur, vh.categorie;
