"""Results summary: every number the deck and the technical appendix quote, read from the outputs of Steps 0-6.

The method notes in docs/ explain HOW each number is made; this file says WHAT came out of the last run, so the two
never drift apart. Run it last (run_all.py does), after Step 6:

    python src/08_results_summary.py

Writes outputs/results_summary.md. No database, no new calculation: it only reads the tables and manifests.
"""
import json

import pandas as pd

from settings import OUTPUT_DIR

OUT = OUTPUT_DIR / "results_summary.md"


def read_csv(relative, **kw):
    path = OUTPUT_DIR / relative
    return pd.read_csv(path, **kw) if path.is_file() else None


def read_json(relative):
    path = OUTPUT_DIR / relative
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}


def table(df, digits=2):
    """A small markdown table (no extra package)."""
    if df is None or df.empty:
        return "_(not available: run the step first)_"
    df = df.copy()
    for col in df.columns:
        if pd.api.types.is_float_dtype(df[col]):
            df[col] = df[col].map(lambda v: "" if pd.isna(v) else f"{v:,.{digits}f}")
    head = "| " + " | ".join(str(c) for c in df.columns) + " |"
    rule = "|" + "---|" * len(df.columns)
    rows = ["| " + " | ".join("" if pd.isna(v) else str(v) for v in row) + " |" for row in df.itertuples(index=False)]
    return "\n".join([head, rule, *rows])


def pct(v, digits=0):
    return "n/a" if v is None or pd.isna(v) else f"{100 * v:.{digits}f}%"


def step0_1():
    lines = ["## Steps 0-1 · Data and general description", ""]
    size = read_csv("step0/sector_size.csv", index_col=0)
    if size is not None:
        lines += ["Sector query, families by block (`outputs/step0/sector_size.csv`):", "",
                  table(size.reset_index().rename(columns={"index": "block"}), 0), ""]
    missing = read_csv("step1/missing_applicant_country.csv")
    if missing is not None:
        r = missing.iloc[0]
        lines += [f"Families without any applicant country in PATSTAT: {int(r.no_applicant_country):,} of "
                  f"{int(r.families):,} ({r['missing (%)']:.1f}%); they take the country of their first filing office.", ""]
    growth = read_csv("step1/growth_by_base_year.csv")
    if growth is not None:
        g = growth[(growth.level == "family") & (growth["base year"] == 2010)].set_index("scope")
        sector = g[g.index != "all patents"].iloc[0]
        end = [c for c in growth.columns if c.startswith("count ") and c != "count base year"][0].split()[-1]
        lines += [f"Growth of the sector's families, 2010 to {end}: "
                  f"{sector['CAGR (%)']:.1f}% a year, against {g.loc['all patents', 'CAGR (%)']:.1f}% for all patents "
                  "(`growth_by_base_year.csv`).", ""]
    cpc = read_csv("step1/cpc_subclass_shares.csv")
    if cpc is not None:
        lines += ["Technology mix: CPC subclasses, share of families and applications (%; Y tags and indexing codes "
                  "left out):", "", table(cpc[["subclass", "family", "application", "definition"]], 1), ""]
    first = read_csv("step1/first_filing_office_shares.csv")
    if first is not None:
        lines += ["Office of first filing, share of families (%):", "", table(first, 1), ""]
    top = read_csv("step0/applicants_top30.csv")
    if top is not None:
        lines += ["Top 10 applicants (fractional families, all complete years):", "",
                  table(top.head(10)[["applicant", "families (fractional)", "type", "country"]], 1), ""]
    return lines


def step2():
    lines = ["## Step 2 · Competitive landscape and the firms to score", ""]
    conc = read_csv("step2/q1_concentration_annual.csv")
    if conc is not None:
        frac = conc[(conc.group == "fractional") & ~conc.incomplete.astype(bool)].set_index("year")
        if len(frac):
            first, last = frac.index.min(), frac.index.max()
            lines += [f"Concentration (fractional credits): CR4 {pct(frac.loc[first, 'CR4'], 1)} and HHI "
                      f"{frac.loc[first, 'HHI']:.3f} in {first}; CR4 {pct(frac.loc[last, 'CR4'], 1)} and HHI "
                      f"{frac.loc[last, 'HHI']:.3f} in {last}; active names in {last}: {int(frac.loc[last, 'applicants']):,}.", ""]
    sub = read_csv("step2/q3_subfield_growth.csv")
    if sub is not None:
        ok = sub[sub.growth_status.eq("comparable_base")].sort_values("relative_growth_index", ascending=False)
        cols = ["cpc_subgroup", "label", "families_past", "families_recent", "relative_growth_index"]
        lines += ["Fastest-growing subgroups relative to the sector (1 = like the sector):", "",
                  table(ok.head(6)[cols], 2), "", "Slowest:", "", table(ok.tail(4)[cols], 2), ""]
    screen = read_csv("step2/q4_player_screening.csv")
    manifest = read_json("step2/step2_run_manifest.json").get("screen", {})
    if screen is not None:
        lines += [f"Firms to score: the top {manifest.get('top_n_per_list', '?')} of each list, folded firms "
                  f"{manifest.get('fold_into') or 'none'}, plus the client as the benchmark "
                  "(`q4_player_screening.csv`):", "",
                  table(screen[["clean_name", "families_present_window", "share_change_pp", "rank_present_weight",
                                "rank_emerging", "screening_reason"]], 2), ""]
    return lines


def step3():
    lines = ["## Step 3 · Present score", ""]
    m = read_json("step3/score_manifest.json")
    p = read_csv("step3/present_score.csv")
    if m:
        lines += [f"Window {m['window'][0]}-{m['window'][1]}: {m['families_in_window']:,} sector families; "
                  f"{len(m['firms_scored'])} firms ranked (RRF constant c = {m['rrf_c']}); weights {m['weights']}.", ""]
    if p is not None:
        cols = ["firm", "rank", "role", "score", "families_in_window", "volume", "influence", "success", "globalization",
                "influence_without_self_citations", "self_citation_share", "success_ep_only", "rank_among_all_companies"]
        lines += [table(p[[c for c in cols if c in p.columns]], 3), ""]
    corr = read_csv("step3/robustness_correlations.csv", index_col=0)
    if corr is not None:
        s = corr.iloc[:, 0]
        lines += [f"Robustness: Spearman with our ranking from {s.min():.2f} to {s.max():.2f}. Firms in the top 5 under "
                  f"every weighting: {', '.join(m.get('always_top5_across_weightings', [])) or 'none'}.", "",
                  table(s.rename("spearman_with_ours").reset_index().rename(columns={"index": "alternative"}), 3), ""]
    return lines


def step4():
    lines = ["## Step 4 · Future score", ""]
    m = read_json("step4/score_manifest.json")
    if m:
        c = m["config"]
        lines += [f"Years: train {c['train_years'][0]}-{c['train_years'][1]} (validation {c['validation_years'][0]}-"
                  f"{c['validation_years'][1]}), test {c['test_years'][0]}-{c['test_years'][1]}, scored "
                  f"{c['newest_years'][0]}-{c['newest_years'][1]}. Winner rule: {m['winner_comparison']}. Signal set "
                  f"kept on the validation years: {m['signal_set']} (validation average precision "
                  f"{m['signal_set_validation_ap']}). Method used: {m['best_model'] if m['winner'] == 'model' else 'recipe'}; "
                  f"aggregation: {m['aggregation_used']}. Client's gap areas: {', '.join(m.get('client_gap_areas', [])) or 'none'}.", ""]
    groups = read_csv("step4/family_groups.csv")
    if groups is not None:
        lines += [table(groups, 3), ""]
    bt = read_csv("step4/backtest_metrics.csv", index_col=0)
    if bt is not None:
        lines += ["Test years (nothing chosen here):", "",
                  table(bt.reset_index().rename(columns={"index": "method"})[["method", "kind", "average_precision",
                                                                              "roc_auc", "lift"]], 3), ""]
    office = read_csv("step4/metrics_by_first_office.csv")
    if office is not None:
        lines += ["Inside each first office (test years), next to the best baseline (countries at first publication):",
                  "", table(office, 3), ""]
    imp = read_csv("step4/model_signal_importance.csv")
    if imp is not None:
        lines += ["What the model relies on (drop in average precision without each signal):", "",
                  table(imp.head(8)[["plain_name", "drop_in_average_precision"]], 4), ""]
    agg = read_csv("step4/aggregation_choice.csv", index_col=0)
    sub = read_csv("step4/firm_check_subsets.csv")
    if agg is not None:
        lines += ["Firm-level check of the ways of adding up (Spearman with the real share of winners):", "",
                  table(agg.reset_index().rename(columns={"index": "aggregation"})[
                      ["aggregation", "spearman_with_real_success", "spearman_with_number_of_families", "used"]], 3), ""]
    if sub is not None:
        r = sub.iloc[0]
        lines += [f"On {int(r.firms_checked)} firms; on random sets of {int(r.set_size)} firms the same check ranges from "
                  f"{r.p05:.2f} to {r.p95:.2f} (5th-95th percentile).", ""]
    offices = read_csv("step4/fairness/winners_by_first_office.csv")
    if offices is not None:
        lines += ["Winners by first office under the two rules (%):", "",
                  table(offices[["first_office", "families_labelled", "median_citations_3y", "winners_same_year_pct",
                                 "winners_same_year_and_office_pct"]], 1), ""]
    fair = read_json("step4/fairness/fairness_manifest.json")
    if fair:
        moved = ", ".join(f"{f} ({g['group_official']} -> {g['group_alternative']})"
                          for f, g in fair.get("firms_changing_group", {}).items()) or "none"
        lines += [f"Same-year rule instead of year and office: Spearman {fair['spearman_official_vs_alternative']} "
                  f"between the two firm rankings; firms changing group: {moved}.", ""]
    score = read_csv("step4/future_score.csv")
    if score is not None:
        lines += ["Future score (100 = average scored firm; mean model score of the newest families, a relative score, "
                  "not a probability):", "",
                  table(score[["firm", "future_rank", "future_score", "future_score_p05", "future_score_p95",
                               "newest_families", "future_score_recipe"]], 1), ""]
    gaps = read_csv("step4/client_gaps.csv")
    if gaps is not None:
        lines += ["Share of each firm's newest families in the client's gap (the Step 6 rule):", "",
                  table(gaps[["firm", "newest_families_with_area", "gap_families", "share_in_client_gap",
                              "overlap_with_client"]], 3), ""]
    return lines


def step5():
    lines = ["## Step 5 · Magic Quadrant", ""]
    m = read_json("step5/quadrant_manifest.json")
    q = read_csv("step5/magic_quadrant.csv")
    if m:
        lines += [f"Lines at the medians of the candidates: future {m['medians']['future']}, present "
                  f"{m['medians']['present']}. Stability over {m['pairs']} versions. Spearman of the two axes: "
                  f"{m['spearman_present_vs_future']}.", ""]
    if q is not None:
        lines += [table(q[["firm", "group", "present_score", "future_score", "newest_families", "stability",
                           "borderline", "buyable", "share_in_client_gap", "move"]], 3), ""]
    return lines


def step6():
    lines = ["## Step 6 · Recommendation", ""]
    m = read_json("step6/step6_manifest.json")
    if m:
        lines += [f"**{m['sentence']}** Deal: {m['deal']}. Gap areas: {', '.join(m['gap_areas'])}. Eligible firms: "
                  f"{', '.join(m['eligible'])}.", ""]
    fit = read_csv("step6/candidate_fit.csv")
    if fit is not None:
        lines += [table(fit[["firm", "fit", "gap_families", "gap_quality", "gap_contribution", "eligible", "group"]], 3), ""]
    sens = read_csv("step6/choice_sensitivity.csv")
    if sens is not None:
        lines += ["Choice under other rules:", "", table(sens, 0), ""]
    prof = read_csv("step6/target_profiles.csv")
    if prof is not None:
        cols = ["firm", "core_area", "rank_in_core_area", "credit_share_in_core_area", "holders_of_core_area",
                "specialisation_in_core_area", "years_active_in_core_area", "citation_share_in_core_area",
                "family_share_in_core_area", "gap_quality", "value", "rarity", "imitability", "organization",
                "vrio_verdict", "acquirer_knows_target", "target_knows_acquirer", "first_filed_in_cn", "filed_outside_cn",
                "deal"]
        lines += ["Profiled firms (VRIO and the measured risks):", "", table(prof[[c for c in cols if c in prof]], 3), ""]
    cmap = read_csv("step6/client_technology_map.csv")
    if cmap is not None:
        lines += ["Toyota's map, AS-IS and the TO-BE scenario (portfolios combined):", "",
                  table(cmap[["area", "specialisation", "position", "appropriability", "relative_growth", "role",
                              "stance", "client_rank", "position_to_be", "appropriability_to_be"]], 3), ""]
    return lines


def main():
    created = {s: read_json(f"{s}/{name}").get("created_utc", "n/a") for s, name in
               [("step3", "score_manifest.json"), ("step4", "score_manifest.json"), ("step5", "quadrant_manifest.json"),
                ("step6", "step6_manifest.json")]}
    lines = ["# Results summary (generated)", "",
             "Written by `python src/08_results_summary.py` from the outputs of the last run: do not edit by hand. "
             "The method behind each number is in `docs/`. Runs: " + ", ".join(f"{k} {v}" for k, v in created.items()) + ".",
             ""]
    for section in (step0_1, step2, step3, step4, step5, step6):
        lines += section()
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("results summary saved:", OUT)


if __name__ == "__main__":
    main()
