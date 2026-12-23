"""Small sample of the PATSTAT extracts, committed to the repository (data/sample/).

The full extracts (outputs/step0/raw_applicants.pkl, outputs/step3/cache/, outputs/step4/cache/) are not
committed. This script draws a fixed random set of sector families from the cached Step 3 extract and keeps
every row of the main tables that belongs to them, so the structure of the data can be inspected without TIP.
Columns are described in data/DATA_DICTIONARY.md.

The sample is for inspection only: the results in outputs/ are computed on the full extracts.
Run from the project root, after the extract commands:  python src/make_sample.py
"""
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
SAMPLE_DIR = ROOT / "data" / "sample"
N_FAMILIES = 200
SEED = 42

# sample file -> (cached extract, family-id column)
TABLES = {
    "families.csv": (OUT / "step3/cache/families.pkl", "docdb_family_id"),
    "applications.csv": (OUT / "step4/cache/apps.pkl", "docdb_family_id"),
    "application_members.csv": (OUT / "step3/cache/members.pkl", "docdb_family_id"),
    "application_cpc.csv": (OUT / "step4/cache/cpc.pkl", "docdb_family_id"),
    "applicants.csv": (OUT / "step0/raw_applicants.pkl", "family_id"),
}


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    missing = [str(p.relative_to(ROOT)) for p, _ in TABLES.values() if not p.is_file()]
    if missing:
        raise FileNotFoundError(f"run the extract commands first (README); missing: {missing}")
    families = pd.read_pickle(TABLES["families.csv"][0])
    chosen = set(families.docdb_family_id.drop_duplicates().sample(N_FAMILIES, random_state=SEED))

    SAMPLE_DIR.mkdir(parents=True, exist_ok=True)
    rows = {}
    for name, (path, key) in TABLES.items():
        table = pd.read_pickle(path)
        part = table[table[key].isin(chosen)].sort_values(list(table.columns[:2])).reset_index(drop=True)
        part.to_csv(SAMPLE_DIR / name, index=False)
        rows[name] = {"sample_rows": len(part), "full_rows": len(table), "source": str(path.relative_to(ROOT)),
                      "source_sha256": sha256(path)}
        print(f"{name:26s} {len(part):6,} of {len(table):9,} rows")

    manifest = {"created_utc": datetime.now(timezone.utc).isoformat(), "n_families": N_FAMILIES, "seed": SEED,
                "drawn_from": "outputs/step3/cache/families.pkl (sector families, priority years 2000-2022)",
                "tables": rows}
    (SAMPLE_DIR / "sample_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print("sample written to", SAMPLE_DIR.relative_to(ROOT))


if __name__ == "__main__":
    main()
