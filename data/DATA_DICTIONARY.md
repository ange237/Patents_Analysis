# Data dictionary

All patent data comes from **PATSTAT PROD** on the EPO Technology Intelligence Platform (TIP), queried with the
SQLAlchemy code in `src/patstat_queries.py`, `src/01_extract.py`, `src/04_present_score.py` (`extract`) and
`src/05_future_score.py` (`extract`). The sector definition (CPC codes, keywords, exclusions, years) is in
`config/sector.yaml`.

**What is committed.** The full extracts are *not* committed (`.gitignore`); the extract commands in the README
regenerate them. A small sample of the main tables is committed in `data/sample/` (see the last section).

**Common rules for every extract**

| Rule | Value |
|---|---|
| Unit | DOCDB family (`docdb_family_id`); applications are the members of the selected families |
| Sector | CPC `B60L53/` or `B60L 55/00`, or one of the keywords in titles/abstracts; B63 and B64 always excluded, F03D excluded for keyword-only families |
| Patent type | `TLS201.ipr_type = 'PI'` (patents of invention; utility models left out) |
| Family year | earliest priority year: minimum of `TLS201.earliest_filing_year` over the family's applications |
| Years | families with priority year 2000-2025; Steps 3-4 keep only complete years, 2000-2022 |
| Missing publication | PATSTAT writes 9999 (year) or 9999-12-31 (date) for "not published"; these are set to missing |
| Extract dates | Step 0: 19 Dec 2026 · Step 3: 19 Dec 2026 09:32 UTC · Step 4: 19 Dec 2026 09:36 UTC (see each step's manifest) |

PATSTAT tables used: TLS201_APPLN (applications), TLS202/TLS203 (titles, abstracts; query only), TLS206_PERSON,
TLS207_PERS_APPLN (persons and their role), TLS211_PAT_PUBLN (publications), TLS212_CITATION (citations),
TLS224_APPLN_CPC (CPC codes), TLS228_DOCDB_FAM_CITN (family-to-family citations), TLS230/TLS901 (WIPO fields;
Step 1 aggregates only).

---

## 1. PATSTAT extracts (not committed)

### 1.1 `outputs/step0/raw_applicants.pkl` · applicants of every sector family · sample: `applicants.csv`

Written by `src/01_extract.py` (`applicants_by_family()`). One row per (family, applicant person). 161,482 rows,
78,396 families, priority years 2000-2025. Input of the name harmonisation in `src/02_clean.py`.

| Column | Type | Meaning | PATSTAT source |
|---|---|---|---|
| `family_id` | int | DOCDB family | TLS201.docdb_family_id |
| `year` | int | earliest priority year of the family | min(TLS201.earliest_filing_year) |
| `person_id` | int | PATSTAT person | TLS206.person_id |
| `person_name` | str | name as written on the application | TLS206.person_name |
| `psn_name` | str | EPO standardised name (PATSTAT Standardised Name) | TLS206.psn_name |
| `psn_sector` | str | sector of the person: COMPANY, INDIVIDUAL, UNIVERSITY, GOV NON-PROFIT, UNKNOWN or combinations; may be empty | TLS206.psn_sector |
| `han_name` | str | OECD HAN harmonised name | TLS206.han_name |
| `person_ctry_code` | str | 2-letter country of the person; may be empty | TLS206.person_ctry_code |
| `invt_seq_nr` | int | > 0: the applicant is also an inventor of that application (used to drop inventor-applicants) | TLS207.invt_seq_nr |

Only applicants are kept (`TLS207.applt_seq_nr > 0`).

### 1.2 `outputs/step3/cache/families.pkl` · sector families · sample: `families.csv`

Written by `src/04_present_score.py extract`. One row per family. 54,274 rows (priority years 2000-2022).

| Column | Type | Meaning | PATSTAT source |
|---|---|---|---|
| `docdb_family_id` | int | DOCDB family | TLS201.docdb_family_id |
| `priority_year` | int | earliest priority year of the family | min(TLS201.earliest_filing_year) |
| `first_publn_year` | int | first publication year of any member (9999 set to missing) | min(TLS201.earliest_publn_year) |

### 1.3 `outputs/step3/cache/members.pkl` · applications of the families · sample: `application_members.csv`

Written by `src/04_present_score.py extract`. One row per application (PI only). 114,716 rows.

| Column | Type | Meaning | PATSTAT source |
|---|---|---|---|
| `appln_id` | int | application | TLS201.appln_id |
| `docdb_family_id` | int | DOCDB family | TLS201.docdb_family_id |
| `appln_auth` | str | filing office (2 letters; EP, WO and other regional offices included) | TLS201.appln_auth |
| `appln_kind` | str | application kind, fixed-width with a trailing space (`A `, `W ` = PCT, `T `) | TLS201.appln_kind |
| `granted` | str | `Y` if the application has been granted, else `N` | TLS201.granted |

### 1.4 `outputs/step3/cache/citations.pkl` · forward citations between families

Written by `src/04_present_score.py extract`. One row per (citing family, cited sector family) pair. 487,792 rows.

| Column | Type | Meaning | PATSTAT source |
|---|---|---|---|
| `citing_family` | int | family that cites (any field) | TLS228.docdb_family_id |
| `cited_family` | int | cited family, always a sector family of 2000-2022 | TLS228.cited_docdb_family_id |
| `citing_year` | int | first publication year of the citing family (missing if unpublished) | min(TLS201.earliest_publn_year) |

### 1.5 `outputs/step3/cache/cpc.pkl` · CPC subclasses of each family

Written by `src/04_present_score.py extract`. One row per (family, CPC subclass). 194,668 rows.

| Column | Type | Meaning | PATSTAT source |
|---|---|---|---|
| `docdb_family_id` | int | DOCDB family | TLS201.docdb_family_id |
| `subclass` | str | 4-character CPC subclass, e.g. `B60L` | first 4 characters of TLS224.cpc_class_symbol |

### 1.6 `outputs/step4/cache/apps.pkl` · applications with dates · sample: `applications.csv`

Written by `src/05_future_score.py extract`. One row per application (PI only). 114,716 rows, same applications
as `members.pkl`. Also read by Step 3 for the office of first filing.

| Column | Type | Meaning | PATSTAT source |
|---|---|---|---|
| `appln_id` | int | application | TLS201.appln_id |
| `docdb_family_id` | int | DOCDB family | TLS201.docdb_family_id |
| `appln_auth` | str | filing office | TLS201.appln_auth |
| `appln_filing_date` | str (YYYY-MM-DD) | filing date of the application | TLS201.appln_filing_date |
| `earliest_publn_date` | str (YYYY-MM-DD) | first publication date of the application | TLS201.earliest_publn_date |

### 1.7 `outputs/step4/cache/cpc.pkl` · full CPC codes of each application · sample: `application_cpc.csv`

Written by `src/05_future_score.py extract`. One row per (application, CPC code). 1,725,393 rows.

| Column | Type | Meaning | PATSTAT source |
|---|---|---|---|
| `appln_id` | int | application | TLS224.appln_id |
| `docdb_family_id` | int | DOCDB family | TLS201.docdb_family_id |
| `cpc_class_symbol` | str | full CPC symbol in PATSTAT's fixed-width format, e.g. `B60L  53/16` (spaces between subclass and group) | TLS224.cpc_class_symbol |

### 1.8 `outputs/step4/cache/persons.pkl` · people per application (model years)

Written by `src/05_future_score.py extract`. One row per application of families with priority years 2008-2022.
108,336 rows.

| Column | Type | Meaning | PATSTAT source |
|---|---|---|---|
| `appln_id` | int | application | TLS207.appln_id |
| `n_inventors` | int | distinct inventors (`invt_seq_nr > 0`) | TLS207 |
| `n_applicants` | int | distinct applicants (`applt_seq_nr > 0`) | TLS207 |
| `academic` | int (0/1) | 1 if an applicant's sector contains UNIVERSITY or GOV NON-PROFIT | TLS206.psn_sector |

### 1.9 `outputs/step4/cache/bw_pat.pkl` · patents cited at publication (model years)

Written by `src/05_future_score.py extract`. One row per (application, publication, cited patent publication).
1,149,335 rows. Citations added at examination or opposition (`citn_origin` EXA, OPP) are left out, so only
information known at first publication is used.

| Column | Type | Meaning | PATSTAT source |
|---|---|---|---|
| `appln_id` | int | citing application | TLS211.appln_id |
| `publn_date` | str (YYYY-MM-DD) | date of the citing publication | TLS211.publn_date |
| `cited_pat_publn_id` | int | cited patent publication | TLS212.cited_pat_publn_id |

### 1.10 `outputs/step4/cache/bw_npl.pkl` · non-patent literature cited at publication (model years)

Same selection as 1.9, for non-patent documents. 100,621 rows.

| Column | Type | Meaning | PATSTAT source |
|---|---|---|---|
| `appln_id` | int | citing application | TLS211.appln_id |
| `publn_date` | str (YYYY-MM-DD) | date of the citing publication | TLS211.publn_date |
| `cited_npl_publn_id` | str | cited non-patent document (hash identifier) | TLS212.cited_npl_publn_id |

### 1.11 `outputs/step4/cache/cited_cpc.pkl` · CPC subclasses of the cited patents

Written by `src/05_future_score.py extract`, for the originality signal. One row per (cited publication, CPC
subclass). 778,962 rows.

| Column | Type | Meaning | PATSTAT source |
|---|---|---|---|
| `cited_pat_publn_id` | int | cited patent publication (as in 1.9) | TLS211.pat_publn_id |
| `subclass` | str | 4-character CPC subclass of the cited publication's application | first 4 characters of TLS224.cpc_class_symbol |

### Keys between the extracts

```
families.docdb_family_id ─┬─ members / apps / cpc (Step 3 and 4) .docdb_family_id
                          ├─ citations.cited_family
                          └─ raw_applicants.family_id
apps.appln_id ─── members.appln_id, cpc(step4).appln_id, persons.appln_id, bw_pat.appln_id, bw_npl.appln_id
bw_pat.cited_pat_publn_id ─── cited_cpc.cited_pat_publn_id
```

---

## 2. Row-level tables derived from the extracts (not committed)

These are rebuilt by the pipeline from the extracts above. Their columns are written by the script named.

| File | Written by | One row per | Rows | Main columns |
|---|---|---|---|---|
| `outputs/step0/applicant_info.csv` | `02_clean.py` | harmonised applicant | 24,658 | `applicant`, `type` (firm, individual, university, government / non-profit, unknown), `country`, country coverage |
| `outputs/step0/sector_family_applicants.csv` | `02_clean.py` | (family, harmonised applicant) | 92,053 | `family_id`, `year`, `applicant`, `share` (fractional count, sums to 1 per family) |
| `outputs/step0/sector_family_applicant_sectors.csv` | `02_clean.py` | (family, applicant, sector) | 111,245 | `family_id`, `year`, `applicant`, `psn_sector`, `ctry` |
| `outputs/step2/q2_applicant_summary.csv` | `landscape.py` | applicant | 18,272 | activity by period, growth, entry status, screening flags |
| `outputs/step2/q3_specialization_rta.csv` | `landscape.py` | (applicant, CPC subgroup) | 42,183 | families in subfield, `RTA`, coverage, period |
| `outputs/step2/pest/electricity_prices_all.csv` | `landscape.py` | (country, half-year, band, tax level) | 27,090 | Eurostat nrg_pc_205 prices (not PATSTAT) |
| `outputs/step3/family_indicators.csv` | `04_present_score.py` | family | 24,569 | forward citations at 3/5/7 years (raw and normalised), first office, success, offices |
| `outputs/step4/newest_families_of_the_firms.csv` | `05_future_score.py` | family of the scored firms, 2021-2022 | 3,207 | signals known at publication, model probability `p_model`, owners |

---

## 3. Committed sample (`data/sample/`)

`src/make_sample.py` draws **200 families at random (seed 42)** from `families.pkl` (priority years 2000-2022) and
keeps every row of the main tables that belongs to them. Columns are exactly those described above.

| Sample file | Full extract | Rows in sample | Rows in full extract |
|---|---|---|---|
| `families.csv` | `outputs/step3/cache/families.pkl` (1.2) | 200 | 54,274 |
| `applications.csv` | `outputs/step4/cache/apps.pkl` (1.6) | 461 | 114,716 |
| `application_members.csv` | `outputs/step3/cache/members.pkl` (1.3) | 461 | 114,716 |
| `application_cpc.csv` | `outputs/step4/cache/cpc.pkl` (1.7) | 7,033 | 1,725,393 |
| `applicants.csv` | `outputs/step0/raw_applicants.pkl` (1.1) | 516 | 161,482 |

`sample_manifest.json` records the seed, the row counts and the SHA-256 of each extract the sample was drawn from.
The sample is for inspecting the data only: every number in `outputs/` is computed on the full extracts.
