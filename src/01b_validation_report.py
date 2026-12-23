"""Precision of the sector query on the hand-labelled validation sample.

1. python src/01_extract.py --validation-sample 100     -> outputs/step0/validation_sample_<ENV>_<date>.xlsx
2. open the file and fill the column 'relevance' by hand: 1 = an EV charging invention, 0 = not
   (write the reason in 'notes'; two team members label independently, then agree on the disagreements)
3. python src/01b_validation_report.py validation_sample_<ENV>_<date>.xlsx

Writes outputs/step0/validation_report.csv: precision overall and by block of the query (CPC only, keywords
only, both), with a 95% Wilson interval. No database connection: the labelled file is the only input.
"""
import argparse
import math

import pandas as pd

from settings import STEP0_DIR

YES = {"1", "yes", "y", "true", "relevant", "si", "sì"}
NO = {"0", "no", "n", "false", "not relevant"}


def wilson(k, n, z=1.96):
    """95% Wilson interval of a proportion k/n (stays inside 0-1 with small samples)."""
    if n == 0:
        return float("nan"), float("nan")
    p = k / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return max(0.0, centre - half), min(1.0, centre + half)


def parse_relevance(values):
    text = values.astype(str).str.strip().str.lower()
    out = pd.Series(pd.NA, index=values.index, dtype="boolean")
    out[text.isin(YES)] = True
    out[text.isin(NO)] = False
    return out


def precision_table(labelled):
    """One row per block of the query: families labelled, relevant, precision and its 95% interval."""
    rel = parse_relevance(labelled["relevance"])
    if rel.isna().any():
        missing = labelled.loc[rel.isna(), "docdb_family_id"].tolist()
        raise ValueError(f"'relevance' must be 1 or 0 for every family; check {missing[:10]}")
    cpc = labelled.get("found_by_cpc", pd.Series(True, index=labelled.index)).astype(bool)
    kw = labelled.get("found_by_keywords", pd.Series(False, index=labelled.index)).astype(bool)
    blocks = {"all sampled families": pd.Series(True, index=labelled.index),
              "CPC only": cpc & ~kw, "keywords only": kw & ~cpc, "CPC and keywords": cpc & kw}
    rows = []
    for name, mask in blocks.items():
        n, k = int(mask.sum()), int(rel[mask].sum())
        low, high = wilson(k, n)
        rows.append({"block": name, "families": n, "relevant": k,
                     "precision": k / n if n else float("nan"), "ci95_low": low, "ci95_high": high})
    return pd.DataFrame(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", help="labelled sample in outputs/step0 (xlsx or csv)")
    args = parser.parse_args()
    path = STEP0_DIR / args.file
    labelled = pd.read_excel(path) if path.suffix == ".xlsx" else pd.read_csv(path)
    table = precision_table(labelled)
    print(table.round(3).to_string(index=False))
    table.round(4).to_csv(STEP0_DIR / "validation_report.csv", index=False)
    print("table saved:  ", STEP0_DIR / "validation_report.csv")


if __name__ == "__main__":
    main()
