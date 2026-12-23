# Step 6 · Matching the client's needs: method notes (for the technical appendix)

Team 09 · EV charging systems · client: Toyota. Code: `src/07_recommendation.py` (run, charts, text for the deck),
`src/strategy.py` (calculations), settings and qualitative evidence in `config/recommendation.yaml`, tests in
`tests/test_step6.py`. Three tasks: **choose** one company, **explain** its competences, **recommend** the form of the deal.

## 0. Results and where to find them

The text for the deck is `outputs/step6/recommendation.md` (the sentence, three arguments, risks, robustness, the
alternatives, the client's three questions, sources), generated from the outputs of Steps 1-5; the numbers of the
last run are also in `outputs/results_summary.md` (section "Step 6"). Public sources were checked on 8 Dec 2026.

| Question | File |
|---|---|
| Where is Toyota strong, where is it thin, and which area is the gap? | `client_technology_map.csv` (specialisation, growth, role, stance, Toyota's rank among the holders), `01_client_map_as_is_to_be.png` |
| Who fills the gap? | `candidate_fit.csv`, `02_candidate_fit.png` |
| Is the choice robust? | `choice_sensitivity.csv` (with the number of firms each rule compares) |
| The competences of the profiled firms | `target_profiles.csv`, `03_competences.png` |
| Overlap with Toyota | `target_profiles.csv`, `04_overlap.png` |
| Form of the deal | `05_deal_form.png`, `step6_manifest.json` |
| The pick on the quadrant | `06_quadrant_recommendation.png` (the Step 5 quadrant with the pick in orange) |

Toyota's position as a patent holder is computed, not written by hand: its rank among the holders of each area in
2018-2022 is `client_rank` in `client_technology_map.csv`, and the sentence in `recommendation.md` is generated from it.

## 1. Choose: the client's map, from AS-IS to TO-BE

**Unit: a technology area.** The 43 CPC subgroups of the sector (B60L 53, B60L 55) are grouped into 11 areas that a
board can read, from the official CPC titles (`config/recommendation.yaml`, `areas`; the script stops if a sector
code is in no area, and a test checks that every code is mapped exactly once). Each area is tagged by where it sits:
on the **vehicle** (on-board chargers, vehicle-to-grid), on the **interface** that car and charger must be designed
for together (connectors, wireless, positioning, smart charging, data and payment, battery swapping), or in the
**infrastructure** alone (charging stations and DC fast charging; storage and renewables at the station).

**The two axes of the client map** (from AS-IS to TO-BE):

| Axis | Meaning | Our patent measure |
|---|---|---|
| y, competitive position (basic → differentiating) | how strong the client is in the technology | Toyota's share of the area's families, 2018-2022 (log scale). Above Toyota's share of the whole sector (the dashed line) Toyota is specialised there (revealed technological advantage ≥ 1, Patel & Pavitt, 1997): differentiating; below: basic |
| x, appropriability (how much value the client keeps) | low → high | granted offices per Toyota family (inventions first filed 2012-2019, old enough to be granted; WO requests and EP translations excluded): in how many markets a granted patent stops others |
| bubble | size of the competence | Toyota's families in the area, 2018-2022 |

The share of the area is used for the position, not the specialisation, because adding a target's families can only
move it up. The specialisation (RTA) decides the stance and the role below.

**The TO-BE point is a scenario, not a claim of ownership.** It is the same measure computed on the two portfolios
combined (Toyota + the target): how far access to the target's technology could move Toyota's bubble ("the target
must move the client's bubbles, not only score well"). An alliance or a minority stake gives access on the terms
negotiated (licences, co-development, background and foreground IP), not the target's patents; only an acquisition
would put them in Toyota's portfolio.

**Role of each area.** *Strength*: Toyota specialised (RTA ≥ 1). *Gap to close*: Toyota thin **and** the area grows
faster than the sector (families 2018-2022 vs 2013-2017, relative to the sector: the Step 2 rule). *Thin, slower*:
Toyota thin, area growing no faster than the sector. The TO-BE moves the gap bubbles. The same rule
(`strategy.client_gap_areas`) is used in Step 4 (each firm's share in the gap) and Step 5 (the co-development move),
so the three steps share one definition of Toyota's gap.

**Stance of each area for Toyota**:

| Stance | Rule | Move |
|---|---|---|
| core | Toyota specialised (RTA ≥ 1): its advantage depends on it | own it: make or acquire |
| non-core specialised | Toyota thin, but the technology sits on the vehicle or on the interface (tied to Toyota's cars), or four firms hold at least 25% of it (few suppliers) | share it: alliance, joint venture, co-development |
| non-core generic | Toyota thin, station infrastructure, many suppliers | buy it from the market |

The map can be read against what Toyota does: it buys public fast charging from others (it invested in the IONNA
network and adopted the NACS connector), which fits charging stations being a thin, generic area for it.

**Which firm fills the gap.** For every candidate of the quadrant (the client excluded), on its newest families
(2021-2022, the Step 4 newest years) with an area:
- *fit* = share of them (distinct families) in the gap areas: the same number as `share_in_client_gap` of Step 4;
- *gap quality* = mean model score of its gap families (Step 4, the method chosen on the validation years) ÷
  the mean of all the scored firms' newest families, × 100 (the unit of the Step 4 future score);
- *gap contribution* = gap families × gap quality / 100: the quality-weighted families it adds to the gap, i.e. how
  far it can move Toyota's bubble.

**The choice rule:** among the firms with fit ≥ 50% (most of what they invent now is what Toyota lacks; the same
threshold as Step 5's co-development rule), the one with the largest gap contribution; ties broken by the future
score. Volume matters here on purpose: Toyota needs a competence of a size that moves its position, not one good
patent.

**What the choice depends on.** The gap is one technology area, so the choice is a choice of who holds that area:
the pick is conditional on that definition and on the judgement that the firm can be bought or taken a stake in
(`acquirable` in `config/magic_quadrant.yaml`, from public sources, not from patents). The deck says so and presents
the second eligible firm as the alternative (an alliance or joint venture on the existing relationship).

`choice_sensitivity.csv` repeats the choice and labels each rule by its `basis`:
- `size`: rules that rank by how many gap families a firm adds (gap contribution, gap families, share of the gap, at
  thresholds of 40%, 50% and 60% or with none). They differ mostly in the threshold, so they are largely one test,
  not independent confirmations;
- `quality`: rules that rank by the promise of the gap families alone (Step 4 model score, at each threshold and
  with no threshold of fit). A firm with many families in the gap but less promising ones does not win under them;
- `looser gap`: the same rules computed with a looser gap, in which the areas where Toyota is thin and that grow at
  least `gap_growth_tolerance` (95%) as fast as the sector are counted too.

It also gives the number of firms each rule compares: a rule under which only one firm is eligible does not test the
choice, so the report counts only the rules that compare at least two firms. `recommendation.md` reports the
size-based rules, the quality-based rules and the looser gap separately.

## 2. Explain: core competences (profiled firms: the eligible ones, up to `profile_top_n`)

**VRIO from a technological perspective** (Barney, 1991), on the firm's *core
area*, the gap area holding most of its new families:

| | Question | Patent evidence (rule) |
|---|---|---|
| V | Does it create economic value? | yes if its 2012-2019 families are cited above the average family of their year and office (Step 3 influence ≥ 1) **and** its new gap families are at least as promising as the average (gap quality ≥ 100); partly if one of the two |
| R | Do only a few competitors possess it? | yes if it is among the top 3 holders of the area 2018-2022 (fractional credits); partly up to the top 10 |
| I | Is it costly to imitate? | yes if it filed in the area in at least 6 of the 8 years 2015-2022 (persistence) **and** its share of the citations received by the area's 2015-2019 families (within 3 years) is at least its share of those families (others build on its patents: centrality); partly if one of the two |
| O | Can the firm exploit it? | qualitative, from public sources (`config/recommendation.yaml`, `organization`, with links) |

The VRIO chain: the first "no" decides (V no → competitive disadvantage; R no → parity; I no → temporary
advantage; O no → advantage left unexploited); four "yes" → sustained competitive advantage. With no "no" but some
"partly", the verdict is "competitive advantage, not proven sustained" and names the weak links. The answers and the
numbers behind them are in `target_profiles.csv` (influence, gap quality, rank and credit share in the area,
specialisation, years active, citation and family shares) and in `03_competences.png`.

**Scope, size, experience, ambidexterity** (`target_profiles.csv`):

| Dimension | Measure |
|---|---|
| Scope | technology areas and CPC subclasses (Y tags excluded) of its newest families; share of families with a technology outside B60L |
| Size | new families a year (newest years), inventors per family |
| Experience | first year in the sector's data (Step 2; 2000 = left-censored) |
| Ambidexterity | present vs future rank among the candidates; share of new families with a new CPC combination (Step 4) |

Distinct inventor counts would need a new PATSTAT query (person ids per firm); inventors per family come from the
Step 4 signals.

**Acquirer-target overlap**: on the CPC main groups (Y tags and indexing codes
excluded) of the two portfolios' 2018-2022 families, *Toyota knows the target* = share of the target's groups where
Toyota also files (absorptive capacity, Cohen & Levinthal, 1990), *the target knows Toyota* = share of Toyota's groups
where the target files; high at 50%. Citations between the two portfolios are counted in both directions.

## 3. Recommend: the form of the deal

| Stance for Toyota | Group of the target (Step 5) | Move (main, complement) |
|---|---|---|
| core | buyable | acquisition |
| core | not buyable | joint venture |
| non-core specialised | Visionary, buyable | corporate venturing (minority stake), option to acquire |
| non-core specialised | Visionary, not buyable | joint venture |
| non-core specialised | Leader or Challenger | alliance (contract); plus a minority stake when the target is buyable, which makes it an equity alliance |
| non-core specialised | Niche player | co-development |
| non-core specialised | no present score | minority stake if buyable |
| non-core generic | any | buy from the market |

"Core is owned, specialised is shared, generic is bought", refined by the category ("the category follows
from the client's gap, not from the ranking") and by whether Toyota could buy the firm (Step 5, `acquirable`).
`05_deal_form.png` places the move on a speed vs appropriability chart (indicative positions: only their order is
meant, not the distances).

**Why an equity alliance (an alliance contract plus a minority stake), and not an acquisition, for a buyable
Challenger in a non-core specialised area such as Aulton in battery swapping.** In the course's terms an alliance is
a contract without shared equity and corporate venturing is a minority stake; the two together are one deal, an
equity alliance (the stake aligns incentives that a contract alone leaves open). Battery swapping sits on the
interface between car and station: tied to Toyota's vehicles (a car must be built for swappable packs), but not where
Toyota's advantage lies today. A Challenger has strong assets today and less promising new filings; Aulton also has
falling revenue and an uncertain future for swapping outside China's fleets. An alliance is fast; a minority stake
(Toyota Tsusho, of the Toyota group, is already an investor) can carry an option to buy later and a board seat, if
they are negotiated, while the technology proves itself (Teece, 1986: access to the complementary asset without
owning it while the dominant design is unsettled). If no other scored firm meets the fit rule there is no scored
plan B; the alternatives named in `config/recommendation.yaml` (NIO, CATL, Bozhon Precision) are then described in
`recommendation.md`, with their measured facts (scored or not, place on the Step 2 lists, fit) computed by the script
and their qualitative facts from public sources.

**Risks** (`recommendation.md`): freedom to operate (the other main holders of the area; where the target's patents
protect the technology, and the appropriability of the combined portfolio), integration (knowledge flows between the
portfolios, keep the inventors), price (Hong Kong IPO refiled in July 2026: a contested pre-IPO deal invites the
winner's curse; set a walk-away price), co-investors (NIO Capital, 5.53%), technology (swapping may stay a Chinese,
fleet-led model).

## 4. Design decisions in short

| Decision | Choice | Why |
|---|---|---|
| Unit of the client map | 11 technology areas from the 43 CPC subgroups | a readable map has a handful of technologies; 43 codes would be unreadable, and some subgroups are too small to rank holders |
| Years | position 2018-2022 (Step 2 recent period); growth 2013-2017 → 2018-2022 (Step 2); appropriability 2012-2019 (Step 3 window: decided grants); new families 2021-2022 (Step 4 newest years, checked equal) | the same periods as the earlier steps, so every number can be traced back |
| Gap | thin (RTA < 1) and faster growing than the sector; the same rule in Steps 4 and 5 | a growing trend in a relevant subfield is the first reason for the client to care |
| Choice | fit ≥ 50%, then the largest quality-weighted contribution | fit first (the category follows from the gap), then how far the firm moves the bubble |
| TO-BE | the two portfolios combined, labelled as a scenario | shows what access could add, without claiming ownership the deal does not give |
| Organization | public sources, cited | not in patent data |
| No new PATSTAT query | Step 6 reads only the caches and tables of Steps 0-5 | runs offline in seconds, same data as the scores |

## 5. Limits
- Patent shares are not market shares: Aulton ranks third in swap operations by revenue (behind NIO and CATL),
  first in patents.
- The VRIO thresholds (top 3, 6 of 8 years, citation share vs family share) are our choices, stated before reading
  the firms' values; the patent signs are proxies, and the O comes from the press.
- The gap depends on the grouping of codes into areas. At the level of single subgroups, Toyota can also be thin in
  fast-growing station subgroups (e.g. cooling of charging equipment, B60L53/302), which our map places inside a
  larger station area that grows like the sector.
- Ownership, financial and network facts change (IPO, stakes, stations): checked on 8 Dec 2026, sources in the config
  and in `recommendation.md`.

## References
Barney, J. (1991). Firm resources and sustained competitive advantage. *Journal of Management*, 17(1), 99-120. ·
Cohen, W. M., & Levinthal, D. A. (1990). Absorptive capacity: A new perspective on learning and innovation.
*Administrative Science Quarterly*, 35(1), 128-152. · Patel, P., & Pavitt, K. (1997). The technological competencies
of the world's largest firms. *Research Policy*, 26(2), 141-156. · Prahalad, C. K., & Hamel, G. (1990). The core
competence of the corporation. *Harvard Business Review*, 68(3), 79-91. · Teece, D. J. (1986). Profiting from
technological innovation. *Research Policy*, 15(6), 285-305.
