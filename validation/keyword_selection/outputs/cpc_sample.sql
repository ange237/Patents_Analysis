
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
seed AS (
    SELECT docdb_family_id FROM eligible WHERE cpc = 1
    ORDER BY FARM_FINGERPRINT(CONCAT('42:', CAST(docdb_family_id AS STRING))), docdb_family_id
    LIMIT 500
),
texts AS (
    SELECT s.docdb_family_id, b.appln_abstract,
           ROW_NUMBER() OVER (PARTITION BY s.docdb_family_id ORDER BY a.appln_id, b.appln_abstract) AS rn
    FROM seed s JOIN tls201_appln a ON a.docdb_family_id = s.docdb_family_id
    JOIN tls203_appln_abstr b ON b.appln_id = a.appln_id
    WHERE LOWER(b.appln_abstract_lg) = 'en' AND LENGTH(TRIM(b.appln_abstract)) >= 30
)
SELECT s.docdb_family_id, t.appln_abstract, COUNT(*) OVER () AS expected_rows
FROM seed s LEFT JOIN texts t ON s.docdb_family_id = t.docdb_family_id AND t.rn = 1
ORDER BY s.docdb_family_id
