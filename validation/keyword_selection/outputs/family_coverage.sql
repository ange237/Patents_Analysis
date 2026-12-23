
WITH 
family_year AS (
    SELECT docdb_family_id FROM tls201_appln
    WHERE ipr_type = 'PI'
    GROUP BY docdb_family_id
    HAVING MIN(earliest_filing_year) BETWEEN 2000 AND 2025
),
symbols AS (
    SELECT a.docdb_family_id, REPLACE(c.cpc_class_symbol, ' ', '') AS symbol
    FROM tls201_appln a JOIN tls224_appln_cpc c ON a.appln_id = c.appln_id
),
classification AS (
    SELECT docdb_family_id,
           MAX(CASE WHEN symbol LIKE 'B60L53/%' OR symbol LIKE 'B60L55/00%' THEN 1 ELSE 0 END) AS cpc,
           MAX(CASE WHEN symbol LIKE 'B63%' OR symbol LIKE 'B64%' THEN 1 ELSE 0 END) AS excluded,
           MAX(CASE WHEN symbol LIKE 'F03D%' THEN 1 ELSE 0 END) AS wind
    FROM symbols GROUP BY docdb_family_id
),
eligible AS (
    SELECT y.docdb_family_id, COALESCE(c.cpc, 0) AS cpc
    FROM family_year y LEFT JOIN classification c ON y.docdb_family_id = c.docdb_family_id
    WHERE COALESCE(c.excluded, 0) = 0 AND (c.cpc = 1 OR COALESCE(c.wind, 0) = 0)
)
,
text_fields AS (
    SELECT e.docdb_family_id, e.cpc,
           LOWER(COALESCE(t.appln_title, '')) AS title,
           LOWER(COALESCE(b.appln_abstract, '')) AS abstract_text
    FROM eligible e JOIN tls201_appln a ON a.docdb_family_id = e.docdb_family_id
    LEFT JOIN tls202_appln_title t ON t.appln_id = a.appln_id
    LEFT JOIN tls203_appln_abstr b ON b.appln_id = a.appln_id
),
family_flags AS (
    SELECT docdb_family_id, cpc, MAX(CASE WHEN (title LIKE '%electric vehicle charging%' OR abstract_text LIKE '%electric vehicle charging%') THEN 1 ELSE 0 END) AS kw_00, MAX(CASE WHEN (title LIKE '%ev charging station%' OR abstract_text LIKE '%ev charging station%') THEN 1 ELSE 0 END) AS kw_01, MAX(CASE WHEN (title LIKE '%vehicle charging system%' OR abstract_text LIKE '%vehicle charging system%') THEN 1 ELSE 0 END) AS kw_02, MAX(CASE WHEN (title LIKE '%electric vehicle charger%' OR abstract_text LIKE '%electric vehicle charger%') THEN 1 ELSE 0 END) AS kw_03, MAX(CASE WHEN (title LIKE '%wireless vehicle charging%' OR abstract_text LIKE '%wireless vehicle charging%') THEN 1 ELSE 0 END) AS kw_04, MAX(CASE WHEN (title LIKE '%inductive vehicle charging%' OR abstract_text LIKE '%inductive vehicle charging%') THEN 1 ELSE 0 END) AS kw_05, MAX(CASE WHEN (title LIKE '%fast charging electric vehicle%' OR abstract_text LIKE '%fast charging electric vehicle%') THEN 1 ELSE 0 END) AS kw_06, MAX(CASE WHEN (title LIKE '%vehicle-to-grid%' OR abstract_text LIKE '%vehicle-to-grid%') THEN 1 ELSE 0 END) AS kw_07, MAX(CASE WHEN (title LIKE '%v2g charging%' OR abstract_text LIKE '%v2g charging%') THEN 1 ELSE 0 END) AS kw_08, MAX(CASE WHEN (title LIKE '%battery swapping electric vehicle%' OR abstract_text LIKE '%battery swapping electric vehicle%') THEN 1 ELSE 0 END) AS kw_09, MAX(CASE WHEN (title LIKE '%electric vehicle supply equipment%' OR abstract_text LIKE '%electric vehicle supply equipment%') THEN 1 ELSE 0 END) AS kw_10, MAX(CASE WHEN (title LIKE '%evse%' OR abstract_text LIKE '%evse%') THEN 1 ELSE 0 END) AS kw_11, MAX(CASE WHEN (title LIKE '%charging an electric vehicle%' OR abstract_text LIKE '%charging an electric vehicle%') THEN 1 ELSE 0 END) AS kw_12, MAX(CASE WHEN ((title LIKE '%charging station%' OR abstract_text LIKE '%charging station%') AND has_vehicle) THEN 1 ELSE 0 END) AS kw_13, MAX(CASE WHEN ((title LIKE '%charging pile%' OR abstract_text LIKE '%charging pile%') AND has_vehicle) THEN 1 ELSE 0 END) AS kw_14, MAX(CASE WHEN ((title LIKE '%charge point%' OR abstract_text LIKE '%charge point%') AND has_vehicle) THEN 1 ELSE 0 END) AS kw_15, MAX(CASE WHEN ((title LIKE '%on-board charger%' OR abstract_text LIKE '%on-board charger%') AND has_vehicle) THEN 1 ELSE 0 END) AS kw_16, MAX(CASE WHEN ((title LIKE '%charging connector%' OR abstract_text LIKE '%charging connector%') AND has_vehicle) THEN 1 ELSE 0 END) AS kw_17, MAX(CASE WHEN ((title LIKE '%wireless charging%' OR abstract_text LIKE '%wireless charging%') AND has_vehicle) THEN 1 ELSE 0 END) AS kw_18, MAX(CASE WHEN ((title LIKE '%inductive charging%' OR abstract_text LIKE '%inductive charging%') AND has_vehicle) THEN 1 ELSE 0 END) AS kw_19, MAX(CASE WHEN ((title LIKE '%dc fast charging%' OR abstract_text LIKE '%dc fast charging%') AND has_vehicle) THEN 1 ELSE 0 END) AS kw_20, MAX(CASE WHEN (title LIKE '%vehicle to grid%' OR abstract_text LIKE '%vehicle to grid%') THEN 1 ELSE 0 END) AS kw_21, MAX(CASE WHEN (title LIKE '%v2g%' OR abstract_text LIKE '%v2g%') THEN 1 ELSE 0 END) AS kw_22, MAX(CASE WHEN ((title LIKE '%bidirectional charging%' OR abstract_text LIKE '%bidirectional charging%') AND has_vehicle) THEN 1 ELSE 0 END) AS kw_23, MAX(CASE WHEN ((title LIKE '%battery swapping%' OR abstract_text LIKE '%battery swapping%') AND has_vehicle) THEN 1 ELSE 0 END) AS kw_24, MAX(CASE WHEN ((title LIKE '%battery exchange%' OR abstract_text LIKE '%battery exchange%') AND has_vehicle) THEN 1 ELSE 0 END) AS kw_25
    FROM (SELECT text_fields.*, (REGEXP_CONTAINS(title, '(^|[^a-z0-9])(electric vehicle|electric car|electric bus|electric truck|plug-in hybrid|plug in hybrid|ev|evs|bev|phev)([^a-z0-9]|$)') OR REGEXP_CONTAINS(abstract_text, '(^|[^a-z0-9])(electric vehicle|electric car|electric bus|electric truck|plug-in hybrid|plug in hybrid|ev|evs|bev|phev)([^a-z0-9]|$)')) AS has_vehicle FROM text_fields) v
    GROUP BY docdb_family_id, cpc
),
patterns AS (
    SELECT cpc, kw_00, kw_01, kw_02, kw_03, kw_04, kw_05, kw_06, kw_07, kw_08, kw_09, kw_10, kw_11, kw_12, kw_13, kw_14, kw_15, kw_16, kw_17, kw_18, kw_19, kw_20, kw_21, kw_22, kw_23, kw_24, kw_25, COUNT(*) AS families
    FROM family_flags WHERE cpc = 1 OR kw_00 = 1 OR kw_01 = 1 OR kw_02 = 1 OR kw_03 = 1 OR kw_04 = 1 OR kw_05 = 1 OR kw_06 = 1 OR kw_07 = 1 OR kw_08 = 1 OR kw_09 = 1 OR kw_10 = 1 OR kw_11 = 1 OR kw_12 = 1 OR kw_13 = 1 OR kw_14 = 1 OR kw_15 = 1 OR kw_16 = 1 OR kw_17 = 1 OR kw_18 = 1 OR kw_19 = 1 OR kw_20 = 1 OR kw_21 = 1 OR kw_22 = 1 OR kw_23 = 1 OR kw_24 = 1 OR kw_25 = 1
    GROUP BY cpc, kw_00, kw_01, kw_02, kw_03, kw_04, kw_05, kw_06, kw_07, kw_08, kw_09, kw_10, kw_11, kw_12, kw_13, kw_14, kw_15, kw_16, kw_17, kw_18, kw_19, kw_20, kw_21, kw_22, kw_23, kw_24, kw_25
)
SELECT cpc, kw_00, kw_01, kw_02, kw_03, kw_04, kw_05, kw_06, kw_07, kw_08, kw_09, kw_10, kw_11, kw_12, kw_13, kw_14, kw_15, kw_16, kw_17, kw_18, kw_19, kw_20, kw_21, kw_22, kw_23, kw_24, kw_25, families, COUNT(*) OVER () AS expected_rows FROM patterns
