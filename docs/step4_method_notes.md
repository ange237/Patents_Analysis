# Step 4 · Future score: method notes (for the technical appendix)

Team 09 · EV charging systems · client: Toyota. Code: `src/05_future_score.py`, `src/future_indicators.py`,
settings in `config/future_score.yaml`, tests in `tests/test_future_score.py`.

## 0. Results, where to find them, and reproducibility

The numbers of the last run are in `outputs/results_summary.md` (section "Step 4"), written from the outputs by
`src/08_results_summary.py`: the signal set kept on the validation years, the method chosen, the test-year metrics
against the baselines (overall, inside each first office, and the timing check), the firm scores with their 90% sampling band,
the firm-level check of the ways of adding up, the fairness check and the share of each firm's newest families in
Toyota's gap. The model learns on the whole sector, so the family-level metrics do not depend on which firms are
scored. Every number of this step is written by `python src/05_future_score.py score` (and `fairness`) into
`outputs/step4/`; the printed report (`outputs/logs/05_score.log`) repeats them in plain words.

| Question | File |
|---|---|
| Which signal set did the validation years keep (with or without the applicant's track record)? | `signal_set_choice.csv` (the other set's validation table: `validation_metrics_<set>.csv`) |
| Which method was chosen, on 2013-2015? | `validation_metrics.csv`, `score_manifest.json` |
| How good is it on 2016-2020, against the baselines? | `backtest_metrics.csv`, `02_backtest_precision_recall.png` |
| Does the timing of the training labels matter? | `backtest_metrics.csv`, kind `check` (section 5) |
| Does it work inside each patent office, and better than the best baseline there? | `metrics_by_first_office.csv` |
| Which signals matter? | `model_signal_importance.csv`, `signal_weights.csv`, `03_signal_weights.png` |
| Are the newest families different from the past? | `drift_check.csv` |
| The firm scores, with their 90% sampling band | `future_score.csv`, `04_future_score.png` |
| Firm-level check of the ways of adding up | `aggregation_choice.csv`, `firm_backtest_correlations.csv`, `firm_check_subsets.csv` |
| Fairness (same-year rule instead of year and office) | `fairness/` |
| Toyota's gap and each firm's share in it (the Step 6 rule) | `client_gaps.csv`, `client_specialisation.csv`, `06_toyota_gaps.png` |

**Reproducibility.** PATSTAT returns rows in no fixed order, and tree models depend on row order and on
differences in the 16th decimal (sums done in another order). The families are therefore sorted by id and the
model inputs rounded to 10 decimals: a shuffled extract gives identical scores (`tests/test_future_score.py`,
end-to-end test). The 90% sampling band (section 6) is the one exception: it resamples each firm's newest
families in the order in which they come from the extract, so a new extraction can move its limits by a few tenths
of a point; the scores, ranks and groups do not change.

## 1. The question
Step 3 measured how strong each firm is today (ability to execute). Step 4 asks how promising its **newest**
filings are (completeness of vision). For recent filings, the usual value signals (citations, grants) do not
exist yet, so we use signals that are known **on the day a family is first published**, and we check on past
years that those signals really announced success.

## 2. Unit, firms, years
- Unit: the DOCDB patent family (patent perspective). Firm scores come at the end (section 6).
- Firms: the firms of the Step 2 screen plus Toyota, Kia scored with Hyundai Motor as in Step 3
  (`outputs/step3/present_score.csv`), same harmonised names as Step 0. Toyota is scored and shown as a reference
  (marked as the client), never as a target. The firm-level checks (sections 6 and 6b) use a wider pool: the Step 2
  lists cut at 15 per list (`validation_pool_top_n` in `config/future_score.yaml`).
- Years, by priority year (split by **time**, never at random):

| Group | Years | Use |
|---|---|---|
| history | 2000-2007 | only to know which technology combinations and subfields already existed |
| train | 2008-2015 | models learn; recipe weights are learned |
| validation (last train years) | 2013-2015 | methods learned on 2008-2012 are compared here: the model is **chosen** here |
| test | 2016-2020 | the chosen method, the others and the baselines are measured once, on families never seen; 2020 is the last year whose 3-year window is complete |
| newest | 2021-2022 | the filings we score: the last two complete years, whose outcome is not known yet (the kickoff asks to score "the last 1-2 years of published applications"); 2022 = last complete year of our PATSTAT edition |

## 3. What a "winner" is (the target)
Forward citations from other families within **3 years of the priority year** (citing families first published in
the calendar years t to t+3), the citing family dated by its
first publication (TLS228 + TLS201), self-citations dropped. A family is a winner if it is **strictly above the
80th percentile of its comparison group** and has at least one citation.

The window starts at the priority date, and a family is usually first published about 18 months later, so the
citations really come from the first 1.5-2 years after publication. This is shorter than the Step 3 influence
window (3 years from first publication): a short, early signal of impact, which keeps the test years testable.
Citations are complete up to 2023 (Step 3 check), so every train and test year, up to 2020, has a complete window.

**Comparison group (official): same priority year AND same first patent office** (office of the family's earliest
application; CN, US, JP, KR, DE, EP, WO kept apart, the rest grouped as "other"). The usual rule compares within the
same year only. With the same-year rule, US-first families are winners far more often than German- or Korean-first
ones (`fairness/winners_by_first_office.csv`): offices differ in citing habits (e.g. US applicants must disclose
known prior art). A model would then learn "file in the US first" instead of quality, and the firm score would reward
filing strategy. Comparing within year and office removes this (about one family in five is a winner in every
office, by construction). This choice is about a fair target, not about which method scores better; the same-year
rule is kept as the robustness check (section 6b).

**Why citations for this client.** The target is a theory of value for the client. Toyota wants technology to close a gap and a partner whose inventions others build on, so the value that
matters is technological impact, measured by forward citations. Transfers, licences or stock reactions would answer
other questions (buying assets, investing in listed firms) and are not observable in PATSTAT for most candidates.

## 4. The signals (all known at first publication)
| Signal | How | Source |
|---|---|---|
| inventors, co-applicants, academic applicant | counted per application; the largest application of the family at first publication (the same person has a different id at each office, so we do not add them up) | TLS207, TLS206 (psn_sector contains UNIVERSITY or GOV NON-PROFIT) |
| countries at first publication, PCT filing | offices where the family was filed **by the day it was first published** (WO not counted as a country); WO filed by then. An application must also be **published within 183 days** of the family's first publication (`max_publication_lag_days`): see below | TLS201 dates |
| prior patents cited, scientific/non-patent documents cited | distinct references in the search reports of the family's **EP and WO** applications, keeping only the references printed in a publication dated **on or before the family's first publication** (each citing publication is dated, TLS211 `publn_date`; a search report published later, e.g. an EP A3, is left out); examination (EXA) and opposition (OPP) citations dropped. The references printed on US, CN, JP or KR grants appear only at grant (granted US applications carry many more references than the others), so using them would bring the later grant into a signal that must be known at publication. Families without such a reference get 0 | TLS211, TLS212 |
| originality | 1 - Σ s², s = share of CPC subclasses of the cited patents above (each cited patent split equally over its subclasses); missing with fewer than 2 cited patents (read as 0 by the models) | TLS212 → TLS211 → TLS224 |
| new technology combination; ... of distant fields | the family carries a pair of CPC main groups never seen together in the sector before its priority year; "distant" = different CPC sections. Indexing codes (main group ≥ 2000) excluded. CPC codes of the applications **filed by the family's first publication** only | TLS224 |
| technologies covered | distinct CPC main groups and subclasses of the applications filed by first publication; indexing codes and the Y section (Y02/Y04 climate and smart-grid tags, added on top of the technical codes) excluded | TLS224 |
| in fast-growing subfields (**added for EV charging**) | share of the family's Step 2 subfields (CPC codes under B60L53/ and B60L55/) that, in the 3 years **before** its priority year, grew faster than the whole sector compared with the 3 years before those (≥ 10 families in the earlier period, the Step 2 rule) | TLS224 |
| in a young subfield (**added**) | one of its subfields first appeared in the sector at most 3 years before | TLS224 |

The last two capture early filing in hot subfields and reuse the Step 2 subfield definition, but
use only past years for each family, so there is no leakage. Text novelty with a language model
was not used: on TIP's CPU it would take hours for our ~54,000 families.

Departure from an EP-only design: our sector is mostly filed outside Europe
(China first), so we use all offices, restricted to applications filed by the family's first publication. The
people counts take the largest application instead of adding ids across offices.

**Departure from notebook 50 (section 4.2): national phase entries.** The tutorial keeps the applications whose
filing date (`appln_filing_date`) is on or before the family's first publication. In PATSTAT a PCT national or
regional phase entry (and a divisional) carries the filing date of its parent, so an entry made at 30 months looks
"filed by first publication" and the later decision to enter more countries leaks into `family_size_pub`, the
strongest signal. In our extract the applications that share the PCT filing date are almost all published more than a
year after the family's first publication, while the applications really filed by then are published with it or
within a few weeks. We therefore also require each application to be published within 183 days of the family's
first publication (`max_publication_lag_days` in `config/future_score.yaml`; test in `tests/test_future_score.py`).
The rule leaves out 25,101 applications: 8,155 of the 54,274 families (15%; 7,595 of them PCT families) lose
offices, and the mean countries at first publication falls from 1.67 to 1.26. It applies to every signal read from
the applications at publication (offices, people, CPC codes, references).

## 4b. The applicant's track record (candidate signals, tested on the validation years)
A family that has just been published has no citations yet, but its **applicant** has a past. For a family with
priority year t, its lead applicant is the applicant (harmonised name, Step 0) with the most sector families in
t-5 .. t-1 (ties: alphabetical order). Using only those earlier families and only the citations published up to
t-1 (no leakage: all of it is public before the family is even filed):

| Signal | How |
|---|---|
| applicant's past citation rank (`applicant_track_record`) | each earlier family's citation percentile within its own priority year (mid-rank: 0.5 = like the typical family of its year; an age-normalised citation rank), averaged over the applicant's families of t-5 .. t-1; 0.5 when the applicant has no earlier family |
| applicant's filing growth (`applicant_momentum`) | log((families in t-3 .. t-1 + 1) / (families in t-6 .. t-4 + 1)) |
| applicant's experience (`applicant_prior_families`) | log(1 + families in t-5 .. t-1) |

These are a **candidate set**. On the validation years 2013-2015 the four models and the recipe are compared
twice, with the 14 signals of section 4 and with the 17 signals; the applicant signals are kept only if they raise
the best validation average precision by at least `min_gain` = 0.005 (`config/future_score.yaml`), so that a
simpler score is kept when they do not clearly help. The test years are not used for this choice.
The applicant's past citation rank alone is also reported as a baseline in the validation and test tables.
The decision of the run is in `signal_set_choice.csv`. Why it matters for the quadrant: a firm-level citation record
is close to the present score's influence indicator, so part of the vision axis can be a track record; the Spearman
correlation of the two axes (`outputs/step5/quadrant_manifest.json`) shows whether they stay distinct.

## 5. Two ways to score, tested on the past
1. **Recipe**: each signal divided by its average (1 = average family), then a weighted sum.
   Weights are **learned from the past**: the mean absolute SHAP value of each signal in a logistic regression.
   For a linear model SHAP is exact: SHAP = coefficient × (standardised value - its mean)
   (Lundberg & Lee, 2017). Signals whose coefficient is negative (more of it = less chance to win) get weight 0,
   because a recipe adds up good signs. Weights for the backtest come from 2008-2015 only.
2. **Models**: logistic regression, SVM (RBF, calibrated, learns on at most 15,000 random
   families for speed), random forest, boosted trees (scikit-learn's histogram gradient boosting,
   `HistGradientBoostingClassifier`; no other library, so the scores do not depend on what else is installed). Rare
   winners: class weights "balanced". With balanced class weights the models' outputs are **ranking scores, not
   calibrated probabilities** (their average is well above the share of winners): they order families well, and the
   firm score uses them only relative to the average firm (section 6).

**Metric chosen first**: average precision, because winners are rare (about 1 in 5 or fewer);
accuracy would reward "always no". Also reported: ROC AUC, lift over a random pick, precision and recall in the
top 10%. **Baselines**: countries at first publication alone, originality alone, the applicant's past citation
rank alone, the winner rate of the family's first office in the training years, random ranking.

**Choosing, then testing.** The methods first learn on 2008-2012 and are compared on the **validation years
2013-2015**: the signal set (section 4b), the best model, and model or recipe are chosen there (`choose_signals:
auto`, `choose: auto`). They then learn on all train years 2008-2015 and are measured **once** on 2016-2020.
Nothing is chosen on the test years. The chosen method is finally refit on 2008-2020 and applied to 2021-2022.

**Timing check.** This is a retrospective comparison of cohorts: the labels of the last train years (citations up to
t + 3) mature after the first test families are published, exactly as the final model learns on labels that
mature after the first 2021 families are published. As a check, the chosen model is also trained only on the years
whose labels were complete before the test years began (2008-2012) and measured on the same test years (row of
kind `check` in `backtest_metrics.csv`): if its average precision is close to the official one, the timing of the
training labels does not drive the result.

**Office check:** the test is also run inside each first office (`metrics_by_first_office.csv`), next to the best
baseline measured inside the same office (countries at first publication). It shows whether the method does more
than tell offices apart, and in which offices it does not beat the simplest signal; read the per-office numbers with
the number of families of each office.

## 6. From families to firms
Full counting (a co-owned family counts for each owner). A firm with no newest family gets 0; firms with fewer
than 3 are flagged. Scale: 100 = average of the scored firms (the candidates and Toyota). The future score is a
**relative** score (the mean model score of the firm's newest families divided by the average firm's), not a
probability.

**Aggregation: the mean model score of the firm's newest families, declared before testing.** The aggregation
is chosen to fit the client. Toyota looks for partners or
targets whose new inventions are good on average; the present score already rewards size (volume), so the future
score must not reward it a second time. `top3` and `max` favour large portfolios (a firm with several hundred
families has many more chances to own 3 strong ones than a firm with fifty) and `sum` is pure size.

The other aggregations are kept next to it (`rank_if_...` in `future_score.csv`), and a firm-level check on the
test years is reported, without choosing on it (`aggregation_choice.csv`): with the methods trained on 2008-2015
only, each aggregation is computed on each firm's test-year families (firms with at least 5) and compared
(Spearman) with the **share of those families that really became winners**, next to its correlation with the
number of families. The check runs on the Step 2 lists cut at 15 per list, not only on the scored firms: a Spearman
correlation on about ten firms is mostly noise (`firm_check_subsets.csv` gives its spread on random sets of as many
firms as we score), and the check tests the method (how predicted families add up to a firm), not the shortlist.

**Uncertainty:** `future_score_p05` and `future_score_p95` give a 90% sampling band from 1,000 resamplings of each
firm's newest families (the average of the firms kept fixed). A wide band means a score resting on few families. The
band covers only which families happen to be there: it does not include the uncertainty of the model (average
precision 0.25 on the test years against 0.17 for a random ranking, ROC AUC 0.62) or the correlation between the
families of one firm. **Firm-level agreement with real success is weak** (Spearman 0.07 on 28 firms, between -0.40
and 0.46 on random sets of 12 firms: `firm_check_subsets.csv`): the model ranks families better than the baselines,
but the mean of a firm's families says little about which firms will have the larger share of winners. Small gaps
between firms are not significant: read the future score as a position relative to the lines of the quadrant, not as
a ranking to the decimal, and the groups of the firms near the future line (stability in Step 5) with care.

## 6b. Fairness check: patent offices (`python src/05_future_score.py fairness`)
Reruns the chosen method (same model, same aggregation) with the OTHER winner rule and compares the two firm
rankings: winner share by first office under both rules, each firm's mix of first offices, the backtest with the
alternative rule, the Spearman correlation between the rankings, and the firms that change quadrant group
(`fairness/fairness_manifest.json`). The firm-level check with the alternative rule uses the same pool as section 6.
Outputs: outputs/step4/fairness/.

## 7. Toyota's gap (input for Steps 5 and 6)
One rule for Steps 4, 5 and 6 (`strategy.client_gap_areas`): the 43 CPC subgroups of the sector are grouped into the
11 technology areas of `config/recommendation.yaml`; an area is **Toyota's gap** when Toyota is thin there
(specialisation, RTA, below 1 in 2018-2022) and the area grows faster than the sector (2013-2017 to 2018-2022). For
each firm, `client_gaps.csv` gives its newest families with an area, how many fall in the gap and their share
(`share_in_client_gap`: distinct families, the "fit" of Step 6), their quality (mean model score, 100 = average
newest family of the scored firms) and, as a description, the cosine overlap of its newest subgroup profile with
Toyota's (`overlap_with_client`). Step 5 uses `share_in_client_gap` for its co-development rule.
`client_specialisation.csv` and `06_toyota_gaps.png` give Toyota's specialisation and the growth of every area.

## 8. Limits
- Citations within 3 years of the priority year are an early proxy of technological impact, not of money.
- "New combination" means new **in this sector**; a pair common elsewhere can look new here (Verhoeven, Bakker & Veugelers,
  2016, compute first years on all of PATSTAT, which would need one more extraction).
- CPC codes are today's (PATSTAT keeps only the current classification): a family reclassified after its first
  publication carries codes that were not printed then. We keep only the codes of the applications filed by first
  publication, so codes added by later family members do not count, but the reclassification itself remains a small
  accepted leak.
- Non-patent references are free text (books, standards, articles): a rough proxy of closeness to science.
- Offices differ in citing habits: handled by comparing within the same first office (section 3); the signals
  themselves (countries, prior art cited) still differ by office. The signals are those of the family, not of the firm's strategy.
- "In a young subfield" carries almost no information in this sector: B60L 53 was created in 2019 and every older
  family was reclassified into it, so all its subgroups look old; the signal is almost always 0 (`drift_check.csv`)
  and its importance about 0 (`model_signal_importance.csv`). It is kept so that the signal set stays the one
  declared before testing.
- "University or public lab" = psn_sector contains UNIVERSITY or GOV NON-PROFIT. In PATSTAT the
  value COMPANY GOV NON-PROFIT also marks state-owned companies, so part of the state grids' newest families count
  as "academic". The signal's importance is about 0, but the label overstates academic links for state-owned firms.
- Team size and co-applicants are not normalised by year: inventors per family rise over time (`drift_check.csv`).
  Firm scores are relative to the average firm, so a shift common to all firms cancels out, but firms with larger
  teams gain a little.
- Firms with few newest families: their average rests on few cases (flagged with *, and visible in the width of
  the 90% band).
- The applicant signals use the harmonised names of Step 0: a firm filing under a name that was not merged looks
  like a newcomer (neutral track record). Its earlier families are those in this sector only.
- Citations are dated by the first publication of the CITING family, not by the publication that carries the
  citation. A US family first published in t-2 may list its references only on its grant in t+1, so the
  "applicant's past citation rank" of a family of year t can include a few citations that were not public yet in t
  (a small look-ahead). Dating each citation by its own publication needs the publication date of the citing
  document in TLS212/TLS211 for every citing family of the sector, one more extraction.
- "Co-applicants" counts every applicant of the application, including the inventors that US filings before
  16 Sept 2012 list as applicants (Step 0 leaves them out of the applicant names, but this signal is counted in the
  database), so it falls after 2012 (`drift_check.csv`). Its weight in the model is small
  (`model_signal_importance.csv`).

## References
Fleming (2001); Hall, Jaffe & Trajtenberg (2001); Lundberg & Lee (2017); Trajtenberg, Henderson &
Jaffe (1997); Verhoeven, Bakker & Veugelers (2016).
