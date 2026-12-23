"""Step 6 · Matching the client's needs: every rule of src/strategy.py on hand-computed examples, and an end-to-end
run of src/07_recommendation.py on a small invented sector whose answer is known in advance.

Run from the project root:  python -m unittest tests.test_step6 -v
"""
import contextlib
import hashlib
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / "src"))
import strategy as st  # noqa: E402

MAPPING = {"Swap": ["B60L53/80"], "V2G": ["B60L 55/00"], "Plugs": ["B60L53/16"]}


def cpc_rows(rows):
    return pd.DataFrame(rows, columns=["docdb_family_id", "cpc_class_symbol"])


class AreaTests(unittest.TestCase):
    def test_codes_are_mapped_to_areas_and_unmapped_sector_codes_are_reported(self):
        cpc = cpc_rows([(1, "B60L  53/80"), (1, "H01M10/44"), (2, "B60L55/00"), (3, "B60L53/99"), (2, "B60L55/00")])
        areas, unmapped = st.family_areas(cpc, MAPPING)
        self.assertEqual(sorted(map(tuple, areas.to_numpy().tolist())), [(1, "Swap"), (2, "V2G")])
        self.assertEqual(unmapped, ["B60L53/99"])                  # a sector code no area claims: the script stops

    def test_the_config_maps_every_sector_code_exactly_once(self):
        cfg = yaml.safe_load((PROJECT / "config/recommendation.yaml").read_text())["recommendation"]
        codes = [c.replace(" ", "") for spec in cfg["areas"].values() for c in spec["codes"]]
        self.assertEqual(len(codes), len(set(codes)))
        self.assertEqual(set(codes), set(st.CPC_TITLES))           # the 43 subgroups of B60L 53 and B60L 55

    def test_growth_relative_to_the_sector(self):
        # past 2010-2011: 2 Swap families of 10 in the sector; recent 2012-2013: 8 Swap families of 20
        prio = pd.Series([2010] * 5 + [2011] * 5 + [2012] * 10 + [2013] * 10, index=range(30))
        areas = pd.DataFrame({"docdb_family_id": [0, 5] + list(range(10, 18)), "area": "Swap"})
        g = st.area_growth(areas, prio, (2010, 2011), (2012, 2013))
        # Swap x4, sector x2 -> relative growth 2
        self.assertEqual((g.loc["Swap", "families_past"], g.loc["Swap", "families_recent"]), (2, 8))
        self.assertAlmostEqual(g.loc["Swap", "relative_growth"], 2.0)
        self.assertAlmostEqual(g.loc["Swap", "growth_pct"], 300.0)

    def test_specialisation_and_position(self):
        prio = pd.Series(2020, index=range(10))
        areas = pd.DataFrame({"docdb_family_id": range(10), "area": ["Swap"] * 2 + ["V2G"] * 8})
        spec = st.specialisation(areas, [0, 2, 3, 4], (2020, 2020), prio)
        # portfolio: 1 of 4 in Swap (25%) vs sector 20% -> 1.25; 3 of 4 in V2G (75%) vs 80% -> 0.9375
        self.assertAlmostEqual(spec["Swap"], 1.25)
        self.assertAlmostEqual(spec["V2G"], 0.9375)
        pos = st.position(areas, [0, 2, 3, 4], (2020, 2020), prio)
        self.assertAlmostEqual(pos["Swap"], 0.5)                   # 1 of the 2 Swap families
        self.assertAlmostEqual(pos["V2G"], 3 / 8)

    def test_granted_offices_leave_out_pct_requests_and_ep_translations(self):
        members = pd.DataFrame({"appln_id": range(6), "docdb_family_id": [1, 1, 1, 1, 2, 2],
                                "appln_auth": ["CN", "US", "WO", "DE", "CN", "JP"],
                                "appln_kind": ["A", "A", "W", "T", "A", "A"],
                                "granted": ["Y", "Y", "Y", "Y", "N", "N"]})
        offices = st.granted_offices(members)
        self.assertEqual(offices.to_dict(), {1: 2})                # CN and US; WO and the DE translation do not count

    def test_rank_in_an_area_breaks_ties_by_name(self):
        prio = pd.Series(2020, index=range(3))
        areas = pd.DataFrame({"docdb_family_id": range(3), "area": "Swap"})
        links = pd.DataFrame({"docdb_family_id": [0, 1, 2], "firm": ["C", "B", "A"], "share": [1.0, 1.0, 1.0]})
        ranks = {f: st.firm_rank_in_area(areas, links, (2020, 2020), prio, f, "Swap")[0] for f in "ABC"}
        self.assertEqual(ranks, {"A": 1, "B": 2, "C": 3})          # equal credits: alphabetical, whatever the sort

    def test_concentration_and_rank_in_an_area(self):
        prio = pd.Series(2020, index=range(4))
        areas = pd.DataFrame({"docdb_family_id": range(4), "area": "Swap"})
        links = pd.DataFrame({"docdb_family_id": [0, 1, 2, 3, 3], "firm": ["A", "A", "B", "C", "A"],
                              "share": [1, 1, 1, 0.5, 0.5]})
        c = st.area_concentration(areas, links, (2020, 2020), prio, top=2)
        # credits: A 2.5, B 1, C 0.5 of 4
        self.assertAlmostEqual(c.loc["Swap", "cr4"], 3.5 / 4)
        self.assertAlmostEqual(c.loc["Swap", "hhi"], (2.5 / 4) ** 2 + (1 / 4) ** 2 + (0.5 / 4) ** 2)
        self.assertEqual(c.loc["Swap", "active_applicants"], 3)
        self.assertEqual(st.firm_rank_in_area(areas, links, (2020, 2020), prio, "B", "Swap"), (2, 0.25, 3))
        rank, share, holders = st.firm_rank_in_area(areas, links, (2020, 2020), prio, "Z", "Swap")
        self.assertTrue(np.isnan(rank))


class ChooseTests(unittest.TestCase):
    def test_stance_core_specialised_generic(self):
        self.assertEqual(st.stance(1.2, "infrastructure", 0.0, 0.25), "core")
        self.assertEqual(st.stance(0.5, "interface", 0.0, 0.25), "non-core specialised")
        self.assertEqual(st.stance(0.5, "infrastructure", 0.30, 0.25), "non-core specialised")   # few suppliers
        self.assertEqual(st.stance(0.5, "infrastructure", 0.10, 0.25), "non-core generic")

    def test_role_in_the_as_is_to_be_plan(self):
        self.assertEqual(st.client_role(1.0, 0.5), "strength")
        self.assertEqual(st.client_role(0.6, 1.5), "gap to close")
        self.assertEqual(st.client_role(0.6, 1.0), "thin, slower")

    def test_fit_quality_and_the_choice(self):
        prio = pd.Series(2021, index=range(1, 9))
        areas = pd.DataFrame({"docdb_family_id": range(1, 9),
                              "area": ["Swap", "Swap", "Swap", "V2G", "Swap", "V2G", "V2G", "Swap"]})
        links = pd.DataFrame({"docdb_family_id": [1, 2, 3, 4, 5, 6, 7, 8],
                              "firm": ["A", "A", "A", "A", "B", "B", "T", "C"], "share": 1.0})
        quality = pd.Series([0.2, 0.2, 0.2, 0.6, 0.8, 0.6, 0.6, 0.4], index=range(1, 9))   # mean 0.45
        fit = st.candidate_fit(areas, prio, links, ["T", "A", "B", "C"], "T", ["Swap"], (2020, 2022), quality)
        self.assertNotIn("T", fit.index)                           # the client is never a candidate
        self.assertAlmostEqual(fit.loc["A", "fit"], 0.75)
        self.assertAlmostEqual(fit.loc["A", "gap_quality"], 100 * 0.2 / 0.45)
        self.assertAlmostEqual(fit.loc["A", "gap_contribution"], 3 * 0.2 / 0.45)
        self.assertAlmostEqual(fit.loc["B", "fit"], 0.5)
        self.assertAlmostEqual(fit.loc["A", "share_of_gap"], 3 / 5)
        pick, table = st.choose(fit, 0.5, pd.Series({"A": 90.0, "B": 120.0, "C": 100.0}))
        # A adds 1.33 quality-weighted families to the gap, C 0.89, B 1.78 -> B (fit exactly 0.5 is eligible)
        self.assertEqual(pick, "B")
        self.assertEqual(list(table.index[:3]), ["B", "A", "C"])
        pick, _ = st.choose(fit, 0.8, pd.Series({"A": 90.0, "B": 120.0, "C": 100.0}))
        self.assertEqual(pick, "C")                                # only C has all its new families in the gap
        with self.assertRaises(ValueError):
            st.choose(fit, 1.01, pd.Series(dtype=float))

    def test_to_be_adds_the_target_to_the_client(self):
        prio = pd.Series(2020, index=range(1, 7))
        areas = pd.DataFrame({"docdb_family_id": range(1, 7), "area": ["Swap"] * 4 + ["V2G"] * 2})
        offices = pd.Series({1: 4, 2: 1, 3: 1})
        out = st.to_be(areas, prio, [1, 5], [2, 3], (2020, 2020), (2020, 2020), offices)
        self.assertEqual(out.loc["Swap", "families_recent_to_be"], 3)
        self.assertAlmostEqual(out.loc["Swap", "position_to_be"], 0.75)
        self.assertAlmostEqual(out.loc["Swap", "appropriability_to_be"], 2.0)   # (4 + 1 + 1) / 3
        self.assertAlmostEqual(out.loc["V2G", "position_to_be"], 0.5)


class ExplainTests(unittest.TestCase):
    def test_vrio_from_patents(self):
        a = st.vrio_from_patents(2.1, 90, 1, 3, 10, 7, 6, 0.08, 0.09)
        self.assertEqual(a, {"value": "partly", "rarity": "yes", "imitability": "partly"})
        a = st.vrio_from_patents(0.8, 95, 12, 3, 10, 3, 6, 0.05, 0.02)
        self.assertEqual(a, {"value": "no", "rarity": "no", "imitability": "partly"})
        a = st.vrio_from_patents(1.0, 100, 5, 3, 10, 6, 6, 0.10, 0.10)
        self.assertEqual(a, {"value": "yes", "rarity": "partly", "imitability": "yes"})

    def test_vrio_verdict_chain(self):
        yes = dict.fromkeys(st.VRIO, "yes")
        self.assertEqual(st.vrio_verdict(yes), "sustained competitive advantage")
        self.assertEqual(st.vrio_verdict({**yes, "rarity": "no"}), "competitive parity")
        self.assertEqual(st.vrio_verdict({**yes, "value": "no", "rarity": "no"}), "competitive disadvantage")
        self.assertEqual(st.vrio_verdict({**yes, "imitability": "no"}), "temporary advantage")
        self.assertEqual(st.vrio_verdict({**yes, "organization": "no"}), "advantage left unexploited")
        self.assertEqual(st.vrio_verdict({**yes, "value": "partly"}),
                         "competitive advantage, not proven sustained (partly: value)")
        self.assertEqual(st.vrio_verdict({**yes, "organization": None}), "not assessed (organization)")

    def test_yaml_yes_and_no_are_read_as_answers(self):
        self.assertEqual(st.normalise_answer(True), "yes")
        self.assertEqual(st.normalise_answer(False), "no")
        self.assertEqual(st.normalise_answer(" Partly "), "partly")
        with self.assertRaises(ValueError):
            st.normalise_answer("maybe")

    def test_persistence_family_share_and_citation_share(self):
        prio = pd.Series({1: 2015, 2: 2016, 3: 2016, 4: 2017, 5: 2017})
        areas = pd.DataFrame({"docdb_family_id": [1, 2, 3, 4, 5], "area": "Swap"})
        self.assertEqual(st.persistence(areas, prio, {1, 2, 3}, "Swap", (2015, 2017)), 2)
        self.assertAlmostEqual(st.family_share(areas, prio, {1, 2}, "Swap", (2015, 2017)), 0.4)
        citations = pd.DataFrame({"citing_family": [9, 9, 9, 1, 8], "cited_family": [1, 2, 4, 1, 5],
                                  "citing_year": [2016, 2017, 2025, 2016, 2018]})
        # counted: 9->1 (lag 1), 9->2 (lag 1), 8->5 (lag 1); 9->4 is too late, 1->1 is a self-citation
        self.assertAlmostEqual(st.citation_share(citations, areas, prio, {1, 2}, "Swap", (2015, 2017), 3), 2 / 3)

    def test_overlap_and_the_integration_paradox(self):
        cpc = cpc_rows([(1, "B60L53/16"), (1, "H02J7/00"), (2, "B60L53/80"), (2, "H02J7/00"), (2, "Y02T10/70"),
                        (3, "G06Q50/06")])
        prio = pd.Series(2020, index=[1, 2, 3])
        o = st.overlap(cpc, prio, [1], [2, 3], (2020, 2020))
        # client groups {B60L53, H02J7}; target {B60L53, H02J7, G06Q50} (Y02T10 is an indexing code)
        self.assertEqual((o["client_groups"], o["target_groups"], o["common_groups"]), (2, 3, 2))
        self.assertAlmostEqual(o["acquirer_knows_target"], 2 / 3)
        self.assertAlmostEqual(o["target_knows_acquirer"], 1.0)
        self.assertIn("HP - Compaq", st.overlap_cell(2 / 3, 1.0))
        self.assertIn("Nvidia - Mellanox", st.overlap_cell(0.46, 0.19))
        self.assertIn("Cisco - Linksys", st.overlap_cell(0.7, 0.25))
        self.assertIn("Lenovo - IBM PC", st.overlap_cell(0.2, 0.8))
        citations = pd.DataFrame({"citing_family": [1, 2, 3, 1], "cited_family": [2, 1, 1, 1]})
        self.assertEqual(st.cross_citations(citations, [1], [2, 3]), {"client_cites_target": 1, "target_cites_client": 2})


class RecommendTests(unittest.TestCase):
    def test_core_is_owned_specialised_is_shared_generic_is_bought(self):
        self.assertEqual(st.deal_form("core", "Visionary", True)[0], "acquisition")
        self.assertEqual(st.deal_form("core", "Leader", False)[0], "joint venture")
        self.assertEqual(st.deal_form("non-core generic", "Visionary", True)[0], "buying off the shelf")
        self.assertEqual(st.deal_form("non-core specialised", "Visionary", True)[:2],
                         ("corporate venturing (minority stake)", "option to acquire"))
        self.assertEqual(st.deal_form("non-core specialised", "Visionary", False)[0], "joint venture")
        self.assertEqual(st.deal_form("non-core specialised", "Challenger", True)[:2],
                         ("alliance (contract)", "corporate venturing (minority stake)"))
        self.assertEqual(st.deal_form("non-core specialised", "Leader", False)[:2], ("alliance (contract)", ""))
        self.assertEqual(st.deal_form("non-core specialised", "Niche player", True)[0], "co-development")
        self.assertEqual(st.deal_form("non-core specialised", "future only", True)[0],
                         "corporate venturing (minority stake)")
        for move in {st.deal_form(s, g, b)[0] for s in st.STANCES for g in ("Leader", "Challenger", "Visionary",
                     "Niche player", "future only") for b in (True, False)}:
            self.assertIn(move, st.MODES)                          # every move has a place on the speed chart

    def test_an_alliance_with_a_minority_stake_is_an_equity_alliance(self):
        self.assertEqual(st.deal_name("alliance (contract)", "corporate venturing (minority stake)"),
                         "equity alliance (alliance contract + minority stake)")
        self.assertEqual(st.deal_name("alliance (contract)", ""), "alliance (contract)")
        self.assertEqual(st.deal_name("corporate venturing (minority stake)", "option to acquire"),
                         "corporate venturing (minority stake), with an option to acquire")

    def test_the_recommendation_sentence(self):
        s = st.recommendation_sentence("Toyota", "alliance (contract)", "corporate venturing (minority stake)",
                                       "Aulton", "Challenger", "battery swapping technology")
        self.assertEqual(s, "Toyota should ally with (and take a minority stake in) Aulton, a Challenger that brings "
                            "battery swapping technology.")
        s = st.recommendation_sentence("Toyota", "acquisition", "", "X", "Visionary", "y")
        self.assertEqual(s, "Toyota should acquire X, a Visionary that brings y.")


# ================================================================ end to end, on an invented sector

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def build_world(out):
    """2012-2022. Toyota files in vehicle-to-grid and wireless charging; the sector's connectors are flat; battery
    swapping jumps from 2 to 20 families a year in 2018, mostly by Aulton (and NIO): Toyota's only fast-growing gap."""
    fams, links, cpc, members, apps = [], [], [], [], []
    fid = 1000

    def add(year, firm, code, office, granted="Y"):
        nonlocal fid
        fid += 1
        fams.append((fid, year, year + 1))
        links.append((fid, year, firm, 1.0))
        cpc.append((fid, code))
        members.append((fid * 10, fid, office, "A", granted))
        apps.append((fid * 10, fid, office, f"{year}-03-01", f"{year + 1}-09-01"))
        return fid

    for year in range(2012, 2023):
        for _ in range(10):
            add(year, "TOYOTA MOTOR", "B60L55/00", "JP")
        for _ in range(5):
            add(year, "TOYOTA MOTOR", "B60L53/12", "US")
        for i in range(20):
            add(year, f"OTHER {i % 7}", "B60L53/16", "DE")
        for _ in range(5):
            add(year, "HONDA MOTOR", "B60L55/00", "JP")
        swap = [("AULTON", 15), ("NIO", 3), ("TOYOTA MOTOR", 1), ("OTHER 1", 1)] if year >= 2018 else \
            [("AULTON", 1), ("OTHER 2", 1)]
        for firm, n in swap:
            for _ in range(n):
                add(year, firm, "B60L53/80", "CN")
    families = pd.DataFrame(fams, columns=["docdb_family_id", "priority_year", "first_publn_year"])
    links = pd.DataFrame(links, columns=["family_id", "year", "applicant", "share"])
    cpc = pd.DataFrame(cpc, columns=["docdb_family_id", "cpc_class_symbol"])
    members = pd.DataFrame(members, columns=["appln_id", "docdb_family_id", "appln_auth", "appln_kind", "granted"])
    apps = pd.DataFrame(apps, columns=["appln_id", "docdb_family_id", "appln_auth", "appln_filing_date",
                                       "earliest_publn_date"])
    aulton = links.loc[links.applicant == "AULTON", "family_id"].to_list()
    citations = pd.DataFrame({"citing_family": aulton[-5:], "cited_family": aulton[:5],
                              "citing_year": families.set_index("docdb_family_id").priority_year
                              .reindex(aulton[:5]).to_numpy() + 1})
    for step, tables in (("step3", {"families": families, "members": members, "citations": citations}),
                         ("step4", {"cpc": cpc, "apps": apps})):
        folder = out / step / "cache"
        folder.mkdir(parents=True)
        for name, table in tables.items():
            table.to_pickle(folder / f"{name}.pkl")
        manifest = {"created_utc": "test", "cache_sha256": {f"{n}.pkl": sha(folder / f"{n}.pkl") for n in tables}}
        (folder / "extract_manifest.json").write_text(json.dumps(manifest))
    (out / "step0").mkdir()
    links.to_csv(out / "step0/sector_family_applicants.csv", index=False)
    (out / "step0/handoff_manifest.json").write_text(json.dumps(
        {"applicants_sha256": sha(out / "step0/sector_family_applicants.csv")}))
    firms = ["TOYOTA MOTOR", "AULTON", "NIO", "HONDA MOTOR"]
    (out / "step5").mkdir()
    pd.DataFrame({"group": ["client", "Challenger", "Challenger", "Leader"], "buyable": [False, True, False, False],
                  "stability": [np.nan, 0.9, 0.7, 1.0], "present_score": [90, 74, 72, 85],
                  "future_score": [120, 92, 98, 107]}, index=pd.Index(firms, name="firm")).to_csv(
        out / "step5/magic_quadrant.csv")
    pd.DataFrame({"influence": [1.4, 2.1, 2.0, 1.5]}, index=pd.Index(firms, name="firm")).to_csv(
        out / "step3/present_score.csv")
    pd.DataFrame({"future_score": [120, 92, 98, 107]}, index=pd.Index(firms, name="firm")).to_csv(
        out / "step4/future_score.csv")
    newest = links[links.year >= 2020].rename(columns={"family_id": "docdb_family_id", "applicant": "owners"})
    newest = newest.assign(p_model=np.where(newest.owners.eq("AULTON"), 0.4, 0.5), n_inventors=3.0, new_pair=0)
    newest.set_index("docdb_family_id")[["owners", "p_model", "n_inventors", "new_pair"]].to_csv(
        out / "step4/newest_families_of_the_firms.csv")
    (out / "step4/score_manifest.json").write_text(json.dumps({"winner": "model"}))
    (out / "step2").mkdir()
    pd.DataFrame({"clean_name": firms, "first_year": [2000, 2012, 2018, 2012]}).to_csv(
        out / "step2/q2_applicant_summary.csv", index=False)
    pd.DataFrame({"cpc_subgroup": ["B60L53/80", "B60L53/16", "B60L55/00", "B60L53/12"],
                  "growth_status": "comparable_base", "relative_growth_index": [7.0, 0.7, 0.7, 0.7]}).to_csv(
        out / "step2/q3_subfield_growth.csv", index=False)
    (out / "step1").mkdir()
    pd.DataFrame({"level": ["family", "family"], "scope": ["EV Charging Systems", "all patents"],
                  "base year": [2010, 2010], "CAGR (%)": [16.4, 6.2]}).to_csv(out / "step1/growth_by_base_year.csv",
                                                                             index=False)


class EndToEndTests(unittest.TestCase):
    def test_step6_on_an_invented_sector(self):
        names = ("settings", "strategy", "future_indicators", "present_indicators", "quadrant", "07_recommendation")
        saved = {name: sys.modules.get(name) for name in names}
        try:
            with tempfile.TemporaryDirectory(prefix="team09-step6-") as folder:
                copy = Path(folder) / "project"
                shutil.copytree(PROJECT, copy, ignore=shutil.ignore_patterns("__pycache__", "outputs", ".git"))
                build_world(copy / "outputs")
                for name in names:
                    sys.modules.pop(name, None)
                sys.path.insert(0, str(copy / "src"))
                import importlib
                step6 = importlib.import_module("07_recommendation")
                out = io.StringIO()
                with contextlib.redirect_stdout(out):
                    step6.main()
                sys.path.remove(str(copy / "src"))
                result = copy / "outputs/step6"
                cmap = pd.read_csv(result / "client_technology_map.csv", index_col=0)
                self.assertEqual(list(cmap.index[cmap.role == "gap to close"]), ["Battery swapping"])
                self.assertEqual(cmap.loc["Vehicle-to-grid", "role"], "strength")
                self.assertEqual(cmap.loc["Plugs, connectors and cables", "role"], "thin, slower")
                self.assertEqual(cmap.loc["Battery swapping", "stance"], "non-core specialised")
                # Toyota holds 5 of the 100 swapping families of 2018-2022; with Aulton's 75, 80 of 100
                self.assertAlmostEqual(cmap.loc["Battery swapping", "position"], 0.05)
                self.assertAlmostEqual(cmap.loc["Battery swapping", "position_to_be"], 0.80)
                fit = pd.read_csv(result / "candidate_fit.csv", index_col=0)
                self.assertEqual(fit.index[0], "AULTON")
                self.assertEqual(set(fit.index[fit.eligible]), {"AULTON", "NIO"})
                profiles = pd.read_csv(result / "target_profiles.csv", index_col=0)
                self.assertEqual(profiles.loc["AULTON", "rank_in_core_area"], 1)
                self.assertEqual(profiles.loc["AULTON", "rarity"], "yes")
                self.assertEqual(profiles.loc["NIO", "organization"], "yes")       # YAML yes, not True
                self.assertEqual(profiles.loc["AULTON", "deal_form"], "alliance (contract)")
                self.assertEqual(profiles.loc["AULTON", "deal"], "equity alliance (alliance contract + minority stake)")
                self.assertAlmostEqual(profiles.loc["AULTON", "first_filed_in_cn"], 1.0)
                manifest = json.loads((result / "step6_manifest.json").read_text())
                self.assertEqual(manifest["pick"], "AULTON")
                text = (result / "recommendation.md").read_text()
                self.assertIn("Toyota should ally with (and take a minority stake in) Aulton, a Challenger", text)
                self.assertIn("How is the sector doing overall?", text)
                self.assertIn("Form of the deal: **equity alliance", text)
                # Toyota's rank among the holders of each area comes from the data, not from hand-written text
                self.assertIn("client_rank", cmap.columns)
                self.assertRegex(text, r"Toyota is the largest in \d+ of the \d+ areas \(.*vehicle-to-grid.*\)")
                for name in ("01_client_map_as_is_to_be", "02_candidate_fit", "03_competences", "04_overlap",
                             "05_deal_form", "06_quadrant_recommendation"):
                    self.assertTrue((result / f"{name}.png").is_file(), name)
                if "KEEP_STEP6_OUTPUT" in os.environ:
                    shutil.copytree(result, os.environ["KEEP_STEP6_OUTPUT"], dirs_exist_ok=True)
        finally:
            for name, module in saved.items():
                if module is None:
                    sys.modules.pop(name, None)
                else:
                    sys.modules[name] = module


if __name__ == "__main__":
    unittest.main()
