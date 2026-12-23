# PEST table for the deck (Step 2, mandatory)

Team 09 · EV charging systems · client: Toyota. The deck's PEST table, one line per force, with what it means for
Toyota. Numbers come from `outputs/step2/pest/pest_matrix.csv` (the `factor_id` is given, so every number can be
traced to its local, SHA-256-checked source) or, where marked *desk research*, from the public source cited.
External evidence is context: its dates differ from the patent window and it does not explain the patent trends
causally (`outputs/step2/pest/READING_GUIDE.md`).

## Political

| Force | Evidence | What it means for Toyota | Source |
|---|---|---|---|
| EU charging mandate | AFIR: at least 1.3 kW of public charging power per registered battery-electric car (0.8 kW per plug-in hybrid), plus distance targets on the TEN-T network | Public charging in Europe is mandated infrastructure built by operators: generic for Toyota, to buy from the market or join (as with IONNA in North America) | `P1`; `data/external/online_sources/EC_AFIR/` |
| Public money for charging | Reported charging commitments (IEA tracker, page updated Sept 2024): United States 13.3 bn USD, Germany 6.6, United Kingdom 1.7, Spain 1.4, China 1.3 | Western support goes to plug charging; China steers through standards and pilots rather than tracked spending (next line) | `P_FIN_*` |
| China backs battery swapping | Purchase-subsidy carve-out for swap models (2020); MIIT pilots in 11 cities for 1,000+ swap stations and 100,000 swap EVs (Oct 2021); first national swap standards | Swapping is a China-specific window: it is why the gap matters for Toyota's Chinese joint ventures (FAW Toyota, GAC Toyota) | *desk research*: MERICS (May 2022); Caixin (29 Oct 2021); `config/recommendation.yaml` |
| Japan, the home market | METI guidelines (Oct 2023): 300,000 charging outlets by 2030, including 30,000 public fast chargers; all new passenger cars electrified by 2035 (hybrids included) | Japan electrifies through hybrids and plug charging, with no swapping push: keep swapping as a China strategy | *desk research*: METI press release, 18 Oct 2023 (https://www.meti.go.jp/english/press/2023/1018_002.html) |

## Economic

| Force | Evidence | What it means for Toyota | Source |
|---|---|---|---|
| Demand for charging | 21 million plug-in cars sold worldwide in 2025; 75 million on the road | A large and growing installed base needs charging: the sector grows 16.4% a year in families (2010-2022, Step 1) | `E1`, `E2` |
| Price of electricity | Non-household electricity, band IC, excluding VAT, 2026-S1: 0.13 EUR/kWh (Spain) to 0.23 (Italy); Germany 0.21, Netherlands 0.20, France 0.16 | Charging margins and the value of smart charging and vehicle-to-grid depend on local prices: these are Toyota's strongest patent areas (Step 6) | `E_PRICE_*` |

## Social

| Force | Evidence | What it means for Toyota | Source |
|---|---|---|---|
| Adoption | Plug-in cars were 25% of new car sales worldwide in 2025; 11 plug-in cars and vans per public charging point | Adoption is mainstream in some markets, but public charging is still thin per vehicle | `S1`, `S2` |
| Charging anxiety (England) | Dec 2023: 73% think there are not enough chargers (75% in June 2021); 66% see slow recharging as a disadvantage (63%) | Time to recharge and availability are the barriers: fast charging and, in fleets, swapping answer them | `S_EN_SHORTAGE_BELIEF`, `S_EN_SLOW_CHARGE_BELIEF` |
| Cooling interest (United States) | March 2026: 32% of US adults likely to consider an EV next (39% in April 2021); 53% unlikely (46%) | US demand is softening: Toyota's plug strategy there (NACS inlet, IONNA) needs no new bet | `S_US_EV_CONSIDER`, `S_US_EV_NOT_CONSIDER` |

## Technological

| Force | Evidence | What it means for Toyota | Source |
|---|---|---|---|
| Faster public charging | 38% of public charging points are fast or ultrafast (2025); 4.4 kW of public capacity per plug-in vehicle | Power and heat move to the station: cooling of charging equipment is the fastest-growing subgroup in patents (4.0 times the sector's growth) | `T1`, `T2`; `outputs/step2/q3_subfield_growth.csv` |
| Swapping takes off in patents | Battery-swapping families grow 2.4 times faster than the sector (677 to 4,330 families, 2013-2017 to 2018-2022) | The one fast-growing area where Toyota is thin: the gap of Step 6 | `outputs/step6/client_technology_map.csv` |
| The plug becomes a standard | Toyota's 2026 BEVs carry the NACS (Tesla) inlet | The plug is converging to a standard in North America: connector IP differentiates less; smart charging and vehicle-to-grid (where Toyota leads) differentiate more | *desk research*: Toyota press releases (`config/recommendation.yaml`) |
