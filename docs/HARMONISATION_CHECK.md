# Harmonisation check

A hand check of the applicant names of the sector, run on the PROD Step 0 outputs
(`outputs/step0/sector_family_applicants.csv`, same sector and same name rules), complete years
2000–2022, fractional counting. Every rule it produced is in `src/harmonise.py`, with its reason in a comment, and
tested in `tests/test_harmonise.py`. The resulting ranking is `outputs/step0/applicants_top30.csv`; every merged
name is listed in `outputs/step0/applicant_name_merges.csv`.

## What was checked

1. **Companies still split across several names.** For about 90 large firms in the sector
   (carmakers, suppliers, grid companies, charging firms, universities), every harmonised name
   containing the firm's name was listed and read by hand.
2. **Legal forms the cleaning missed.** Names still ending in a legal form after legal-form removal.
3. **Names in other alphabets.** Applicant names written in Chinese, Japanese or Korean.

## What was found and changed

| Problem | Example | Fix in `src/harmonise.py` |
|---|---|---|
| Same company, several spellings | AULTON NEW ENERGY AUTOMOTIVE TECHNOLOGY / ... AUTOMOBILE TECHNOLOGY / ... TECHNAOLOGY | group rule `AULTON` |
| Renamed company | NEXTEV → NIO (2016), Weilai = NIO in Chinese; TESLA MOTORS → TESLA | group rules `NIO`, `TESLA` |
| Wholly or majority-owned subsidiaries | HUAWEI DIGITAL POWER, NINGDE CONTEMPORARY AMPEREX (CATL), ABB E-MOBILITY, NARI (State Grid), DONGFENG LIUZHOU, SHANGHAI DIANBA (Aulton), the provincial grids of China Southern Power Grid | group rules, each with its ownership reason in a comment |
| Dotted legal forms not removed | RENAULT S.A.S., ENEL X S.R.L. | single letters that spell a legal form are joined (S A S → SAS) and removed |
| Translated legal forms | TDK JOINT STOCK AGENCY (= kabushiki kaisha) | multi-word legal forms removed |
| Chinese, Japanese and Korean legal forms | ABB电动交通有限公司, RWE股份公司 | 有限公司, 股份公司... removed |
| Names in Chinese script | 奥迪 (Audi), 保时捷 (Porsche), 宝马 (BMW), 福特全球技术 (Ford Global Technologies) | Chinese/Japanese/Korean names of the large groups added to their rules |
| Full-width letters | ＴＤＫ, ＡＵＬＴＯＮ | Unicode NFKC normalisation |
| Dongfeng never merged | the joint-venture rule `DONGFENG` caught Dongfeng's own companies too | JV rule narrowed to Dongfeng's real JVs (Dongfeng Nissan, Honda, Peugeot...) |

**Names in other alphabets.** Letters of every alphabet are kept: removing non-Latin letters would
erase the applicant name of about 1,900 families written in Chinese, Japanese or Korean.

**Errors caught while writing the rules** (each one is a test in `tests/test_harmonise.py`):
inventors whose surname is a firm (HONDA MASAKATSU, BOSCH ANDREAS), firms that are no longer
owned by the group (Siemens Energy, ABB Power Grids = Hitachi Energy, Renault Trucks = AB Volvo,
Guodian NARI), unrelated firms with the same word (Nantong Huawei, Changan Minsheng logistics),
and 充电装置 ("charging device"), which contains the Chinese name of Denso.

## Effect on the ranking

The largest incumbents (Toyota, Volkswagen, State Grid, Hyundai, Ford, Honda, Mercedes-Benz, Bosch, BMW) barely move,
so the incumbents story does not depend on the rules. The firms that move most are those whose names were split
across subsidiaries, renamed entities or scripts: Aulton (with Shanghai Dianba), NIO, CATL, Huawei, ABB, Dongfeng and
China Southern Power Grid. Several of them are emerging players of Step 2, so without these rules the screen would
have missed them. Battery swapping, the fastest-growing technology area, is led by Aulton far ahead of the next
holders (Step 6, `client_technology_map.csv`, `top_holders`).

## Still to check by hand (left separate on purpose)

| Case | Why it is not merged |
|---|---|
| OLD NEW ENERGY AUTOMOBILE SCIENCE AND TECHNOLOGY | 90 families of 2017-2020, 49 of them co-filed with Aulton, active in battery swapping: possibly a translated name of Aulton's Chinese entity (奥动新能源汽车科技). Not merged until the name is confirmed on one of its publications; merging it would raise Aulton's share of battery swapping |
| ZHEJIANG JIZHI NEW ENERGY AUTOMOBILE TECHNOLOGY | active in battery swapping; every one of its families is co-filed with Geely, so merging it into Geely would change nothing |
| Mitsubishi Electric / Motors / Heavy Industries | separate companies (keiretsu, no majority owner) |
| Samsung Electronics / Samsung SDI | Samsung Electronics owns about 20% of SDI |
| LG Electronics / LG Innotek | LG Electronics owns about 40% of Innotek |
| Hitachi / Hitachi Astemo / Hitachi Energy | ownership changed in 2022–2023 |
| Continental Automotive | spun off as Aumovio in 2025 |
| Delphi Technologies / Aptiv | Delphi split in 2017; Delphi Technologies is BorgWarner since 2020 |
| Sumitomo Electric / Sumitomo Wiring Systems | to confirm the ownership share |
| Universities with similar names (Harbin Institute of Technology / Harbin University of Science and Technology) | different universities |

`python src/01_extract.py` and `python src/02_clean.py` on PROD give the official numbers;
`outputs/step0/applicant_name_merges.csv` lists every merged name.
