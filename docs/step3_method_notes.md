# Step 3 · Present score: method notes (for the technical appendix)

Team 09 · EV charging systems · client: Toyota.
Code: `src/04_present_score.py` (queries and run), `src/present_indicators.py` (calculations),
settings in `config/present_score.yaml`, tests in `tests/test_present_score.py`.
Section 4 lists every place where we depart from the basic version of the method.

## 0. Results and where to find them

The numbers of the last run are in `outputs/results_summary.md` (section "Step 3"), written from the outputs by
`src/08_results_summary.py`: the ranking with the four indicators, the families of each firm in the window, influence
without self-citations, the EP-only success, the rank among all companies, and the Spearman correlation of every
robustness check. The detailed tables are `outputs/step3/present_score.csv`, `robustness_ranks.csv`,
`robustness_correlations.csv` and `score_manifest.json` (firms always in the top 5 under every weighting).

How to read them:

- The firms are exactly those of the Step 2 screen (two lists of `screen_top_n` firms, Kia folded into Hyundai Motor
  before the lists are drawn, section 4.7), plus Toyota. Every screened firm with at least 10 families in the window
  is scored; one below the minimum would be listed in `score_manifest.json` (`not_scored_too_few_families`).
- RRF works on positions, so the scores depend on which firms are ranked (the RRF constant c is the number of firms
  ranked): read the present score as a ranking within this set of firms, not as an absolute measure. The ranking
  among all companies with at least 10 families in the window is the check (section 4.5).

**The client stays in the ranking (a choice we keep).** Toyota is scored as a benchmark and ranked with the
candidates, so it takes a position on each indicator. The candidates ranked without it are a robustness check
("client left out of the ranking" in `robustness_correlations.csv`), and one of the versions used for the stability
of each group in Step 5: firms close to the present-score median may change group under it.

**How many firms.** The two Step 2 lists of `screen_top_n` = 6 give 11 candidates plus Toyota. The course suggests
8-10 scored firms; we keep 6 because the second firm that fills Toyota's gap in Step 6 (CATL) enters the screen only
at 6, so the alternative to the pick is a scored, quadrant-placed firm. `q4_screening_sensitivity.csv` shows who is
scored with lists of 5 (nine candidates plus Toyota), 10 and 15; the whole pipeline reruns with another
`screen_top_n`.

## 1. The question

Which of the firms screened in Step 2 hold the most valuable EV charging patents **today**?
"Present" means: judged on what has already happened to their patents (citations received,
examiners' decisions, countries where they are protected). Like the Clarivate *Top 100 Global
Innovators*, we use four dimensions, here measured inside one sector.

## 2. Data and design decisions

| Decision | Our choice | Why |
|---|---|---|
| Unit | DOCDB family = one invention | Same as Steps 0–2; an invention filed in many countries counts once |
| Firms | Exactly the firms of the Step 2 screen (`outputs/step2/q4_player_screening.csv`), same harmonised names. The rule is fixed before any score (config/sector.yaml, step2): the `screen_top_n` companies with the most families in this window and the `screen_top_n` with the largest gain in sector share that are specialised in a growing subfield (the emerging players). Firms scored as one (Kia inside Hyundai Motor Group) are folded before the lists are drawn, and a firm on both lists is scored once. No firm is added or removed by hand | Step 2 selects, Step 3 scores. One list per axis of the quadrant, so the firms are relevant either for what they hold today or for where they are going. Toyota is the client: scored as a benchmark, never a target, and takes no place on either list |
| Minimum portfolio | **At least 10 families in the window** to be scored | With fewer, one citation or one refusal changes a rate completely. Firms below keep their future score and are shown beside the quadrant |
| Ownership | Full counting: a family filed by two firms counts for both | Each owner holds the whole invention |
| Window | One window of priority years for all firms and all indicators: **2012–2019** (number of families: `score_manifest.json`) | See section 2.1 |
| Citation data | Citations counted up to **2023**, the last complete year of this PATSTAT edition | The citing families per first-publication year (printed by the extract, `outputs/logs/04_extract.log`) are stable up to 2023 and drop in 2024 and 2025, which are still filling up |

### 2.1 Choosing the window (chart `01_window_check.png`, table `window_check.csv`)

The strict rule ends the window before the share of granted families starts to fall. In EV charging
that share is flat at about 63–70% from 2008 to 2015 and falls from 2016, so the strict rule
gives 2008–2015. Two facts made us end in 2019 instead:

1. **The strict window would leave most emerging firms with almost nothing to score.** With 2008–2015,
   many emerging candidates (Huawei, Aulton and CATL among them) would have fewer than 10 families:
   most of them file regularly in the sector only from 2016. These risers are the likeliest
   targets for the client, so a present score without them would not answer the client's question.
2. **The 2016–2017 dip is only partly a matter of age.** A 2017 family is nine years old, yet
   fewer than half have a grant, while the EP-only grant share is still about two thirds in 2016 (`window_check.csv`). The
   sector's families more than tripled from 2015 to 2017, most likely through filings at offices with lower grant
   rates: a change of who files, not only missing data.

To keep young families comparable with old ones we apply a normalisation
to every time-sensitive indicator: **each family is compared only with the families of the
same priority year** (for influence, also of the same office of first filing: section 4.3), for influence *and* for success, and citations are counted over
**3 years** from first publication. With citations up to 2023, a 3-year window is complete for
families first published by 2020: almost all the 2012–2018 families and about two thirds of the 2019
families (`window_check.csv`); the others are left out of the influence average, not counted as zero. The strict
version (5-year citations, raw grant shares) is reported as a robustness check.
Firms whose families are mostly recent (CATL from 2016) rest on few years: their present score
is read with care, and their real test is the future score (Step 4).

## 3. The four indicators

| Dimension | Formula (per firm) | Reads as | Source |
|---|---|---|---|
| **Volume** | firm's families in the window ÷ all sector families in the window | weight in the sector | Ernst (1998) |
| **Influence** | mean over the firm's families of: citing families within 3 years of first publication ÷ mean of the sector families with the same priority year and the same office of first filing | 1 = cited like the average family of the same year and office | Hall, Jaffe & Trajtenberg (2001, 2005) |
| **Success** | mean over the firm's families of: share of the family's national **offices** that granted it (an office with several applications of the family counts once, granted if any of them is) ÷ the same share averaged over the sector families of the same priority year | 1 = granted like the average family of the same year | Guellec & van Pottelsberghe (2000) |
| **Globalization** | mean number of distinct offices per family (EP counts as one office) | breadth of market protection | Harhoff, Scherer & Vopel (2003) |

Cleaning rules: self-citations of a family by itself are dropped; PCT requests (`WO`) and
translations of granted EP patents (kind `T`) are not national applications, so they count for
neither success nor globalization.

## 4. Where we depart from the basic version, and why

1. **Success across offices, not EP only.** The basic success rate counts EP applications
   only (one examiner for all firms). In EV charging many screened firms (State Grid, China Southern Power Grid,
   Aulton) file mostly in China and have few or no EP applications, so an EP-only rate would be
   missing or rest on a handful of cases. We use the share of offices that granted
   each invention and report the EP-only rate as a check (`success_ep_only`, blank below 5 EP applications).
   The raw share (`success_raw_share`) is also reported.

   **German applications in families with an EP application are not counted.** Until 2023 German law did not let
   a German patent and a European patent for the same invention both stay in force in Germany, so German
   applicants routinely let the DE filing lapse once the EP application covers Germany; counting it as a refusal
   would penalise German firms.

   **A low success for Mercedes-Benz is not a bug, but it is not a quality signal either.** Almost all its families in the window are German-only,
   and very few of its German applications are granted: German law lets an applicant wait up to seven years before
   asking for examination, and an application never examined lapses. Its EP applications, which are examined, are
   granted at a rate comparable to the other firms' (`success_ep_only`). In the deck: Mercedes files widely in Germany but takes few of those
   filings to grant. One caveat: for German applications filed in 2019 and later the seven years have not run out in
   this PATSTAT edition, so part of them are pending, not lapsed. Comparing each family with the families of the
   same priority year softens this, but a firm that files mostly German-only applications stays at a disadvantage
   on success for its most recent years. Check: success compared within the same priority year AND office of first
   filing (`success_same_year_and_office` in `present_score.csv`; "success: same priority year and office" in
   `robustness_correlations.csv`). That check does not remove the effect for Mercedes-Benz (its success stays close to
   zero within year and office, while its EP-only success is in line with the other firms'): its success reflects how a firm's
   filing strategy meets the German examination rules, more than the quality of its inventions, so its last place on
   the present score is partly an artefact of this indicator and is read with care.
2. **Shorter citation window and success relative to the year** (section 2.1).
3. **Influence normalised by priority year and office of first filing.** Citations are best compared
   within field and year. All our families belong to one sector defined by
   B60L 53 / B60L 55 and charging keywords, so the field is fixed by the sample. What still
   differs a lot is the office: US-first families are cited far more within three years than German-, Korean- or
   Chinese-first ones (median 3-year citations by first office in `outputs/step4/fairness/winners_by_first_office.csv`),
   a habit of the offices and of their applicants, not of quality. Each family is
   therefore compared with the families of the same priority year and the same office of first filing (CN, US, JP,
   KR, DE, EP, WO, other), the same cohort as the Step 4 target. The office comes from the Step 4 extract, so
   `05_future_score.py extract` runs before `04_present_score.py score`. Two checks: the same-year-only version and
   a 5-year CPC subclass × year version (`robustness_correlations.csv`).

4. **Small portfolios are pulled toward the sector average.** Above the minimum of 10 families, a firm with
   a few dozen families can still lead an indicator because of one well-cited family. For influence, success
   and globalization we use (n × firm average + k × sector average) / (n + k), with n the firm's families with
   a value and k = 10: a firm with 10 families counts half its own value and half the average, a firm with
   hundreds keeps its own value (the credibility, or empirical-Bayes, idea). The
   ranking without it is a robustness check.
5. **The reference pool (check).** RRF positions depend on which firms are ranked. As a check, the same score is
   computed among all companies with at least 10 families in the window (`rank_among_all_companies`; their number
   is in `score_manifest.json`), and the order of our firms in that larger pool is compared with ours.
6. **Firm self-citations (check).** Citations from a firm's own later families say more about the firm than about
   the field. `self_citation_share` gives the share of each firm's 3-year citations that
   come from its own families, and `influence_without_self_citations` recomputes influence without them (each family
   still divided by its cohort mean with all citations, so the two are comparable). Aulton is the clearest case among
   the scored firms (about a third of its citations are its own). The ranking without self-citations is a robustness
   check. Only sector families can be attributed to a firm, so this is a lower bound.
7. **Kia scored with Hyundai Motor** (`fold_into` in `config/present_score.yaml`). Kia co-owns 99.8% of its sector
   families with Hyundai Motor: scored apart, the same portfolio would appear twice on the quadrant. The two are
   scored as Hyundai Motor Group; a family owned by both counts once. The fold is applied already in the Step 2
   screen, so Kia takes no place of its own on the lists (Step 3 stops if the screen folded other firms).

## 5. From four indicators to one score

**Method: Reciprocal Rank Fusion (RRF) of the positions** (Cormack, Clarke &
Büttcher, 2009). On each indicator the firms are ranked (1 = best); each position gives
(c + 1)/(c + position) points with c = number of firms; points are weighted and summed.
100 = first on every indicator.

*Why ranks and not the ratio to the mean:* the screened firms differ hugely in size (in the window Volkswagen
has 829 families, CATL 17). With the ratio to the mean, volume
would decide the ranking almost alone; ranks are the safer choice when one indicator is
this skewed. The ratio-to-mean ranking is reported as a robustness check.

**Weights: influence 30%, globalization 30%, volume 20%, success 20%.**

- *Influence 30%.* EV charging hardware is built on shared standards for connectors and
  car–charger communication. A design is visible once sold and cannot be kept secret
  (Step 1, patents vs secrecy), so the patents that later inventions must build on are the ones
  that give bargaining power. This is the dimension a buyer or partner pays for.
- *Globalization 30%.* Toyota sells cars worldwide; a target or partner whose charging
  technology is protected only in one country is worth much less to it. Filing in many offices
  is costly, so firms do it only for inventions they expect to be valuable.
- *Volume 20%.* Size matters (a larger portfolio is more to acquire or license), but large
  carmakers and grid operators file many incremental patents; counting them should not
  dominate quality.
- *Success 20%.* Grants confirm novelty and inventive step, but grant practices differ across
  offices (China, Europe, US), so we give it less weight than influence and globalization.

## 6. Robustness

The same ranking is recomputed with: equal weights, "size first", "impact first", each
indicator left out in turn, the ratio-to-mean method, the strict version (5-year citations, raw grant
shares), influence within CPC subclass x year, influence within the priority year only,
influence without firm self-citations, success compared within the same priority year and office of first filing
(section 4.1: German applications whose examination is deferred count less against their owner), the candidates
ranked without the client (section 0), the ranking without the small-portfolio adjustment and the ranking among
all companies with at least 10 families (section 4.5). `robustness_correlations.csv`
gives the Spearman correlation with our ranking (above about 0.8: the result does not depend
much on our assumptions). Firms that stay in the top 5 under every weighting are listed in
`score_manifest.json` and are the safest candidates for Steps 5–6.

## 7. Limits

- Citations, grants and filings are proxies for value, not financial valuations.
- Recent inventions (after the window) are not in the present score: that is the job of the
  future score (Step 4).
- Firm identities follow the Step 0 name rules (majority ownership): Toyota and Denso stay separate, and joint
  ventures stay separate from their parents. Kia is the exception, scored with Hyundai Motor (section 4.7).
- Chinese filings may lack applicant countries in PATSTAT; this does not affect the score,
  which uses names, not countries.

## References

Clarivate (2017). *Top 100 Global Innovators*. · Cormack, G. V., Clarke, C. L. A., & Büttcher, S.
(2009). Reciprocal rank fusion outperforms Condorcet and individual rank learning methods.
*SIGIR '09*, 758–759. · Ernst, H. (1998). Patent portfolios for strategic R&D planning. *JETM*,
15(4), 279–308. · Guellec, D., & van Pottelsberghe de la Potterie, B. (2000). Applications,
grants and the value of patent. *Economics Letters*, 69(1), 109–114. · Hall, B. H., Jaffe, A. B.,
& Trajtenberg, M. (2001). The NBER patent citation data file. NBER WP 8498. · Hall, B. H., Jaffe,
A., & Trajtenberg, M. (2005). Market value and patent citations. *RAND Journal of Economics*,
36(1), 16–38. · Harhoff, D., Scherer, F. M., & Vopel, K. (2003). Citations, family size,
opposition and the value of patent rights. *Research Policy*, 32(8), 1343–1363.
