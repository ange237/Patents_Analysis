"""Hand-computed checks of the data and scoring rules (no remote database).

Covers: Kia -> Hyundai fold, inventor-applicant filter, first-filing office and country imputation,
EP/WO-only backward citations, firm self-citations and the precision table of the query validation.
Run from the project root:  python -m unittest tests.test_data_rules -v
"""
import ast
import importlib.util
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import future_indicators as fi  # noqa: E402
import present_indicators as pi  # noqa: E402
from harmonise import drop_inventor_applicants  # noqa: E402


def landscape_funcs():
    """first_filing_offices and imputed_country_counts without importing landscape.py (it needs TIP)."""
    tree = ast.parse((ROOT / "src/landscape.py").read_text(encoding="utf-8"))
    tree.body = [n for n in tree.body if isinstance(n, ast.FunctionDef)
                 and n.name in {"first_filing_offices", "imputed_country_counts"}]
    ns = dict(pd=pd, REGIONAL_OFFICES={"EP", "WO", "EA", "AP", "OA", "GC"})
    exec(compile(tree, "landscape.py", "exec"), ns)
    return ns


def validation_module():
    spec = importlib.util.spec_from_file_location("validation_report", ROOT / "src/01b_validation_report.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class FoldTests(unittest.TestCase):
    def test_shared_family_counts_once_and_shares_add_up(self):
        fa = pd.DataFrame({"family_id": [1, 1, 2, 3], "applicant": ["HYUNDAI MOTOR", "KIA", "KIA", "TOYOTA"],
                           "share": [0.5, 0.5, 1.0, 1.0]})
        out = pi.fold_applicants(fa, {"KIA": "HYUNDAI MOTOR"}).sort_values("family_id").reset_index(drop=True)
        self.assertEqual(out.applicant.tolist(), ["HYUNDAI MOTOR", "HYUNDAI MOTOR", "TOYOTA"])
        self.assertEqual(out.share.tolist(), [1.0, 1.0, 1.0])
        self.assertAlmostEqual(out.groupby("family_id").share.sum().max(), 1.0)

    def test_without_share_column_drops_duplicates(self):
        fa = pd.DataFrame({"family_id": [1, 1], "applicant": ["HYUNDAI MOTOR", "KIA"]})
        self.assertEqual(len(pi.fold_applicants(fa, {"KIA": "HYUNDAI MOTOR"})), 1)

    def test_empty_mapping_is_a_no_op(self):
        fa = pd.DataFrame({"family_id": [1], "applicant": ["KIA"], "share": [1.0]})
        self.assertIs(pi.fold_applicants(fa, {}), fa)


class InventorApplicantTests(unittest.TestCase):
    def test_inventor_dropped_only_next_to_another_applicant(self):
        raw = pd.DataFrame({"family_id": [1, 1, 2], "person_name": ["ACME", "JOHN SMITH", "JANE DOE"],
                            "invt_seq_nr": [0, 1, 1]})
        kept, n = drop_inventor_applicants(raw)
        self.assertEqual(n, 1)
        self.assertEqual(kept.person_name.tolist(), ["ACME", "JANE DOE"])

    def test_no_inventor_column_keeps_everything(self):
        raw = pd.DataFrame({"family_id": [1], "person_name": ["ACME"]})
        kept, n = drop_inventor_applicants(raw)
        self.assertEqual((len(kept), n), (1, 0))


class FirstFilingTests(unittest.TestCase):
    APPS = pd.DataFrame({
        "docdb_family_id": [1, 1, 2, 2, 3],
        "appln_id": [10, 11, 20, 21, 30],
        "year": [2015, 2015, 2016, 2016, 2017],
        "appln_auth": ["US", "CN", "WO", "KR", "EP"],
        "appln_filing_date": ["2015-03-01", "2015-01-10", "2016-05-05", "2016-05-05", "2017-02-02"],
        "applicant_country_known": [True, True, False, False, False],
    })

    def test_earliest_filing_wins_and_national_beats_wo_on_the_same_day(self):
        first = landscape_funcs()["first_filing_offices"](self.APPS).set_index("docdb_family_id").first_office
        self.assertEqual(first.to_dict(), {1: "CN", 2: "KR", 3: "EP"})

    def test_imputation_uses_office_and_keeps_regional_offices_unknown(self):
        f = landscape_funcs()
        first = f["first_filing_offices"](self.APPS)
        known = pd.DataFrame({"ctry": ["US", "CN"], "year": [2015, 2015], "n_frac": [0.5, 0.5]})
        out = f["imputed_country_counts"](known, first)
        added = out[out.source == "first filing office"].set_index("ctry").n_frac.to_dict()
        self.assertEqual(added, {"KR": 1, "unknown": 1})
        self.assertAlmostEqual(out.n_frac.sum(), 3.0)        # every family sums to one


class BackwardOfficeTests(unittest.TestCase):
    def test_only_ep_and_wo_references_are_counted(self):
        eligible = pd.DataFrame({"appln_id": [1, 2, 3], "docdb_family_id": [7, 7, 7], "appln_auth": ["EP", "US", "WO"]})
        bw_pat = pd.DataFrame({"appln_id": [1, 2, 2, 2, 3], "cited_pat_publn_id": [100, 101, 102, 103, 100]})
        bw_npl = pd.DataFrame({"appln_id": [2], "cited_npl_publn_id": [900]})
        everything, _ = fi.backward(bw_pat, bw_npl, eligible, [7])
        ep_wo, _ = fi.backward(bw_pat, bw_npl, eligible, [7], offices=["EP", "WO"])
        self.assertEqual(everything.loc[7].tolist(), [4, 1])
        self.assertEqual(ep_wo.loc[7].tolist(), [1, 0])

    def test_known_country_families_cover_every_year(self):
        # a 2023-2025 family with a known applicant country must not also take its first-office country (no double
        # count in figure 07): the query of the known-country families has no year filter
        source = (Path(__file__).resolve().parents[1] / "src/patstat_queries.py").read_text(encoding="utf-8")
        body = source.split("def _known_country_families")[1].split("\ndef ")[0]
        self.assertNotIn("LAST_COMPLETE_YEAR", body)


class SelfCitationTests(unittest.TestCase):
    """Firm A owns families 1 and 2, firm B owns 3. Family 1 is cited by 2 (A itself) and 3 (B)."""
    FAMILIES = pd.DataFrame({"docdb_family_id": [1, 2, 3], "first_publn_year": [2010, 2011, 2011]})
    CITES = pd.DataFrame({"citing_family": [2, 3], "cited_family": [1, 1], "citing_year": [2012, 2013]})
    OWNERS = pd.DataFrame({"family_id": [1, 2, 3], "applicant": ["A", "A", "B"]})

    def test_share(self):
        s = pi.self_citation_share(self.FAMILIES, self.CITES, self.OWNERS, ["A", "B"], 5, 2020)
        self.assertAlmostEqual(s["A"], 0.5)
        self.assertTrue(np.isnan(s["B"]))

    def test_influence_without_self_citations(self):
        cohort = np.array(["c", "c", "c"])          # one cohort: counts 2, 0, 0 -> mean 2/3
        s = pi.influence_without_self_citations(self.FAMILIES, self.CITES, self.OWNERS, ["A", "B"], 5, 2020, cohort)
        self.assertAlmostEqual(s["A"], (1 / (2 / 3) + 0) / 2)     # family 1 keeps only B's citation
        self.assertAlmostEqual(s["B"], 0.0)


class ValidationReportTests(unittest.TestCase):
    def test_precision_by_block_with_wilson_interval(self):
        mod = validation_module()
        labelled = pd.DataFrame({"docdb_family_id": range(6), "relevance": ["1", "yes", "0", "1", "no", "1"],
                                 "found_by_cpc": [1, 1, 1, 0, 0, 1], "found_by_keywords": [0, 0, 0, 1, 1, 1]})
        t = mod.precision_table(labelled).set_index("block")
        self.assertEqual(t.loc["all sampled families", ["families", "relevant"]].tolist(), [6, 4])
        self.assertAlmostEqual(t.loc["CPC only", "precision"], 2 / 3)
        self.assertAlmostEqual(t.loc["keywords only", "precision"], 0.5)
        low, high = mod.wilson(4, 6)
        self.assertTrue(0 < low < 4 / 6 < high < 1)

    def test_unlabelled_rows_are_refused(self):
        mod = validation_module()
        with self.assertRaises(ValueError):
            mod.precision_table(pd.DataFrame({"docdb_family_id": [1], "relevance": ["?"]}))


if __name__ == "__main__":
    unittest.main()
