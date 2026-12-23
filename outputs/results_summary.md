# Results summary (generated)

Written by `python src/08_results_summary.py` from the outputs of the last run: do not edit by hand. The method behind each number is in `docs/`. Runs: step3 2026-12-19T09:37:06.979993+00:00, step4 2026-12-19T09:38:05.195426+00:00, step5 2026-12-19T09:38:15.760685+00:00, step6 2026-12-19T09:38:27.399070+00:00.

## Steps 0-1 · Data and general description

Sector query, families by block (`outputs/step0/sector_size.csv`):

| block | families |
|---|---|
| CPC or keywords | 89109 |
| after excluding B63/B64 (all) and F03D (keyword-only families) | 86329 |
| excluded | 2780 |
| CPC block (B60L 53, B60L 55/00) | 78335 |
| keyword block | 17419 |
| found by keywords only (after exclusion) | 10749 |
| without a patent of invention (utility models only) | 5770 |

Families without any applicant country in PATSTAT: 23,689 of 54,274 (43.6%); they take the country of their first filing office.

Growth of the sector's families, 2010 to 2022: 16.4% a year, against 6.2% for all patents (`growth_by_base_year.csv`).

Technology mix: CPC subclasses, share of families and applications (%; Y tags and indexing codes left out):

| subclass | family | application | definition |
|---|---|---|---|
| B60L | 52.6 | 46.0 | PROPULSION OF ELECTRICALLY-PROPELLED VEHICLES |
| H02J | 12.8 | 15.0 | ELECTRIC POWER NETWORKS; CIRCUIT ARRANGEMENTS OR SYSTEMS FOR SUPPLYING OR DISTRIBUTING ELECTRIC POWER; SYSTEMS FOR STORING ELECTRIC ENERGY |
| H01R | 3.3 | 3.2 | ELECTRICALLY-CONDUCTIVE CONNECTIONS; STRUCTURAL ASSOCIATIONS OF A PLURALITY OF MUTUALLY INSULATED ELECTRICAL CONNECTING ELEMENTS; COUPLING DEVICES; CURRENT COLLECTORS |
| G06Q | 3.1 | 2.7 | INFORMATION AND COMMUNICATION TECHNOLOGY [ICT] SPECIALLY ADAPTED FOR ADMINISTRATIVE, COMMERCIAL, FINANCIAL, MANAGERIAL OR SUPERVISORY PURPOSES; SYSTEMS OR METHODS SPECIALLY ADAPTED FOR ADMINISTRATIVE, COMMERCIAL, FINANCIAL, MANAGERIAL OR SUPERVISORY PURPOSES, NOT OTHERWISE PROVIDED FOR |
| H01M | 2.6 | 3.8 | PROCESSES OR MEANS, e.g. BATTERIES, FOR THE DIRECT CONVERSION OF CHEMICAL ENERGY INTO ELECTRICAL ENERGY |
| B60K | 2.1 | 2.7 | ARRANGEMENT OR MOUNTING OF PROPULSION UNITS OR OF TRANSMISSIONS IN VEHICLES; AUXILIARY DRIVES FOR VEHICLES |
| H02M | 1.8 | 2.3 | APPARATUS FOR CONVERSION BETWEEN AC AND AC, BETWEEN AC AND DC, OR BETWEEN DC AND DC; CONTROL OR REGULATION THEREOF |
| G01R | 1.2 | 1.4 | MEASURING ELECTRIC VARIABLES; MEASURING MAGNETIC VARIABLES |
| Other | 20.5 | 22.9 | Aggregated group of remaining CPC subclasses. |
| Total | 100.0 | 100.0 |  |

Office of first filing, share of families (%):

| office | families |
|---|---|
| CN | 45.9 |
| DE | 11.0 |
| KR | 10.9 |
| US | 10.7 |
| JP | 8.8 |
| other | 5.7 |
| EP | 5.6 |
| WO | 1.4 |
| Total | 100.0 |

Top 10 applicants (fractional families, all complete years):

| applicant | families (fractional) | type | country |
|---|---|---|---|
| TOYOTA MOTOR | 1,824.1 | COMPANY | JP |
| VOLKSWAGEN GROUP | 1,321.9 | COMPANY | DE |
| STATE GRID (CN) | 1,207.1 | COMPANY | CN |
| FORD MOTOR | 767.8 | COMPANY | US |
| HONDA MOTOR | 758.4 | COMPANY | JP |
| HYUNDAI MOTOR | 744.5 | COMPANY | KR |
| MERCEDES-BENZ GROUP | 697.6 | COMPANY | DE |
| ROBERT BOSCH | 596.2 | COMPANY | DE |
| AULTON | 591.2 | COMPANY | CN |
| BMW | 561.8 | COMPANY | DE |

## Step 2 · Competitive landscape and the firms to score

Concentration (fractional credits): CR4 16.9% and HHI 0.019 in 2000; CR4 10.1% and HHI 0.005 in 2022; active names in 2022: 3,824.

Fastest-growing subgroups relative to the sector (1 = like the sector):

| cpc_subgroup | label | families_past | families_recent | relative_growth_index |
|---|---|---|---|---|
| B60L53/302 | cooling of charging equipment | 174 | 1879 | 4.02 |
| B60L53/62 | control by charging parameters | 380 | 3404 | 3.34 |
| B60L53/10 | energy transfer station-vehicle | 37 | 311 | 3.13 |
| B60L53/57 | off-grid charging stations | 65 | 511 | 2.93 |
| B60L53/66 | data transfer station-vehicle | 496 | 3562 | 2.68 |
| B60L53/67 | controlling several charging stations | 233 | 1588 | 2.54 |

Slowest:

| cpc_subgroup | label | families_past | families_recent | relative_growth_index |
|---|---|---|---|---|
| B60L53/39 | position-responsive primary coils | 184 | 181 | 0.37 |
| B60L53/55 | capacitors at the station | 88 | 82 | 0.35 |
| B60L53/124 | detection or removal of foreign bodies | 307 | 248 | 0.30 |
| B60L53/126 | pairing vehicle and charging station | 704 | 499 | 0.26 |

Firms to score: the top 6 of each list, folded firms {'KIA': 'HYUNDAI MOTOR'}, plus the client as the benchmark (`q4_player_screening.csv`):

| clean_name | families_present_window | share_change_pp | rank_present_weight | rank_emerging | screening_reason |
|---|---|---|---|---|---|
| STATE GRID (CN) | 567 | 1.21 | 3.00 | 2.00 | present weight (top 6 by 2012-2019 families) and emerging (top 6 by share gain, specialised in a growing subfield) |
| TOYOTA MOTOR | 741 | -0.70 |  |  | client: scored as the benchmark, never a target |
| VOLKSWAGEN GROUP | 829 | -0.66 | 1.00 |  | present weight: top 6 by families in 2012-2019 |
| HYUNDAI MOTOR | 721 | -1.38 | 2.00 |  | present weight: top 6 by families in 2012-2019 |
| AULTON | 124 | 1.25 | 19.00 | 1.00 | emerging: top 6 by share gain 2013-2017 to 2018-2022, specialised in a growing subfield |
| HONDA MOTOR | 399 | 0.20 | 6.00 | 14.00 | present weight: top 6 by families in 2012-2019 |
| MERCEDES-BENZ GROUP | 420 | -0.05 | 5.00 |  | present weight: top 6 by families in 2012-2019 |
| FORD MOTOR | 493 | -1.40 | 4.00 |  | present weight: top 6 by families in 2012-2019 |
| GEELY | 83 | 0.68 | 28.00 | 3.00 | emerging: top 6 by share gain 2013-2017 to 2018-2022, specialised in a growing subfield |
| CHINA SOUTHERN POWER GRID | 94 | 0.55 | 24.00 | 4.00 | emerging: top 6 by share gain 2013-2017 to 2018-2022, specialised in a growing subfield |
| HUAWEI | 51 | 0.53 | 43.00 | 5.00 | emerging: top 6 by share gain 2013-2017 to 2018-2022, specialised in a growing subfield |
| CATL | 17 | 0.47 | 103.00 | 6.00 | emerging: top 6 by share gain 2013-2017 to 2018-2022, specialised in a growing subfield |

## Step 3 · Present score

Window 2012-2019: 24,569 sector families; 12 firms ranked (RRF constant c = 12); weights {'influence': 0.3, 'globalization': 0.3, 'volume': 0.2, 'success': 0.2}.

| firm | rank | role | score | families_in_window | volume | influence | success | globalization | influence_without_self_citations | self_citation_share | success_ep_only | rank_among_all_companies |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| TOYOTA MOTOR | 1 | client (benchmark) | 84.870 | 741 | 0.030 | 1.165 | 1.557 | 3.497 | 1.008 | 0.132 | 0.753 | 4 |
| HYUNDAI MOTOR | 2 | candidate | 84.650 | 721 | 0.029 | 1.447 | 1.601 | 2.432 | 1.240 | 0.134 | 0.604 | 7 |
| HUAWEI | 3 | candidate | 83.013 | 51 | 0.002 | 2.389 | 1.546 | 2.638 | 2.190 | 0.087 | 0.694 | 3 |
| AULTON | 4 | candidate | 76.607 | 124 | 0.005 | 2.276 | 1.544 | 1.843 | 1.484 | 0.348 | 0.680 | 12 |
| VOLKSWAGEN GROUP | 5 | candidate | 75.193 | 829 | 0.034 | 1.246 | 1.084 | 2.230 | 1.085 | 0.137 | 0.720 | 39 |
| HONDA MOTOR | 6 | candidate | 74.478 | 399 | 0.016 | 1.204 | 1.500 | 2.863 | 1.098 | 0.087 | 0.736 | 10 |
| FORD MOTOR | 7 | candidate | 72.489 | 493 | 0.020 | 0.946 | 1.033 | 2.958 | 0.894 | 0.063 | 0.571 | 47 |
| CATL | 8 | candidate | 71.804 | 17 | 0.001 | 2.268 | 1.371 | 2.034 | 2.219 | 0.025 | 0.875 | 30 |
| STATE GRID (CN) | 9 | candidate | 66.746 | 567 | 0.023 | 1.313 | 0.941 | 1.036 | 1.172 | 0.103 |  | 103 |
| GEELY | 10 | candidate | 65.740 | 83 | 0.003 | 1.266 | 1.352 | 1.806 | 1.201 | 0.053 | 0.657 | 37 |
| CHINA SOUTHERN POWER GRID | 11 | candidate | 59.727 | 94 | 0.004 | 1.173 | 0.976 | 1.086 | 1.127 | 0.042 |  | 143 |
| MERCEDES-BENZ GROUP | 12 | candidate | 59.255 | 420 | 0.017 | 0.473 | 0.090 | 1.132 | 0.403 | 0.139 | 0.625 | 220 |

Robustness: Spearman with our ranking from 0.86 to 0.99. Firms in the top 5 under every weighting: TOYOTA MOTOR, HYUNDAI MOTOR.

| alternative | spearman_with_ours |
|---|---|
| equal | 0.986 |
| size first | 0.923 |
| impact first | 0.930 |
| without volume | 0.916 |
| without influence | 0.888 |
| without success | 0.937 |
| without globalization | 0.909 |
| ours, mean method | 0.965 |
| strict: 5-year citations, raw grant share | 0.972 |
| influence: 5-year citations, CPC subclass x year | 0.881 |
| influence: same priority year only (no office correction) | 0.860 |
| influence without firm self-citations | 0.916 |
| success: same priority year and office | 0.888 |
| client left out of the ranking | 0.982 |
| no small-portfolio adjustment | 0.895 |
| reference pool: all 266 companies with >= 10 families | 0.867 |

## Step 4 · Future score

Years: train 2008-2015 (validation 2013-2015), test 2016-2020, scored 2021-2022. Winner rule: year_and_office. Signal set kept on the validation years: base (validation average precision {'base': 0.2874, 'with applicant signals': 0.2902}). Method used: Boosted trees; aggregation: mean. Client's gap areas: Battery swapping.

| role | first | last | families | outcome_known | winners_pct |
|---|---|---|---|---|---|
| history | 2000 | 2007 | 1030 | 1.000 | 17.087 |
| train | 2008 | 2015 | 10540 | 1.000 | 17.163 |
| test | 2016 | 2020 | 25979 | 1.000 | 17.487 |
| newest | 2021 | 2022 | 16725 | 0.000 |  |

Test years (nothing chosen here):

| method | kind | average_precision | roc_auc | lift |
|---|---|---|---|---|
| Logistic regression | model | 0.252 | 0.605 | 1.439 |
| Boosted trees | model | 0.251 | 0.617 | 1.434 |
| Check: boosted trees trained only on 2008-2012 (labels complete before the test years) | check | 0.244 | 0.592 | 1.395 |
| SVM | model | 0.240 | 0.606 | 1.373 |
| Random forest | model | 0.238 | 0.592 | 1.362 |
| Recipe (weights learned on the earlier years) | recipe | 0.233 | 0.591 | 1.332 |
| Baseline: countries at first publication | baseline | 0.219 | 0.538 | 1.254 |
| Baseline: applicant's past citation rank | baseline | 0.218 | 0.564 | 1.249 |
| Baseline: originality alone | baseline | 0.182 | 0.506 | 1.039 |
| Random ranking | random | 0.175 | 0.500 | 1.000 |
| Baseline: winner rate of the first office | baseline | 0.175 | 0.506 | 1.000 |

Inside each first office (test years), next to the best baseline (countries at first publication):

| first_office | families | winners_pct | roc_auc | average_precision | lift | baseline_countries_roc_auc | baseline_countries_average_precision | beats_baseline |
|---|---|---|---|---|---|---|---|---|
| CN | 14521 | 17.953 | 0.614 | 0.248 | 1.380 | 0.494 | 0.181 | True |
| DE | 2811 | 15.048 | 0.719 | 0.309 | 2.055 | 0.648 | 0.326 | False |
| KR | 2777 | 16.889 | 0.716 | 0.345 | 2.045 | 0.661 | 0.327 | True |
| US | 2042 | 18.707 | 0.532 | 0.216 | 1.153 | 0.475 | 0.177 | True |
| JP | 1441 | 18.112 | 0.624 | 0.262 | 1.447 | 0.622 | 0.266 | False |
| other | 1075 | 17.209 | 0.692 | 0.325 | 1.887 | 0.615 | 0.296 | True |
| EP | 1056 | 16.288 | 0.669 | 0.323 | 1.980 | 0.538 | 0.199 | True |
| WO | 256 | 17.188 | 0.594 | 0.216 | 1.257 | 0.535 | 0.263 | False |

What the model relies on (drop in average precision without each signal):

| plain_name | drop_in_average_precision |
|---|---|
| countries at first publication | 0.0246 |
| inventors in the team | 0.0176 |
| technologies covered (subclasses) | 0.0132 |
| co-applicants | 0.0064 |
| technologies covered (groups) | 0.0048 |
| international (PCT) filing | 0.0036 |
| in fast-growing subfields | 0.0030 |
| originality (varied prior art) | 0.0017 |

Firm-level check of the ways of adding up (Spearman with the real share of winners):

| aggregation | spearman_with_real_success | spearman_with_number_of_families | used |
|---|---|---|---|
| mean | 0.067 | 0.174 | True |
| top_decile | -0.203 | 0.168 | False |
| top3 | -0.144 | 0.578 | False |
| max | -0.083 | 0.466 | False |

On 28 firms; on random sets of 12 firms the same check ranges from -0.40 to 0.46 (5th-95th percentile).

Winners by first office under the two rules (%):

| first_office | families_labelled | median_citations_3y | winners_same_year_pct | winners_same_year_and_office_pct |
|---|---|---|---|---|
| CN | 15531 | 2.0 | 20.0 | 18.0 |
| US | 4122 | 4.0 | 36.7 | 18.8 |
| JP | 3466 | 2.0 | 17.6 | 17.9 |
| KR | 4051 | 1.0 | 8.0 | 16.4 |
| DE | 4613 | 1.0 | 5.4 | 15.2 |
| EP | 2152 | 2.0 | 19.3 | 17.7 |
| WO | 503 | 1.0 | 8.2 | 16.3 |
| other | 2081 | 0.0 | 7.3 | 16.2 |

Same-year rule instead of year and office: Spearman 0.874 between the two firm rankings; firms changing group: CATL (Visionary -> Niche player), GEELY (Niche player -> Visionary).

Future score (100 = average scored firm; mean model score of the newest families, a relative score, not a probability):

| firm | future_rank | future_score | future_score_p05 | future_score_p95 | newest_families | future_score_recipe |
|---|---|---|---|---|---|---|
| HYUNDAI MOTOR | 1 | 118.0 | 116.1 | 119.8 | 296 | 104.3 |
| TOYOTA MOTOR | 2 | 109.6 | 108.1 | 111.0 | 526 | 103.4 |
| FORD MOTOR | 3 | 108.4 | 106.6 | 110.2 | 150 | 102.6 |
| CATL | 4 | 108.3 | 104.6 | 111.5 | 171 | 158.9 |
| STATE GRID (CN) | 5 | 106.1 | 105.1 | 107.0 | 672 | 117.8 |
| CHINA SOUTHERN POWER GRID | 6 | 105.6 | 103.8 | 107.6 | 149 | 115.2 |
| GEELY | 7 | 99.2 | 97.6 | 100.7 | 190 | 87.6 |
| HUAWEI | 8 | 96.2 | 93.9 | 98.4 | 146 | 91.2 |
| HONDA MOTOR | 9 | 94.2 | 91.9 | 96.4 | 179 | 102.5 |
| AULTON | 10 | 87.2 | 86.0 | 88.3 | 329 | 74.9 |
| VOLKSWAGEN GROUP | 11 | 87.0 | 85.0 | 89.1 | 263 | 74.1 |
| MERCEDES-BENZ GROUP | 12 | 80.2 | 77.6 | 82.9 | 136 | 67.4 |

Share of each firm's newest families in the client's gap (the Step 6 rule):

| firm | newest_families_with_area | gap_families | share_in_client_gap | overlap_with_client |
|---|---|---|---|---|
| AULTON | 329.000 | 317.000 | 0.964 | 0.113 |
| CATL | 171.000 | 87.000 | 0.509 | 0.455 |
| CHINA SOUTHERN POWER GRID | 105.000 | 6.000 | 0.057 | 0.620 |
| FORD MOTOR | 150.000 | 4.000 | 0.027 | 0.931 |
| GEELY | 186.000 | 43.000 | 0.231 | 0.775 |
| HONDA MOTOR | 177.000 | 41.000 | 0.232 | 0.781 |
| HUAWEI | 146.000 | 5.000 | 0.034 | 0.770 |
| HYUNDAI MOTOR | 289.000 | 23.000 | 0.080 | 0.859 |
| MERCEDES-BENZ GROUP | 136.000 | 6.000 | 0.044 | 0.804 |
| STATE GRID (CN) | 405.000 | 32.000 | 0.079 | 0.645 |
| TOYOTA MOTOR |  |  |  |  |
| VOLKSWAGEN GROUP | 261.000 | 12.000 | 0.046 | 0.847 |

## Step 5 · Magic Quadrant

Lines at the medians of the candidates: future 99.18, present 72.49. Stability over 51 versions. Spearman of the two axes: 0.145.

| firm | group | present_score | future_score | newest_families | stability | borderline | buyable | share_in_client_gap | move |
|---|---|---|---|---|---|---|---|---|---|
| TOYOTA MOTOR | client | 84.870 | 109.622 | 526 |  | False | False |  |  |
| HYUNDAI MOTOR | Leader | 84.650 | 118.040 | 296 | 1.000 | False | False | 0.080 | alliance |
| HUAWEI | Challenger | 83.013 | 96.232 | 146 | 1.000 | False | False | 0.034 | alliance |
| HONDA MOTOR | Challenger | 74.478 | 94.182 | 179 | 0.706 | True | False | 0.232 | alliance |
| AULTON | Challenger | 76.607 | 87.165 | 329 | 0.882 | False | True | 0.964 | alliance |
| VOLKSWAGEN GROUP | Challenger | 75.193 | 87.025 | 263 | 0.706 | True | False | 0.046 | alliance |
| FORD MOTOR | Visionary | 72.489 | 108.419 | 150 | 0.706 | True | False | 0.027 | alliance or joint venture |
| CATL | Visionary | 71.804 | 108.259 | 171 | 0.431 | True | False | 0.509 | alliance or joint venture |
| STATE GRID (CN) | Visionary | 66.746 | 106.070 | 672 | 0.941 | False | False | 0.079 | alliance or joint venture |
| CHINA SOUTHERN POWER GRID | Visionary | 59.727 | 105.637 | 149 | 1.000 | False | False | 0.057 | alliance or joint venture |
| GEELY | Niche player | 65.740 | 99.182 | 190 | 0.667 | True | False | 0.231 | no move |
| MERCEDES-BENZ GROUP | Niche player | 59.255 | 80.167 | 136 | 1.000 | False | False | 0.044 | no move |

## Step 6 · Recommendation

**Toyota should ally with (and take a minority stake in) Aulton, a Challenger that brings battery swapping technology (317 new families in 2021-2022, the largest holder of the area since 2018).** Deal: equity alliance (alliance contract + minority stake). Gap areas: Battery swapping. Eligible firms: AULTON, CATL.

| firm | fit | gap_families | gap_quality | gap_contribution | eligible | group |
|---|---|---|---|---|---|---|
| AULTON | 0.964 | 317 | 85.882 | 272.245 | True | Challenger |
| CATL | 0.509 | 87 | 96.007 | 83.526 | True | Visionary |
| GEELY | 0.231 | 43 | 96.537 | 41.511 | False | Niche player |
| HONDA MOTOR | 0.232 | 41 | 87.569 | 35.903 | False | Challenger |
| STATE GRID (CN) | 0.079 | 32 | 110.569 | 35.382 | False | Visionary |
| HYUNDAI MOTOR | 0.080 | 23 | 108.810 | 25.026 | False | Leader |
| VOLKSWAGEN GROUP | 0.046 | 12 | 74.629 | 8.956 | False | Challenger |
| CHINA SOUTHERN POWER GRID | 0.057 | 6 | 101.667 | 6.100 | False | Visionary |
| HUAWEI | 0.034 | 5 | 101.085 | 5.054 | False | Challenger |
| MERCEDES-BENZ GROUP | 0.044 | 6 | 83.599 | 5.016 | False | Niche player |
| FORD MOTOR | 0.027 | 4 | 101.107 | 4.044 | False | Visionary |

Choice under other rules:

| rule | ranked_by | pick | firms_compared | basis |
|---|---|---|---|---|
| fit >= 50% | gap contribution | AULTON | 2 | size |
| fit >= 40% | gap contribution | AULTON | 2 | size |
| fit >= 60% | gap contribution | AULTON | 1 | size |
| fit >= 50% | gap quality only | CATL | 2 | quality |
| fit >= 40% | gap quality only | CATL | 2 | quality |
| fit >= 60% | gap quality only | AULTON | 1 | quality |
| fit >= 50% | gap families only | AULTON | 2 | size |
| fit >= 50% | share of the gap | AULTON | 2 | size |
| no fit threshold (at least 10 gap families) | gap quality only | STATE GRID (CN) | 7 | quality |
| no fit threshold | gap contribution | AULTON | 11 | size |
| looser gap (areas growing at least 95% as fast as the sector), fit >= 50% | gap contribution | AULTON | 9 | looser gap |
| looser gap (areas growing at least 95% as fast as the sector), fit >= 50% | gap quality only | HYUNDAI MOTOR | 9 | looser gap |

Profiled firms (VRIO and the measured risks):

| firm | core_area | rank_in_core_area | credit_share_in_core_area | holders_of_core_area | specialisation_in_core_area | years_active_in_core_area | citation_share_in_core_area | family_share_in_core_area | gap_quality | value | rarity | imitability | organization | vrio_verdict | acquirer_knows_target | target_knows_acquirer | first_filed_in_cn | filed_outside_cn | deal |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| AULTON | Battery swapping | 1 | 0.123 | 1790 | 7.222 | 7 | 0.081 | 0.086 | 85.882 | partly | yes | partly | partly | competitive advantage, not proven sustained (partly: value, imitability, organization) | 0.442 | 0.185 | 0.927 | 0.080 | equity alliance (alliance contract + minority stake) |
| CATL | Battery swapping | 5 | 0.018 | 1790 | 3.354 | 2 | 0.000 | 0.000 | 96.007 | partly | partly | no | not assessed | temporary advantage | 0.633 | 0.216 | 0.438 | 0.641 | joint venture |

Toyota's map, AS-IS and the TO-BE scenario (portfolios combined):

| area | specialisation | position | appropriability | relative_growth | role | stance | client_rank | position_to_be | appropriability_to_be |
|---|---|---|---|---|---|---|---|---|---|
| Charging stations and DC fast charging | 0.863 | 0.024 | 3.031 | 0.980 | thin, slower | non-core generic | 2 | 0.032 | 2.776 |
| Plugs, connectors and cables | 0.902 | 0.025 | 2.989 | 0.973 | thin, slower | non-core specialised | 2 | 0.027 | 2.964 |
| Smart charging and grid control | 1.945 | 0.053 | 2.889 | 1.368 | strength | core | 1 | 0.056 | 2.864 |
| Vehicle identification, data and payment | 2.376 | 0.065 | 2.676 | 1.113 | strength | core | 1 | 0.068 | 2.633 |
| Battery swapping | 0.563 | 0.015 | 2.500 | 2.383 | gap to close | non-core specialised | 7 | 0.145 | 1.551 |
| On-board chargers and converters | 1.514 | 0.042 | 3.150 | 0.868 | strength | core | 3 | 0.042 | 3.150 |
| Wireless (inductive) charging | 1.765 | 0.049 | 2.898 | 0.590 | strength | core | 1 | 0.049 | 2.898 |
| Station storage and renewables | 1.251 | 0.034 | 2.942 | 1.069 | strength | core | 1 | 0.036 | 2.957 |
| Automatic connection and positioning | 1.255 | 0.035 | 2.806 | 0.907 | strength | core | 2 | 0.038 | 2.865 |
| Charging methods (general) | 1.507 | 0.041 | 3.059 | 0.582 | strength | core | 2 | 0.043 | 3.039 |
| Vehicle-to-grid | 3.878 | 0.107 | 2.829 | 1.220 | strength | core | 1 | 0.107 | 2.829 |

