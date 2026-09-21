-- 04_window_functions.sql
-- Niveau 4 : fonctions de fenêtrage (LAG, RANK)

-- Évolution de la valeur bâtie totale par arrondissement, d'un rôle à l'autre
WITH valeur_par_annee AS (
    SELECT
        ds.arrondissement,
        fe.annee_snapshot,
        SUM(fe.valeur_batiment) AS valeur_batiment_totale
    FROM fait_evaluation fe
    JOIN dim_secteur ds ON ds.id_secteur = fe.id_secteur
    WHERE fe.valeur_batiment IS NOT NULL
    GROUP BY ds.arrondissement, fe.annee_snapshot
)
SELECT
    arrondissement,
    annee_snapshot,
    valeur_batiment_totale,
    LAG(valeur_batiment_totale) OVER (
        PARTITION BY arrondissement ORDER BY annee_snapshot
    ) AS valeur_role_precedent,
    ROUND(
        100.0 * (valeur_batiment_totale - LAG(valeur_batiment_totale) OVER (
            PARTITION BY arrondissement ORDER BY annee_snapshot
        )) / NULLIF(LAG(valeur_batiment_totale) OVER (
            PARTITION BY arrondissement ORDER BY annee_snapshot
        ), 0), 2
    ) AS croissance_pct
FROM valeur_par_annee
ORDER BY arrondissement, annee_snapshot;

-- Classement des secteurs selon leur valeur bâtie totale, rôle 2026
SELECT
    ds.secteur,
    ds.arrondissement,
    SUM(fe.valeur_batiment) AS valeur_batiment_totale,
    RANK() OVER (ORDER BY SUM(fe.valeur_batiment) DESC) AS rang
FROM fait_evaluation fe
JOIN dim_secteur ds ON ds.id_secteur = fe.id_secteur
WHERE fe.annee_snapshot = '2026'
  AND fe.valeur_batiment IS NOT NULL
GROUP BY ds.secteur, ds.arrondissement
ORDER BY rang;
