"""Step 4 · future score: signal checks on hand-computed examples, and an end-to-end run of
'extract' and 'score' against a small synthetic PATSTAT (SQLite), as in test_present_score.py.

Run from the project root:  python -m unittest tests.test_future_score -v
"""
import contextlib
import hashlib
import io
import json
import shutil
import sys
import tempfile
import types
import unittest
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / "src"))
import future_indicators as fi  # noqa: E402


class SignalTests(unittest.TestCase):
    """Family 1: EP filed Jan 2012, WO filed Dec 2012 (first published Jun 2013), US filed 2014 (after).
    Family 2: CN filed 2015, never published."""

    APPS = pd.DataFrame({
        "appln_id": [11, 12, 13, 21],
        "docdb_family_id": [1, 1, 1, 2],
        "appln_auth": ["EP", "WO", "US", "CN"],
        "appln_filing_date": ["2012-01-10", "2012-12-01", "2014-01-01", "2015-01-01"],
        "earliest_publn_date": ["2013-07-01", "2013-06-15", "2015-07-01", "9999-12-31"],
    })

    def setUp(self):
        self.apps = fi.parse_dates(self.APPS)
        self.eligible = fi.filed_by_first_publication(self.apps)

    def test_only_applications_filed_by_the_first_publication_count(self):
        self.assertEqual(sorted(self.eligible.appln_id), [11, 12])
        self.assertTrue(self.apps.earliest_publn_date.isna().iloc[3])        # 9999-12-31 = not published
        out = fi.family_at_publication(self.eligible, [1, 2])
        self.assertEqual(out.loc[1].to_dict(), {"family_size_pub": 1, "pct_pub": 1})   # EP only; WO is not an office
        self.assertEqual(out.loc[2].to_dict(), {"family_size_pub": 0, "pct_pub": 0})

    def test_national_phase_entries_dated_with_the_pct_filing_date_do_not_count(self):
        # Family 3: priority JP filed Jan 2016, WO filed Dec 2016, first published Jul 2017. The CN and EP national/
        # regional phase entries carry the WO filing date (Dec 2016) but are published in 2019: entered at 30 months,
        # after the first publication. The KR application, filed in Dec 2016 by the Paris route, is published with it.
        apps = fi.parse_dates(pd.DataFrame({
            "appln_id": [31, 32, 33, 34, 35],
            "docdb_family_id": [3, 3, 3, 3, 3],
            "appln_auth": ["JP", "WO", "CN", "EP", "KR"],
            "appln_filing_date": ["2016-01-10", "2016-12-20", "2016-12-20", "2016-12-20", "2016-12-28"],
            "earliest_publn_date": ["2017-07-20", "2017-07-25", "2019-02-01", "2019-03-15", "2017-08-10"],
        }))
        eligible = fi.filed_by_first_publication(apps)
        self.assertEqual(sorted(eligible.appln_id), [31, 32, 35])
        self.assertEqual(fi.family_at_publication(eligible, [3]).loc[3].to_dict(), {"family_size_pub": 2, "pct_pub": 1})
        everything = fi.filed_by_first_publication(apps, max_publication_lag_days=10_000)   # filing date only
        self.assertEqual(sorted(everything.appln_id), [31, 32, 33, 34, 35])

    def test_team_takes_the_largest_application_at_publication(self):
        persons = pd.DataFrame({"appln_id": [11, 12, 13], "n_inventors": [3, 4, 9],
                                "n_applicants": [1, 2, 5], "academic": [0, 1, 0]})
        out = fi.team(persons, self.eligible, [1, 2])
        self.assertEqual(out.loc[1].to_dict(), {"n_inventors": 4, "n_applicants": 2, "academic": 1})
        self.assertEqual(out.loc[2].sum(), 0)

    def test_backward_citations_and_originality(self):
        bw_pat = pd.DataFrame({"appln_id": [11, 11, 12, 13], "cited_pat_publn_id": [100, 101, 101, 102]})
        bw_npl = pd.DataFrame({"appln_id": [11, 12, 12], "cited_npl_publn_id": ["abc", "abc", "def"]})
        out, family_cited = fi.backward(bw_pat, bw_npl, self.eligible, [1, 2])
        self.assertEqual(out.loc[1].to_dict(), {"backward_pat": 2, "backward_npl": 2})   # 102 cited later: ignored
        cited = pd.DataFrame({"cited_pat_publn_id": [100, 101, 101], "subclass": ["B60L", "B60L", "H02J"]})
        orig = fi.originality(family_cited, cited, [1, 2])
        self.assertAlmostEqual(orig[1], 1 - (0.75 ** 2 + 0.25 ** 2))     # 101 split half B60L, half H02J
        self.assertTrue(np.isnan(orig[2]))                                # fewer than two cited patents

    def test_references_published_after_the_first_publication_are_dropped(self):
        # family 1 is first published on 2013-06-15 (its WO); the EP is published on 2013-07-01, an EP A3 in 2014
        bw_pat = pd.DataFrame({"appln_id": [11, 11, 12, 12], "cited_pat_publn_id": [100, 101, 102, 103],
                               "publn_date": ["2013-07-01", "2014-03-01", "2013-06-15", "9999-12-31"]})
        bw_npl = pd.DataFrame({"appln_id": [12, 11], "cited_npl_publn_id": ["abc", "def"],
                               "publn_date": ["2013-06-15", "2013-07-01"]})
        out, family_cited = fi.backward(bw_pat, bw_npl, self.eligible, [1, 2])
        self.assertEqual(out.loc[1].to_dict(), {"backward_pat": 1, "backward_npl": 1})   # only the WO's, by 2013-06-15
        self.assertEqual(family_cited.cited_pat_publn_id.tolist(), [102])


class TechnologyTests(unittest.TestCase):
    CPC = pd.DataFrame([(1, "B60L  53/12"), (1, "H02J   7/00"), (1, "Y02T  10/70"), (1, "B60L2200/12"),
                        (2, "B60L  53/14"), (2, "H02J   7/02"),
                        (3, "B60L  53/10"), (3, "G06Q  50/06")],
                       columns=["docdb_family_id", "cpc_class_symbol"])
    YEAR = pd.Series({1: 2010, 2: 2011, 3: 2011})

    def test_breadth_ignores_indexing_codes(self):
        cpc = fi.cpc_table(self.CPC)
        self.assertTrue(cpc.set_index("symbol").loc["B60L2200/12", "indexing"])
        self.assertTrue(cpc.set_index("symbol").loc["Y02T10/70", "indexing"])     # Y tags are not technologies
        out = fi.breadth(cpc, [1, 2, 3])
        self.assertEqual(out.loc[1].to_dict(), {"n_groups": 2, "n_subclasses": 2})

    def test_new_pairs_are_first_seen_in_the_familys_own_year(self):
        pairs = fi.group_pairs(fi.cpc_table(self.CPC), self.YEAR)
        out = fi.new_pairs(pairs, [1, 2, 3])
        self.assertEqual(out.new_pair.to_dict(), {1: 1, 2: 0, 3: 1})     # B60L53+H02J7 already seen in 2010
        self.assertEqual(out.new_pair_far.to_dict(), {1: 1, 2: 0, 3: 1})  # B with H, B with G
        caught = fi.pairs_that_caught_on(pairs, 2010)
        top = caught.iloc[0]
        self.assertEqual((top.a, top.b, top.families_using_it), ("B60L53", "H02J7", 2))

    def test_hot_and_young_subfields_use_only_earlier_years(self):
        rows = [("a", "B60L53/12", 2010), ("b", "B60L53/12", 2010), ("c", "B60L53/14", 2010), ("d", "B60L53/14", 2010),
                ("e", "B60L53/12", 2011), ("f", "B60L53/12", 2011), ("g", "B60L53/12", 2011), ("h", "B60L53/14", 2011),
                ("j", "B60L53/12", 2012), ("j", "B60L53/14", 2012), ("k", "B60L53/16", 2012), ("l", "H02J7/00", 2012)]
        cpc = pd.DataFrame({"docdb_family_id": [r[0] for r in rows], "symbol": [r[1] for r in rows]})
        year = pd.Series({r[0]: r[2] for r in rows})
        out = fi.subfield_signals(cpc, year, ["B60L53/"], period=1, min_base=1, young_within=1)
        # 2012: /12 went 2 -> 3 (x1.5) while the sector stayed 4 -> 4: hot; /14 went 2 -> 1: not hot
        self.assertEqual(out.loc["j"].to_dict(), {"hot_subfield": 0.5, "young_subfield": 0})
        self.assertEqual(out.loc["k"].to_dict(), {"hot_subfield": 0.0, "young_subfield": 1})   # /16 is new
        self.assertEqual(out.loc["l"].sum(), 0)                                                # no sector subfield

    def test_applicant_signals_use_earlier_families_and_earlier_citations_only(self):
        year = pd.Series({1: 2010, 2: 2010, 3: 2010, 4: 2011, 5: 2011, 9: 2011, 6: 2012, 7: 2012, 8: 2012})
        applicants = pd.DataFrame({"family_id": [1, 2, 3, 4, 5, 9, 6, 6, 7, 8],
                                   "applicant": ["A", "B", "C", "A", "B", "B", "A", "D", "E", "B"]})
        citations = pd.DataFrame({"citing_family": [90, 91, 92, 93, 94], "cited_family": [1, 1, 2, 4, 5],
                                  "citing_year": [2011, 2011, 2011, 2013, 2011]})
        out = fi.applicant_signals(year, citations, applicants, window=5, period=1)
        # cut-off for 2012 families: citations published up to 2011 (the 2013 citation of family 4 is not seen).
        # 2010 cohort: 2, 1, 0 citations -> percentiles 5/6, 1/2, 1/6; 2011 cohort: 0, 1, 0 -> 1/3, 5/6, 1/3
        self.assertAlmostEqual(out.loc[6, "applicant_track_record"], (5 / 6 + 1 / 3) / 2)    # lead applicant A, not D
        self.assertAlmostEqual(out.loc[6, "applicant_prior_families"], np.log1p(2))
        self.assertAlmostEqual(out.loc[6, "applicant_momentum"], 0.0)                         # A: 1 in 2011, 1 in 2010
        self.assertAlmostEqual(out.loc[8, "applicant_track_record"], (1 / 2 + 5 / 6 + 1 / 3) / 3)
        self.assertAlmostEqual(out.loc[8, "applicant_momentum"], np.log(3 / 2))              # B: 2 in 2011, 1 in 2010
        self.assertEqual(out.loc[7].tolist(), [0.5, 0.0, 0.0])                               # a first filing: neutral
        self.assertEqual(out.loc[1].tolist(), [0.5, 0.0, 0.0])                               # no earlier family


class TargetAndScoreTests(unittest.TestCase):
    def test_target_counts_three_years_from_priority_and_marks_winners(self):
        families = pd.DataFrame({"docdb_family_id": [1, 2, 3, 4, 5, 6],
                                 "priority_year": [2015, 2015, 2015, 2015, 2015, 2018]})
        citations = pd.DataFrame({"citing_family": [90, 91, 92, 93, 1, 94, 95, 96],
                                  "cited_family": [1, 1, 1, 1, 1, 2, 5, 5],
                                  "citing_year": [2016, 2017, 2018, 2019, 2016, 2016, 2017, 2018]})
        fwd = fi.forward_from_priority(families, citations, 3, 2020)
        self.assertEqual(fwd.iloc[:5].tolist(), [3, 1, 0, 0, 2])     # lag 4 and self-citation dropped
        self.assertTrue(np.isnan(fwd[6]))                             # 2018 + 3 > 2020: not known yet
        year = families.set_index("docdb_family_id").priority_year
        y, table = fi.winners(fwd, year, 0.20)
        self.assertEqual(y.iloc[:5].tolist(), [1, 0, 0, 0, 0])        # 80th percentile = 2.2, strictly above
        self.assertAlmostEqual(table.loc[2015, "threshold"], 2.2)

    def test_recipe_weights_keep_only_signals_that_raise_the_chance(self):
        Z = np.array([[0.0, 0.0, 0.0], [2.0, 2.0, 4.0]])
        weights, table = fi.recipe_weights([1.0, -1.0, 0.5], Z, ["a", "b", "c"])
        self.assertEqual(weights.round(6).to_dict(), {"a": 0.5, "b": 0.0, "c": 0.5})
        self.assertEqual(table.direction.to_dict(), {"a": "raises", "b": "lowers", "c": "raises"})
        X = pd.DataFrame({"a": [2.0, 0.0], "b": [5.0, 5.0], "c": [1.0, 3.0]})
        r = fi.recipe_score(X, weights, pd.Series({"a": 1.0, "b": 1.0, "c": 2.0}))
        self.assertEqual(r.round(6).tolist(), [1.25, 0.75])

    def test_firm_aggregations_and_scale(self):
        scored = pd.DataFrame({"docdb_family_id": [1, 2, 3, 4, 5], "firm": ["A", "A", "A", "A", "B"],
                               "value": [0.9, 0.8, 0.1, 0.7, 0.5]})
        out = fi.aggregate(scored, ["A", "B", "C"], top_decile=0.75)
        self.assertAlmostEqual(out.loc["A", "top3"], 0.8)
        self.assertAlmostEqual(out.loc["A", "top_decile"], 0.5)
        self.assertEqual(out.loc["B", "top3"], 0.5)
        self.assertEqual(out.loc["C"].sum(), 0)                       # no newest family: 0
        self.assertAlmostEqual(fi.to_100(out.top3)["A"], 100 * 0.8 / (1.3 / 3))

    def test_choosing_a_size_free_way_of_adding_up(self):
        agg = pd.DataFrame({"newest_families": [100, 50, 10, 5], "mean": [0.2, 0.4, 0.3, 0.1],
                            "top3": [0.9, 0.8, 0.5, 0.3], "max": [0.95, 0.9, 0.6, 0.4],
                            "top_decile": [0.1, 0.3, 0.2, 0.0], "sum": [20, 20, 3, 0.5]}, index=list("ABCD"))
        size = fi.size_dependence(agg)
        self.assertAlmostEqual(size["top3"], 1.0)                     # same order as the count: only size
        success = pd.Series({"mean": 0.8, "top_decile": 0.9, "top3": 1.0, "max": 1.0})
        table = fi.aggregation_diagnostics(size, success, 0.5, ["mean", "top_decile", "top3", "max"], "mean")
        self.assertFalse(table.loc["top3", "size_free"])
        self.assertTrue(table.loc["mean", "size_free"])
        self.assertEqual(table.index[table.used].tolist(), ["mean"])  # declared in the config, not chosen here

    def test_bootstrap_band_of_the_future_score(self):
        scored = pd.DataFrame({"docdb_family_id": range(7), "firm": list("AAAABBB"),
                               "value": [0.2, 0.2, 0.2, 0.2, 0.1, 0.5, 0.9]})
        band = fi.bootstrap_band(scored, ["A", "B", "C"], "mean", average=0.2, draws=500, seed=0)
        self.assertAlmostEqual(band.loc["A", "p05"], 100)            # identical families: no uncertainty
        self.assertAlmostEqual(band.loc["A", "p95"], 100)
        self.assertLess(band.loc["B", "p05"], 250)                   # B's mean is 0.5, i.e. 250
        self.assertGreater(band.loc["B", "p95"], 250)
        self.assertTrue(band.loc["C"].isna().all())                  # no newest family, no band

    def test_firm_level_check_uses_the_real_share_of_winners(self):
        scored = pd.DataFrame({"docdb_family_id": [1, 2, 3, 4, 5, 6], "firm": list("AAAABB"),
                               "value": [0.9, 0.1, 0.5, 0.4, 0.3, 0.2]})
        actual = pd.Series({1: 1, 2: 0, 3: 1, 4: 0, 5: 0, 6: 0})
        out = fi.firm_level_check(scored, actual, ["A", "B", "C"], top_decile=0.8, min_families=3)
        self.assertEqual(list(out.index), ["A"])                      # B has only 2 families, C none
        self.assertEqual(out.loc["A", "real_winner_share"], 0.5)
        self.assertEqual(out.loc["A", "families"], 4)

    def test_first_office_and_quadrant_groups(self):
        apps = fi.parse_dates(pd.DataFrame({
            "appln_id": [1, 2, 3, 4, 5], "docdb_family_id": [10, 10, 20, 20, 30],
            "appln_auth": ["WO", "CN", "US", "EP", "BR"],
            "appln_filing_date": ["2015-01-01", "2015-01-01", "2016-03-01", "2016-01-01", "2017-01-01"],
            "earliest_publn_date": ["2016-07-01"] * 5}))
        first = fi.first_office(apps, ["CN", "US", "EP", "WO"])
        self.assertEqual(first.to_dict(), {10: "CN", 20: "EP", 30: "other"})   # same-day tie: national wins
        future = pd.Series({"T": 200, "A": 120, "B": 80, "C": 130, "D": 70})
        present = pd.Series({"T": 90, "A": 80, "B": 85, "C": 50, "D": 40})
        group = fi.quadrant_group(future, present, client="T")
        self.assertEqual(group.drop("T").to_dict(),
                         {"A": "Leader", "B": "Challenger", "C": "Visionary", "D": "Niche player"})

    def test_precision_and_recall_at_k(self):
        self.assertEqual(fi.at_k([1, 0, 1, 0], [0.9, 0.8, 0.1, 0.2], 2), (0.5, 0.5))

    def test_client_overlap(self):
        subfields = pd.DataFrame({"docdb_family_id": [1, 2, 3, 4, 5, 6],
                                  "subfield": ["S1", "S1", "S1", "S2", "S2", "S1"]})
        links = pd.DataFrame({"docdb_family_id": [1, 2, 4, 5, 6], "firm": ["TOY", "TOY", "X", "X", "Y"]})
        overlap = fi.client_overlap(subfields, links, "TOY", pd.Index([4, 5, 6]), pd.Index([1, 2]), ["TOY", "X", "Y"])
        self.assertAlmostEqual(overlap["Y"], 1.0)                     # Y files where Toyota files
        self.assertAlmostEqual(overlap["X"], 0.0)                     # X only where Toyota does not
        self.assertTrue(np.isnan(overlap["TOY"]))

    def test_client_gap_is_the_step6_rule(self):
        import strategy as st
        # area A: Toyota files there (strength); area B: Toyota absent and B grows faster than the sector (the gap);
        # area C: Toyota absent but C does not grow (thin, slower)
        rows = [(1, "A", 2013), (2, "B", 2013), (3, "C", 2013), (4, "C", 2013),
                (5, "A", 2018), (6, "B", 2018), (7, "B", 2018), (8, "B", 2018), (9, "C", 2018), (10, "A", 2018)]
        areas = pd.DataFrame([(f, a) for f, a, _ in rows], columns=["docdb_family_id", "area"])
        prio = pd.Series({f: y for f, _, y in rows})
        gap, spec, growth = st.client_gap_areas(areas, prio, {1, 5}, (2018, 2018), (2013, 2013))
        self.assertEqual(gap, ["B"])
        self.assertGreaterEqual(spec["A"], 1)
        links = pd.DataFrame({"docdb_family_id": [6, 7, 9], "firm": ["X", "X", "X"]})
        fit = st.candidate_fit(areas, prio, links, ["TOY", "X"], "TOY", gap, (2018, 2018), pd.Series(dtype=float))
        self.assertAlmostEqual(fit.loc["X", "fit"], 2 / 3)           # distinct families: 2 of its 3 are in the gap


# ================================================================ end to end on a synthetic PATSTAT

def synthetic_sector(seed=0):
    """About 600 families 2000-2022 where wider, better-connected families are cited more."""
    rng = np.random.default_rng(seed)
    firms = ["TOYOTA MOTOR", "FIRM A", "FIRM B", "FIRM C", "FIRM D"]
    offices = ["CN", "EP", "US", "JP", "KR", "DE"]
    groups = ["B60L53/10", "B60L53/12", "B60L53/14", "B60L53/16", "B60L53/30", "B60L53/60", "H02J7/00",
              "H02J7/02", "G06Q50/06", "H01M10/44", "B60L58/12", "Y02T10/70", "B60L2200/12"]
    apps, cpc, persons, people, pubs, cits, fam_cits, applicants = [], [], [], [], [], [], [], []
    families = []
    appln_id, person_id, publn_id, citing = 1, 1, 1, 10_000_000
    fid = 1000
    for year in range(2000, 2023):
        for _ in range(18 + year - 2000):
            fid += 1
            quality = rng.uniform()
            n_off = 1 + int(quality * 3 + rng.uniform())
            owner = firms[int(rng.integers(len(firms)))] if rng.uniform() < 0.7 else f"OTHER {fid % 40}"
            applicants.append((fid, year, owner, 1.0))
            first_pub = date(year + 1, 6, 1)
            families.append((fid, year, year + 1))
            for k, office in enumerate(rng.choice(offices, n_off, replace=False)):
                filed = date(year, 1 + k, 10)
                published = first_pub if k == 0 else date(year + 1, 8, 1)
                apps.append((appln_id, fid, year, year + 1, year, office, "A", "PI", "N", n_off, filed, published))
                for g in set(rng.choice(groups, 1 + int(quality * 3), replace=False)) | {"B60L53/12"}:
                    cpc.append((appln_id, g))
                n_inv = 1 + int(quality * 5)
                for i in range(n_inv):
                    people.append((person_id, "COMPANY" if i else ("UNIVERSITY" if quality > 0.9 else "COMPANY")))
                    persons.append((appln_id, person_id, 1 if i == 0 else 0, i + 1))
                    person_id += 1
                pubs.append((publn_id, appln_id, published))
                for c in range(int(quality * 4)):
                    cits.append((publn_id, "SEA", 900_000 + int(rng.integers(50)), "0"))
                if quality > 0.8:
                    cits.append((publn_id, "SEA", 0, f"npl{fid}"))
                cits.append((publn_id, "EXA", 900_000 + int(rng.integers(50)), "0"))   # dropped (examination)
                publn_id += 1
                appln_id += 1
            for _ in range(rng.poisson(quality ** 2 * 4)):
                citing += 1
                lag = int(rng.integers(1, 4))
                fam_cits.append((citing, fid, year + lag))
    for k in range(50):            # the cited patents outside the sector, with their CPC subclass
        pubs.append((900_000 + k, 800_000 + k, date(1999, 1, 1)))
        cpc.append((800_000 + k, ["B60L  53/10", "H02J   7/00", "H01M  10/44"][k % 3]))
    return dict(firms=firms, apps=apps, cpc=cpc, persons=persons, people=people, pubs=pubs, cits=cits,
                fam_cits=fam_cits, applicants=applicants, families=families)


class SubsetSpreadTests(unittest.TestCase):
    """How noisy a firm-level Spearman is on only a few firms."""

    def test_perfect_order_stays_perfect_on_every_subset(self):
        firms = [f"F{i}" for i in range(12)]
        x = pd.Series(range(12), index=firms, dtype=float)
        out = fi.subset_spread(x, x * 2, 5, draws=50, seed=0)
        self.assertEqual(out["firms_checked"], 12)
        self.assertAlmostEqual(out["spearman_all_firms"], 1.0)
        self.assertAlmostEqual(out["p05"], 1.0)
        self.assertAlmostEqual(out["p95"], 1.0)

    def test_a_noisy_order_spreads_more_on_small_sets(self):
        rng = np.random.default_rng(1)
        firms = [f"F{i}" for i in range(30)]
        x = pd.Series(rng.normal(size=30), index=firms)
        y = x + pd.Series(rng.normal(size=30), index=firms)
        small, large = fi.subset_spread(x, y, 6, 400, 0), fi.subset_spread(x, y, 25, 400, 0)
        self.assertGreater(small["p95"] - small["p05"], large["p95"] - large["p05"])


class ValidationPoolTests(unittest.TestCase):
    """The firm-level checks run on the scored firms plus the wider Step 2 lists, folded as in Step 3."""

    SCREEN = pd.DataFrame({"clean_name": ["A", "KIA", "B", "C", "D", "E"],
                           "rank_present_weight": [1, 2, 3, np.nan, 16, np.nan],
                           "rank_emerging": [np.nan, 9, 1, 2, np.nan, 15]})

    def test_scored_first_then_the_wider_lists_folded_and_cut(self):
        pool = fi.validation_pool(self.SCREEN, 15, {"KIA": "HYUNDAI"}, ["TOYOTA", "A", "B"])
        self.assertEqual(pool, ["TOYOTA", "A", "B", "HYUNDAI", "C", "E"])     # D is 16th: out

    def test_no_duplicates_when_the_pool_equals_the_scored_firms(self):
        pool = fi.validation_pool(self.SCREEN, 2, {"KIA": "HYUNDAI"}, ["TOYOTA", "A", "HYUNDAI", "B", "C"])
        self.assertEqual(pool, ["TOYOTA", "A", "HYUNDAI", "B", "C"])


class EndToEndTests(unittest.TestCase):
    def test_extract_and_score(self):
        from sqlalchemy import Column, Date, Integer, String, create_engine
        from sqlalchemy.orm import declarative_base, sessionmaker

        Base = declarative_base()

        class App(Base):
            __tablename__ = "tls201_appln"
            appln_id = Column(Integer, primary_key=True)
            docdb_family_id = Column(Integer)
            earliest_filing_year = Column(Integer)
            earliest_publn_year = Column(Integer)
            appln_filing_year = Column(Integer)
            appln_auth = Column(String)
            appln_kind = Column(String)
            ipr_type = Column(String)
            granted = Column(String)
            docdb_family_size = Column(Integer)
            appln_filing_date = Column(Date)
            earliest_publn_date = Column(Date)

        class CPC(Base):
            __tablename__ = "tls224_appln_cpc"
            id = Column(Integer, primary_key=True)
            appln_id = Column(Integer)
            cpc_class_symbol = Column(String)

        class Title(Base):
            __tablename__ = "tls202_appln_title"
            appln_id = Column(Integer, primary_key=True)
            appln_title = Column(String)

        class Abstract(Base):
            __tablename__ = "tls203_appln_abstr"
            appln_id = Column(Integer, primary_key=True)
            appln_abstract = Column(String)

        class Person(Base):
            __tablename__ = "tls206_person"
            person_id = Column(Integer, primary_key=True)
            psn_sector = Column(String)

        class PersAppln(Base):
            __tablename__ = "tls207_pers_appln"
            id = Column(Integer, primary_key=True)
            appln_id = Column(Integer)
            person_id = Column(Integer)
            applt_seq_nr = Column(Integer)
            invt_seq_nr = Column(Integer)

        class Publn(Base):
            __tablename__ = "tls211_pat_publn"
            pat_publn_id = Column(Integer, primary_key=True)
            appln_id = Column(Integer)
            publn_date = Column(Date)

        class Citation(Base):
            __tablename__ = "tls212_citation"
            id = Column(Integer, primary_key=True)
            pat_publn_id = Column(Integer)
            citn_origin = Column(String)
            cited_pat_publn_id = Column(Integer)
            cited_npl_publn_id = Column(String)

        class FamCitation(Base):
            __tablename__ = "tls228_docdb_fam_citn"
            id = Column(Integer, primary_key=True)
            docdb_family_id = Column(Integer)
            cited_docdb_family_id = Column(Integer)

        class Unused(Base):
            __tablename__ = "unused"
            id = Column(Integer, primary_key=True)

        s = synthetic_sector()
        engine = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(engine)
        db = sessionmaker(bind=engine)()
        cols = ["appln_id", "docdb_family_id", "earliest_filing_year", "earliest_publn_year", "appln_filing_year",
                "appln_auth", "appln_kind", "ipr_type", "granted", "docdb_family_size", "appln_filing_date",
                "earliest_publn_date"]
        db.add_all(App(**dict(zip(cols, row))) for row in s["apps"])
        db.add_all(CPC(appln_id=a, cpc_class_symbol=c) for a, c in s["cpc"])
        db.add_all(Person(person_id=p, psn_sector=sec) for p, sec in s["people"])
        db.add_all(PersAppln(appln_id=a, person_id=p, applt_seq_nr=ap, invt_seq_nr=inv) for a, p, ap, inv in s["persons"])
        db.add_all(Publn(pat_publn_id=p, appln_id=a, publn_date=d) for p, a, d in s["pubs"])
        db.add_all(Citation(pat_publn_id=p, citn_origin=o, cited_pat_publn_id=c, cited_npl_publn_id=n)
                   for p, o, c, n in s["cits"])
        db.add_all(FamCitation(docdb_family_id=c, cited_docdb_family_id=f) for c, f, _ in s["fam_cits"])
        db.commit()

        class LocalPatstat:
            def __init__(self, env="TEST"):
                self.env = env

            def orm(self):
                return db

            def df(self, query):
                return pd.read_sql(query.statement, engine)

        modules = {name: types.ModuleType(name) for name in (
            "epo", "epo.tipdata", "epo.tipdata.patstat", "epo.tipdata.patstat.database",
            "epo.tipdata.patstat.database.models")}
        modules["epo.tipdata.patstat"].PatstatClient = LocalPatstat
        models = modules["epo.tipdata.patstat.database.models"]
        for name, model in dict(TLS201_APPLN=App, TLS224_APPLN_CPC=CPC, TLS202_APPLN_TITLE=Title,
                                TLS203_APPLN_ABSTR=Abstract, TLS206_PERSON=Person, TLS207_PERS_APPLN=PersAppln,
                                TLS211_PAT_PUBLN=Publn, TLS212_CITATION=Citation, TLS228_DOCDB_FAM_CITN=FamCitation,
                                TLS230_APPLN_TECHN_FIELD=Unused, TLS901_TECHN_FIELD_IPC=Unused).items():
            setattr(models, name, model)
        project_modules = ("settings", "patstat_queries", "future_indicators", "05_future_score", "helpers")
        saved = {name: sys.modules.get(name) for name in (*modules, *project_modules)}
        try:
            with tempfile.TemporaryDirectory(prefix="team09-step4-") as folder:
                copy = Path(folder) / "project"
                shutil.copytree(PROJECT, copy, ignore=shutil.ignore_patterns("__pycache__", "outputs", ".git"))
                sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()   # noqa: E731
                # Step 0 hand-off, Step 3 cache and Step 3 scores, as the earlier steps leave them
                (copy / "outputs/step0").mkdir(parents=True)
                handoff = copy / "outputs/step0/sector_family_applicants.csv"
                pd.DataFrame(s["applicants"], columns=["family_id", "year", "applicant", "share"]).to_csv(handoff, index=False)
                (copy / "outputs/step0/handoff_manifest.json").write_text(json.dumps({"applicants_sha256": sha(handoff)}))
                cache3 = copy / "outputs/step3/cache"
                cache3.mkdir(parents=True)
                pd.DataFrame(s["families"], columns=["docdb_family_id", "priority_year", "first_publn_year"]).to_pickle(
                    cache3 / "families.pkl")
                pd.DataFrame(s["fam_cits"], columns=["citing_family", "cited_family", "citing_year"]).to_pickle(
                    cache3 / "citations.pkl")
                (cache3 / "extract_manifest.json").write_text(json.dumps({
                    "created_utc": "test",
                    "source_sha256": {p: sha(copy / p) for p in ("config/sector.yaml", "src/patstat_queries.py",
                                                                  "src/settings.py")},
                    "cache_sha256": {f"{n}.pkl": sha(cache3 / f"{n}.pkl") for n in ("families", "citations")}}))
                pd.DataFrame({"firm": s["firms"], "role": ["client (benchmark)"] + ["candidate"] * 4,
                              "score": [90, 80, 70, 60, 50]}).to_csv(copy / "outputs/step3/present_score.csv", index=False)
                import yaml
                config = copy / "config/future_score.yaml"
                settings = yaml.safe_load(config.read_text(encoding="utf-8"))
                settings["future_score"].update(svm_max_train=200)          # also exercises the SVM sample
                config.write_text(yaml.safe_dump(settings), encoding="utf-8")

                sys.modules.update(modules)
                for name in project_modules:
                    sys.modules.pop(name, None)
                sys.path.insert(0, str(copy / "src"))
                import importlib
                step4 = importlib.import_module("05_future_score")
                out = io.StringIO()
                with contextlib.redirect_stdout(out):
                    old_argv = sys.argv
                    try:
                        for command in ("extract", "score", "fairness"):
                            sys.argv = ["05_future_score.py", command]
                            step4.main()
                    finally:
                        sys.argv = old_argv
                sys.path.remove(str(copy / "src"))
                self.output = out.getvalue()

                result = copy / "outputs/step4"
                apps = pd.read_pickle(result / "cache/apps.pkl")
                self.assertEqual(apps.docdb_family_id.nunique(), len(s["families"]))
                self.assertFalse(pd.read_pickle(result / "cache/bw_pat.pkl").empty)
                npl = pd.read_pickle(result / "cache/bw_npl.pkl")
                self.assertTrue(npl.cited_npl_publn_id.astype(str).str.startswith("npl").all())
                score = pd.read_csv(result / "future_score.csv", index_col="firm")
                self.assertEqual(sorted(score.index), sorted(s["firms"]))
                self.assertAlmostEqual(score.future_score_model.mean(), 100.0)
                self.assertTrue(score.newest_families.gt(0).all())
                metrics = pd.read_csv(result / "backtest_metrics.csv", index_col=0)
                self.assertEqual(set(metrics.kind), {"model", "recipe", "baseline", "random", "check"})
                best = metrics[metrics.kind == "model"].average_precision.max()
                self.assertGreater(best, metrics.loc["Random ranking", "average_precision"])
                weights = pd.read_csv(result / "signal_weights.csv", index_col=0)
                self.assertAlmostEqual(weights.recipe_weight.sum(), 1.0, places=3)   # CSV rounded to 4 decimals
                manifest = json.loads((result / "score_manifest.json").read_text())
                self.assertIn(manifest["winner"], ("model", "recipe"))
                choice = pd.read_csv(result / "aggregation_choice.csv", index_col=0)
                self.assertEqual(choice.used.sum(), 1)
                self.assertEqual(manifest["aggregation_used"], choice.index[choice.used][0])
                self.assertTrue(manifest["chosen_on"].startswith("validation years"))
                signal_choice = pd.read_csv(result / "signal_set_choice.csv", index_col=0)
                self.assertEqual(set(signal_choice.index), {"base", "with applicant signals"})
                self.assertEqual(signal_choice.used.sum(), 1)
                self.assertEqual(manifest["signal_set"], signal_choice.index[signal_choice.used][0])
                self.assertEqual(len(manifest["features_used"]), int(signal_choice.loc[manifest["signal_set"], "signals"]))
                validation = pd.read_csv(result / "validation_metrics.csv", index_col=0)
                self.assertEqual(manifest["best_model"],
                                 validation[validation.kind == "model"].average_precision.idxmax())
                self.assertIn("Baseline: winner rate of the first office", metrics.index)
                by_office = pd.read_csv(result / "metrics_by_first_office.csv", index_col=0)
                self.assertTrue(by_office.families.gt(0).all() and by_office.roc_auc.notna().any())
                self.assertTrue(score.future_score_p05.le(score.future_score + 1e-9).all())
                self.assertTrue(score.future_score_p95.ge(score.future_score - 1e-9).all())
                self.assertIn("HOW TO ADD UP", self.output if hasattr(self, "output") else out.getvalue())
                for name in ("01_groups_and_winners.png", "02_backtest_precision_recall.png", "03_signal_weights.png",
                             "04_future_score.png", "05_quadrant_preview.png", "06_toyota_gaps.png",
                             "client_gaps.csv", "firm_backtest.csv", "new_pairs_caught_on.csv",
                             "newest_families_of_the_firms.csv", "drift_check.csv", "aggregations_newest.csv",
                             "aggregation_choice.csv", "firm_backtest_correlations.csv", "validation_metrics.csv",
                             "metrics_by_first_office.csv", "firm_check_subsets.csv"):
                    self.assertTrue((result / name).is_file(), name)
                self.assertIn("FUTURE SCORE", self.output)
                fair = pd.read_csv(result / "fairness/fairness_compare.csv", index_col="firm")
                self.assertEqual(sorted(fair.index), sorted(s["firms"]))
                self.assertEqual(fair.loc["TOYOTA MOTOR", "group_alternative"], "client")
                self.assertTrue(np.allclose(fair.future_score_official.reindex(score.index), score.future_score, atol=0.01))
                self.assertEqual(manifest["winner_comparison"], "year_and_office")
                offices = pd.read_csv(result / "fairness/winners_by_first_office.csv", index_col=0)
                self.assertIn("CN", offices.index)
                for name in ("07_winners_by_office.png", "08_fairness_scores.png", "fairness_manifest.json"):
                    self.assertTrue((result / "fairness" / name).is_file(), name)
                self.assertIn("OFFICIAL", self.output)
                gaps = pd.read_csv(result / "client_gaps.csv", index_col="firm")
                self.assertTrue(gaps.drop("TOYOTA MOTOR").share_in_client_gap.between(0, 1).all())
                self.assertTrue(np.isnan(gaps.loc["TOYOTA MOTOR", "overlap_with_client"]))
                # the scores must not depend on the order in which PATSTAT returns the rows:
                # shuffle every cached table, then score again
                first = pd.read_csv(result / "future_score.csv", index_col="firm")
                for cache in (cache3, result / "cache"):
                    manifest_path = cache / "extract_manifest.json"
                    cache_manifest = json.loads(manifest_path.read_text())
                    for name in cache_manifest["cache_sha256"]:
                        pd.read_pickle(cache / name).sample(frac=1, random_state=1).reset_index(drop=True).to_pickle(cache / name)
                        cache_manifest["cache_sha256"][name] = sha(cache / name)
                    manifest_path.write_text(json.dumps(cache_manifest))
                with contextlib.redirect_stdout(io.StringIO()):
                    old_argv = sys.argv
                    try:
                        sys.argv = ["05_future_score.py", "score"]
                        step4.main()
                    finally:
                        sys.argv = old_argv
                again = pd.read_csv(result / "future_score.csv", index_col="firm")
                self.assertTrue(np.allclose(again.future_score.reindex(first.index), first.future_score, atol=1e-9))
                self.assertEqual(again.future_rank.reindex(first.index).tolist(), first.future_rank.tolist())
                if "KEEP_STEP4_OUTPUT" in __import__("os").environ:
                    shutil.copytree(result, __import__("os").environ["KEEP_STEP4_OUTPUT"], dirs_exist_ok=True)
                    Path(__import__("os").environ["KEEP_STEP4_OUTPUT"], "report.txt").write_text(self.output)
        finally:   # put back only what this test replaced (clearing everything breaks scipy's lazy imports)
            for name, module in saved.items():
                if module is None:
                    sys.modules.pop(name, None)
                else:
                    sys.modules[name] = module
            db.close()
            engine.dispose()


if __name__ == "__main__":
    unittest.main()
