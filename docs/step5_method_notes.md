# Step 5 · Magic Quadrant: method notes (for the technical appendix)

Team 09 · EV charging systems · client: Toyota. Code: `src/06_magic_quadrant.py`, `src/quadrant.py`,
settings in `config/magic_quadrant.yaml`, tests in `tests/test_magic_quadrant.py`.
Kia is scored with Hyundai Motor as Hyundai Motor Group (Step 3, section 4.7).

## 0. Results and where to find them

The numbers of the last run are in `outputs/results_summary.md` (section "Step 5"): the medians, the group of every
firm, its stability over the versions, the borderline firms, the suggested move and the Spearman correlation of the
two axes. With about ten firms the lines move more when one firm moves, so more firms sit near them: read the
borderline firms as "between two groups", and check in Step 6 that the pick does not rest on a borderline firm.

`python src/06_magic_quadrant.py` writes `outputs/step5/magic_quadrant.csv` (group, stability, buyable, the move
suggested by the group, the share of the firm's new inventions in Toyota's gap), `group_by_version.csv` (the group of
every firm in each version) and `01_magic_quadrant.png`; `quadrant_manifest.json` keeps the medians and the
**Spearman correlation of the two axes**, which the report also prints: a value close to 1 would mean that the future
axis only repeats the present one, and the quadrant would lose its point (the two axes may not be correlated).

## 1. Axes and lines
- Vertical: present score, ability to execute (Step 3, reciprocal rank fusion of volume, influence, success,
  globalization; inventions first filed 2012-2019).
- Horizontal: future score, completeness of vision (Step 4, the method chosen on the validation years: the mean model
  score of the firm's newest inventions, first filed 2021-2022, relative to the average firm = 100).
- Lines: the **medians of the candidates**. Toyota is drawn as a star for reference but is
  not in the medians: it is the client, not a candidate.
- Firms without a present score (fewer than 10 families in the Step 3 window) cannot be placed on
  the vertical axis. They are not given an invented present score: they are drawn in a strip below the quadrant,
  at their future score, and are not in the medians. The strip appears only when a screened firm falls below the
  minimum. For the deck: "too young to judge on present strength; judged on their new filings only".
- Groups: Leaders (above both medians), Challengers (high present, low future), Visionaries (low present, high
  future), Niche players (below both).

## 2. Bubbles
Bubble **area** proportional to the firm's newest inventions (Step 4 `newest_families`): how much the firm files
now, consistent with the future axis (bubble size = number of families). Every label is tied to its bubble by a
thin line, and the client's star is drawn smaller with a white edge, so a firm that sits almost on Toyota stays
visible as a ring around the star. `outputs/step6/06_quadrant_recommendation.png` (drawn by Step 6 with the same
code) shows the recommended firm in orange, as in the course's quadrant; there the client's star is grey.

## 3. Stability of each firm's group
The lines are medians, so a firm near a line can change group with a small change of method. Every firm is placed
again under every pair (Step 3 alternative ranking × Step 4 version):
- Step 3: our ranking and its alternatives in `outputs/step3/robustness_ranks.csv` (equal weights, size first,
  impact first, each indicator left out, the mean method, the strict version, CPC subclass x year
  influence, influence within the year only, influence without self-citations, success within year and office, the
  candidates ranked without the client, no small-portfolio adjustment, the ranking among all companies: 17 present
  versions); ranks are used, and a median split of ranks equals a median split of scores;
- Step 4: official (boosted trees, same year and office), recipe (weights learned from the past), and the
  same-year rule (`outputs/step4/fairness/fairness_compare.csv`).
Stability = share of the 51 pairs (17 × 3) in which the firm keeps its official group. Below 75% the firm is **borderline**
(hollow bubble).

## 4. Buy or partner (`acquirable` in `config/magic_quadrant.yaml`)
A Visionary is a possible **acquisition target** only if Toyota could realistically buy it or take a stake; a large
or state-owned Visionary, like a Challenger, is a possible **partner**. Public sources, checked on 8 Dec 2026:
- **Aulton New Energy** — private battery-swap specialist (Shanghai/Guangzhou), valued about ¥11.9bn after its 2022
  round; refiled for a Hong Kong IPO on 19 July 2026; investors include NIO Capital (5.53%) and Toyota Tsusho
  (36Kr; CnEVPost; The Bamboo Works). → buyable / stake.
- **Bozhon Precision Industry** — listed on the Shanghai STAR Market (688097) since 2021; automation equipment and
  battery-swap stations; market value about ¥30bn in June 2026 (SSE; StockAnalysis). → stake, mid-sized. Further down
  the emerging list and not among the scored firms: it stays out of `acquirable` until the screen includes it, and
  Step 6 names it as an alternative.
- Partner-only: all carmakers (the state-owned Dongfeng and China FAW included); State Grid and China Southern Power
  Grid (state-owned grids); large listed, foundation- or employee-owned suppliers and battery, electronics and equipment groups
  (Bosch, Siemens, Panasonic, Mahle, CATL, Huawei, Sungrow).

## 4b. The move suggested by each group
| Group | Move (`move` column) |
|---|---|
| Visionary, buyable | acquire, or a minority stake first (corporate venturing) |
| Visionary, partner-only | alliance or joint venture |
| Leader, Challenger | alliance (too big to buy; strong standard, installed base, market access) |
| Niche player | co-development if its niche is Toyota's gap: at least 50% of its newest inventions (distinct families) in Toyota's gap areas (`gap_share_for_codevelopment`; `share_in_client_gap`, the Step 6 rule computed in Step 4); otherwise no move |
| Future only (no present score) | minority stake if buyable, otherwise watch |

The category follows from the client's gap, not from the ranking. Toyota's gap is one rule in Steps 4, 5 and 6: the
technology areas where Toyota is thin (RTA < 1, 2018-2022) and that grow faster than the sector (Step 4 notes,
section 7), so the co-development threshold here is the same share as Step 6's `min_fit`.

## 5. Limits
- With an odd number of candidates (11) the median is one firm's own value: that firm sits exactly on the line and,
  as the groups use strictly-above, falls on the lower side (Geely on the future line, Ford on the present
  line). Both are flagged borderline; read them as "on the line", not as members of the lower group.
- Medians split the candidates in half by construction: "Leader" means better than the median candidate,
  not good in absolute terms.
- The present score is a rank fusion, the future score a ratio to the average: only positions relative to the lines
  are meaningful, not distances.
- Ownership and size facts change (IPOs, stakes); they come from public web sources checked on 8 Dec 2026 (Aulton refiled its Hong Kong listing application on 19 July 2026 after the first filing of
  December 2025 lapsed; 531 swap stations at 30 April 2026; NIO Capital 5.53%; Toyota Tsusho among the investors).

## Sources (web, checked 8 Dec 2026)
- 36Kr Europe, Aulton prospectus coverage: https://eu.36kr.com/en/p/3915097954916227
- CnEVPost, Aulton revives Hong Kong IPO bid (20 Jul 2026): https://cnevpost.com/2026/07/20/aulton-revives-hk-ipo-bid/
- The Bamboo Works, Aulton IPO and investors: https://thebambooworks.com/aulton-swaps-out-narrowing-losses-for-falling-revenue/
- Shanghai Stock Exchange, Bozhon (688097): https://www.sse.com.cn/star/en/marketdata/snapshot/c/5485107.shtml
- StockAnalysis, Bozhon market cap: https://stockanalysis.com/quote/sha/688097/
- China EV Home, Aulton refiles IPO with NIO Capital stake (29 Jul 2026): https://chinaevhome.com/2026/07/29/hks-first-battery-swap-stock-aulton-refiles-ipo-with-5-5-nio-capital-stake/
