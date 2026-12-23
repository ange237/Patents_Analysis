# Steps 0-2 · Data, general description, competitive landscape: method notes (for the technical appendix)

Team 09 · EV charging systems · client: Toyota.
Code: `src/01_extract.py`, `src/patstat_queries.py` (queries), `src/02_clean.py`, `src/harmonise.py` (names),
`src/01b_validation_report.py` (query precision), `src/landscape.py` (Steps 1-2 and PEST);
settings in `config/sector.yaml`; tests in `tests/test_pipeline.py`, `tests/test_harmonise.py`,
`tests/test_landscape.py`, `tests/test_step2_rules.py`, `tests/test_data_rules.py`.
Figures quoted below come from the PATSTAT PROD run (`outputs/`, the logs in `outputs/logs/`, and
`outputs/results_summary.md`, which collects the numbers of every step).

## 1. The sector query (Step 0)

- **Definition.** A DOCDB family is in the sector when one of its applications carries CPC B60L 53 (charging of
  electric vehicles) or B60L 55/00 (vehicle-to-grid), OR its title/abstract contains one of the keywords in
  `config/sector.yaml`. Only patents of invention (`ipr_type = PI`) are counted:
  utility models usually get a limited examination and a shorter protection (often 6 to 15 years), so they would
  blur the grant-based indicators. `sector_size.csv` reports the 5,770 families that have only utility models and
  are therefore left out.
- **Exclusion rule.** Ships (B63) and aircraft/drones (B64) are other vehicle types, outside the client's scope:
  their families are always left out, even when classified in B60L 53 (mostly drone charging pads and electric
  aircraft; kept in, they would bring electric-aircraft makers into the Step 2 screen). Wind turbines (F03D) are
  left out only when the family was found by the keywords alone: a B60L 53 charging station with a wind-driven
  generator is still car charging. In all, 2,780 of the 89,109 matched families are left out (86,329 kept).
- **Blocks.** `sector_size.csv` counts the CPC block, the keyword block, the families found by keywords only
  (after the exclusion) and the utility-model-only families, so the weight of each part of the query is visible.

## 2. Validation of the query

`python src/01_extract.py --validation-sample 100` draws a random sample of sector families with title, abstract,
CPC codes and whether each was found by the CPC codes, the keywords or both. Two team members label each family
(1 = EV charging, 0 = not) independently and settle the disagreements. `python src/01b_validation_report.py <file>`
then reports the precision of the whole query and of each block with a 95% Wilson interval (it stays inside 0-1
with small samples). The keyword-only block is the one at risk: if its precision is low, the keyword list or the
exclusion rule is tightened and the pipeline rerun.

## 3. Applicants (Step 0)

- **Inventors recorded as applicants.** Before the America Invents Act (US applications filed before
  16 Sept 2012) the inventors were the applicants of US filings, so PATSTAT lists them next to the company. In
  2007-2011 about 60% of the sector's applicant rows were individuals, against about 12% from 2013. Counted as
  applicants they inflate entry, exit and the number of active players and dilute concentration. To keep
  "applicants that are not also inventors", `drop_inventor_applicants` leaves out an
  applicant with an inventor sequence number when the family has another applicant; an individual who files
  alone is kept (`applicants.drop_inventor_applicants: true`). `02_clean.py` prints how many rows were dropped.
- **Names** are harmonised as described in `docs/HARMONISATION_CHECK.md`; `applicant_info.csv` adds each
  applicant's country and PATSTAT coverage, and `applicants_top30.csv` shows them.

## 4. Applicant countries (Step 1)

43.6% of the sector families have no applicant country in PATSTAT, mostly Chinese filings. Shares computed on
the known countries alone therefore understate China. Each family without a known country takes the country of
its **office of first filing** (earliest filing date; a national filing wins a same-day tie with WO). After a
regional first filing (EP, WO, EA, AP, OA, GC) it stays "unknown". Every family still sums to one: whether a family has
a known applicant country is checked over all years, so a family of the incomplete years 2023-2025 with a known country
is not imputed a second time (figure 07 shows those years shaded).
Outputs: `country_shares_imputed.csv` (with the source of each count: applicant country or first filing office),
figure 07 redrawn with the imputed countries, and figure 08 plus `first_filing_office_by_year.csv` showing where
the sector's inventions are first filed. Limit: a foreign firm filing first in China is counted as Chinese.

## 4b. Technology mix (Step 1)

The CPC subclass mix (`cpc_subclass_shares.csv`, figure 04) counts the technical codes only: the Y section (Y02, Y04:
climate and smart-grid tagging schemes added on top of the technical codes) and indexing codes (main group 2000 and
above, e.g. B60Y, B60L 2200) are left out, as in Steps 4 and 6. Each family is split equally over its subclasses.

## 5. Competitive landscape (Step 2)

- **Subfields** are labelled with their official CPC titles; the growth chart annotates the 8 largest subfields
  and the 5 fastest-growing ones.
- **Specialisation** (RTA) is drawn with a diverging scale centred on 1, so "more than the sector" and "less than
  the sector" read at a glance.
- **Growth** in the overview figure is measured from 2010 (`growth_base_years`; the 2000 base is too small).
- **Who files, who does not.** Patents are one appropriation tool among several: surveys of manufacturers find
  that secrecy and lead time are often rated as more effective than patents (Cohen, Nelson & Walsh 2000; Arundel
  2001). Some visible players of the charging business file little: Tesla and ChargePoint each have 9 families in
  2018-2022. The patent landscape is therefore a map of technical invention, not of market share; the deck says so
  where firms are compared.
- **Firms to score.** Two lists, one per axis of the quadrant (config/sector.yaml, step2): the `screen_top_n`
  companies with the most families in the Step 3 window, and the `screen_top_n` with the largest gain in sector share
  that are specialised in a growing subfield. The firms that Steps 3-6 score as one (Kia inside Hyundai Motor Group,
  `fold_into` in config/present_score.yaml) are folded before the lists are drawn, so a folded firm takes no place
  of its own; Toyota is added as the benchmark (`q4_player_screening.csv`, `q4_screening_sensitivity.csv`).
- **Countries of applicants.** The country column of the Step 2 tables is each name's most frequent known applicant
  country. Geely shows SE because Volvo Cars, majority-owned by Geely, is folded into it by the ownership rule of
  Step 0.
- **Universities and public research** hold about 8% of the families (fractional count; universities alone 6.7%);
  KAIST is the largest (174 fractional families).

## References

- Cohen, W. M., Nelson, R. R., Walsh, J. P. (2000). Protecting their intellectual assets: appropriability
  conditions and why U.S. manufacturing firms patent (or not). NBER Working Paper 7552.
- Arundel, A. (2001). The relative effectiveness of patents and secrecy for appropriation. Research Policy 30(4),
  611-624.
- EPO, PATSTAT Data Catalog (TLS207_PERS_APPLN: applt_seq_nr, invt_seq_nr).
