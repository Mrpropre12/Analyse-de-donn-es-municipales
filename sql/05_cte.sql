-- 05_cte.sql
-- Niveau 5 : CTE structurées en plusieurs étapes
-- Objectif : identifier les secteurs où la valeur du bâti augmente
-- le plus vite EN COURS DE CYCLE TRIENNAL (2024 vs 2022, même millésime
-- de rôle) -- signal le plus proche d'un "investissement en construction"
-- déclaré (rénovation/agrandissement), par opposition à une hausse liée
-- uniquement au marché immobilier (visible seulement entre deux cycles,
-- ex. 2026 vs 2024).
--
-- NOTE : le matricule (RL0103Ax) n'est pas rempli dans les fichiers
-- 2022/2024 de Saguenay (0% de remplissage). On utilise donc la référence
-- cadastrale (division-section-emplacement, RL0104A/B/C), présente à 100%
-- dans les 3 années, comme identifiant stable d'une même unité foncière
-- dans le temps.

WITH par_unite AS (
    -- Étape 1 : valeur bâtiment par unité, pour chaque rôle disponible
    SELECT
        reference_cadastrale,
        id_secteur,
        annee_snapshot,
        valeur_batiment
    FROM fait_evaluation
    WHERE valeur_batiment IS NOT NULL
      AND reference_cadastrale IS NOT NULL
),
variation_intra_cycle AS (
    -- Étape 2 : variation 2022 -> 2024 (même cycle triennal) par unité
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
    -- Étape 3 : agrégation par secteur
    SELECT
        id_secteur,
        COUNT(*)                                  AS nb_unites_suivies,
        SUM(CASE WHEN variation > 0 THEN 1 ELSE 0 END) AS nb_unites_en_hausse,
        ROUND(SUM(variation), 0)                  AS variation_totale,
        ROUND(AVG(variation), 0)                  AS variation_moyenne
    FROM variation_intra_cycle
    GROUP BY id_secteur
)
-- Étape 4 : résultat final, secteurs classés par dynamisme de construction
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
