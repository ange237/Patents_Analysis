"""Step 6 · Matching the client's needs: choose ONE company, explain its competences, recommend the form of the deal.

Settings: config/recommendation.yaml.
Method: docs/step6_method_notes.md. Calculations: src/strategy.py (tested in tests/test_step6.py).

Run from the project root, after Steps 3, 4 (score and fairness) and 5. No database needed: it reads the caches of
Steps 3 and 4 (the same PATSTAT extracts) and the tables of Steps 1-5.

    python src/07_recommendation.py

1 Choose     Toyota's technologies, AS-IS: its position and appropriability in 11 technology areas; the areas where
             it is thin while the area grows faster than the sector are its gap (the TO-BE). The company chosen is
             the one whose newest families mostly fall in that gap and add the most quality-weighted families to it.
2 Explain    VRIO of the profiled firms (value, rarity, imitability from patents; organization from public sources),
             scope, size, experience, ambidexterity; the strategic stance of the gap for Toyota.
3 Recommend  the form of the deal (core owned, specialised shared, generic bought; the Magic Quadrant category),
             the acquirer-target overlap, the risks, and the answers to the client's three questions.
Outputs in outputs/step6/ (recommendation.md is the text for the deck).
"""
import hashlib
import importlib.util
import json
from datetime import datetime, timezone

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import matplotlib.ticker
import numpy as np
import pandas as pd
import yaml

import future_indicators as fi
import present_indicators as pi
import strategy as st
from settings import LAST_COMPLETE_YEAR, OUTPUT_DIR, ROOT, STEP0_DIR, YEAR_MIN

STEP6_DIR = OUTPUT_DIR / "step6"
CONFIG_PATH = ROOT / "config" / "recommendation.yaml"
CFG = yaml.safe_load(CONFIG_PATH.read_text(encoding="utf-8"))["recommendation"]
NAVY, ORANGE, TEAL, GREY, MID, LIGHT, RED = "#14213D", "#C96A1B", "#0E7C7B", "#4A5A6A", "#8A9AAB", "#D9E1E8", "#A4343A"
GROUP_COLOURS = {"Leader": NAVY, "Challenger": "#4F7CA3", "Visionary": TEAL, "Niche player": MID,
                 "future only": LIGHT}
ANSWER_COLOURS = {"yes": "#2E8B57", "partly": "#E0A526", "no": RED}
ACRONYMS = {"CATL", "NIO", "BYD", "BMW", "FAW", "LG", "GE", "ABB", "TDK", "CN"}
DISPLAY_NAMES = {"BOZHON PRECISION INDUSTRY TECHNOLOGY": "BOZHON PRECISION", "HYUNDAI MOTOR": "HYUNDAI MOTOR GROUP",
                 "CHINA SOUTHERN POWER GRID": "CHINA SOUTHERN GRID"}


def short(name, n=26):
    """Readable label: title case, acronyms and short words kept in capitals."""
    words = [w if len(w.strip("()")) <= 3 or w in ACRONYMS else w.title()
             for w in DISPLAY_NAMES.get(str(name), str(name)).split()]
    return " ".join(words)[:n]


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save_csv(df, name, index=True):
    df.to_csv(STEP6_DIR / name, index=index)
    print("table saved: ", STEP6_DIR / name)


def save_figure(fig, name):
    fig.savefig(STEP6_DIR / name, dpi=200, bbox_inches="tight")
    plt.close(fig)
    print("figure saved:", STEP6_DIR / name)


# ================================================================ inputs

def read_cache(folder, names, step):
    """Cached PATSTAT tables of an earlier step, refused if they changed after its extract."""
    manifest_path = folder / "extract_manifest.json"
    if not manifest_path.is_file():
        raise FileNotFoundError(f"No {step} extract in {folder}: run the {step} 'extract' first.")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    out = {}
    for name in names:
        path = folder / f"{name}.pkl"
        if sha256(path) != manifest["cache_sha256"][f"{name}.pkl"]:
            raise ValueError(f"{folder.name}/{name}.pkl changed after the {step} extract: rerun it.")
        out[name] = pd.read_pickle(path)
    return out, manifest


def read_table(key, **kw):
    path = ROOT / CFG[key]
    if not path.is_file():
        raise FileNotFoundError(f"{CFG[key]} not found: run the earlier steps first (see the README).")
    return pd.read_csv(path, **kw)


def load_inputs():
    step3, manifest3 = read_cache(OUTPUT_DIR / "step3" / "cache", ("families", "members", "citations"), "Step 3")
    step4, manifest4 = read_cache(OUTPUT_DIR / "step4" / "cache", ("cpc", "apps"), "Step 4")
    handoff = STEP0_DIR / "sector_family_applicants.csv"
    handoff_manifest = json.loads((STEP0_DIR / "handoff_manifest.json").read_text(encoding="utf-8"))
    if sha256(handoff) != handoff_manifest["applicants_sha256"]:
        raise ValueError("outputs/step0/sector_family_applicants.csv changed after 02_clean.py: rerun Step 0.")
    fold = dict((yaml.safe_load((ROOT / "config" / "present_score.yaml").read_text(encoding="utf-8"))
                 ["present_score"].get("fold_into")) or {})
    links = (pi.fold_applicants(pd.read_csv(handoff), fold).rename(columns={"family_id": "docdb_family_id", "applicant": "firm"})
             [["docdb_family_id", "firm", "share"]])
    links["docdb_family_id"] = links.docdb_family_id.astype("int64")
    quadrant = read_table("quadrant_file", index_col="firm")
    if CFG["client"] not in quadrant.index:
        raise ValueError(f"The client {CFG['client']} is not in {CFG['quadrant_file']}: rerun Step 5.")
    step4_run = json.loads((OUTPUT_DIR / "step4" / "score_manifest.json").read_text(encoding="utf-8"))
    sources = {"step3_extract": manifest3["created_utc"], "step4_extract": manifest4["created_utc"],
               "sector_family_applicants_sha256": handoff_manifest["applicants_sha256"],
               "quadrant_sha256": sha256(ROOT / CFG["quadrant_file"]),
               "future_score_sha256": sha256(ROOT / CFG["future_file"])}
    return dict(families=step3["families"], members=step3["members"], citations=step3["citations"],
                cpc=step4["cpc"], apps=step4["apps"], links=links, quadrant=quadrant,
                present=read_table("present_file", index_col="firm"),
                future=read_table("future_file", index_col="firm"),
                newest=read_table("newest_file", index_col="docdb_family_id"),
                summary=read_table("applicant_summary_file").reindex(
                    columns=["clean_name", "first_year", "rank_present_weight", "rank_emerging"]),
                subfields=read_table("subfield_growth_file"), growth=read_table("growth_file"),
                step4_winner=step4_run["winner"], sources=sources)


def check_config():
    years = {k: tuple(int(v) for v in CFG[k]) for k in ("recent_years", "past_years", "decided_years",
                                                         "newest_years", "persistence_years", "citation_years")}
    for name, (a, b) in years.items():
        if not YEAR_MIN <= a <= b <= LAST_COMPLETE_YEAR:
            raise ValueError(f"{name} must lie inside {YEAR_MIN}-{LAST_COMPLETE_YEAR} (complete years).")
    if years["past_years"][1] >= years["recent_years"][0]:
        raise ValueError("past_years must end before recent_years start.")
    if years["citation_years"][1] + int(CFG["citation_horizon"]) > LAST_COMPLETE_YEAR + 1:
        raise ValueError("citation_years end too late for a complete citation horizon.")
    future_cfg = yaml.safe_load((ROOT / "config" / "future_score.yaml").read_text(encoding="utf-8"))["future_score"]
    if years["newest_years"] != tuple(int(v) for v in future_cfg["newest_years"]):
        raise ValueError("newest_years must equal future_score.newest_years (config/future_score.yaml): the Step 4 "
                         "scores and the gap shares of Step 5 are computed on those years.")
    sides = {area: spec["side"] for area, spec in CFG["areas"].items()}
    if set(sides.values()) - {"vehicle", "interface", "infrastructure"}:
        raise ValueError("side of each area must be vehicle, interface or infrastructure.")
    return years, sides


# ================================================================ the run

def main():
    STEP6_DIR.mkdir(parents=True, exist_ok=True)
    years, sides = check_config()
    client = CFG["client"]
    data = load_inputs()
    prio = data["families"].set_index("docdb_family_id").priority_year.astype(int)
    links, quadrant = data["links"], data["quadrant"]
    mapping = {area: spec["codes"] for area, spec in CFG["areas"].items()}
    areas, unmapped = st.family_areas(data["cpc"], mapping)
    if unmapped:
        raise ValueError(f"CPC codes of the sector not in any area of config/recommendation.yaml: {unmapped}")
    areas = areas[areas.docdb_family_id.isin(prio.index)]
    ids_of = lambda firm: set(links.loc[links.firm == firm, "docdb_family_id"])
    client_ids = ids_of(client)

    # ------------------------------------------------------------ 1. choose: the client's map, AS-IS
    print("\n=== 1. Toyota's technologies, AS-IS (11 technology areas) ===")
    offices = st.granted_offices(data["members"])
    concentration = st.area_concentration(areas, links, years["recent_years"], prio)
    cmap = st.client_map(areas, prio, client_ids, years["recent_years"], years["decided_years"], years["past_years"],
                         offices, sides, concentration, float(CFG["cr4_specialised"]))
    # the reference line of the map: Toyota's share of the sector's families WITH a technology area, the same
    # base as the specialisation (RTA), so the line marks RTA = 1 exactly
    recent_ids = set(areas.docdb_family_id[areas.docdb_family_id.map(prio).between(*years["recent_years"])])
    sector_share = len(client_ids & recent_ids) / len(recent_ids)
    ranks = {a: st.firm_rank_in_area(areas, links, years["recent_years"], prio, client, a) for a in cmap.index}
    cmap["client_rank"] = [ranks[a][0] for a in cmap.index]          # 1 = the largest holder of the area
    cmap["holders"] = [ranks[a][2] for a in cmap.index]
    gap_areas = list(cmap.index[cmap.role == "gap to close"])
    if not gap_areas:
        raise ValueError("The client is thin in no area that grows faster than the sector: no gap to fill. "
                         "Review the areas or the years in config/recommendation.yaml.")
    print(cmap[["client_families_recent", "position", "specialisation", "appropriability", "relative_growth",
                "stance", "role"]].round(2).to_string())

    # ------------------------------------------------------------ 1. choose: which firm fills the gap
    print("\n=== 2. Which firm fills the gap:", ", ".join(gap_areas), "===")
    quality_col = "p_model" if data["step4_winner"] == "model" else "recipe"
    quality = data["newest"][quality_col]
    fit = st.candidate_fit(areas, prio, links, quadrant.index, client, gap_areas, years["newest_years"], quality)
    pick, ranking = st.choose(fit, float(CFG["min_fit"]), quadrant.future_score)
    ranking = ranking.join(quadrant[["group", "buyable", "stability", "present_score", "future_score"]])
    tolerance = float(CFG.get("gap_growth_tolerance", 1.0))
    loose_gap = list(cmap.index[(cmap.specialisation < 1) & (cmap.relative_growth > tolerance)])
    fit_loose = (st.candidate_fit(areas, prio, links, quadrant.index, client, loose_gap, years["newest_years"], quality)
                 if len(loose_gap) > len(gap_areas) else None)
    sensitivity = choice_sensitivity(fit, quadrant, fit_loose,
                                     f"looser gap (areas growing at least {tolerance:.0%} as fast as the sector)")
    sensitivity.attrs["looser_areas"] = [a for a in loose_gap if a not in gap_areas]
    print(ranking.head(8).round(3).to_string())
    # the alternatives a board will ask about: their fit and Step 2 position, computed (not typed in the config)
    alternatives = list(CFG.get("alternatives", {}))
    alt_fit = (st.candidate_fit(areas, prio, links, [client] + alternatives, client, gap_areas, years["newest_years"],
                                quality) if alternatives else pd.DataFrame(columns=["fit"]))
    alt_facts = {a: alternative_facts(a, alt_fit, quadrant, data["summary"], years) for a in alternatives}

    # ------------------------------------------------------------ 2. explain: the profiled firms
    eligible = list(ranking.index[ranking.eligible])
    profiled = eligible[:int(CFG["profile_top_n"])]
    print(f"\n=== 3. Competences of the profiled firms: {', '.join(profiled)} ===")
    profiles = pd.DataFrame([profile(f, data, areas, prio, links, client_ids, gap_areas, cmap, quadrant, quality,
                                     years, concentration) for f in profiled]).set_index("firm")
    profiles.attrs["n_candidates"] = int(quadrant.group.isin(["Leader", "Challenger", "Visionary",
                                                              "Niche player"]).sum())
    print(profiles[["core_area", "rank_in_core_area", "value", "rarity", "imitability", "organization",
                    "vrio_verdict", "deal_form"]].to_string())

    # ------------------------------------------------------------ TO-BE: how far the pick moves Toyota's bubbles
    tobe = cmap.join(st.to_be(areas, prio, client_ids, ids_of(pick), years["recent_years"], years["decided_years"],
                              offices))

    # ------------------------------------------------------------ 3. recommend
    p = profiles.loc[pick]
    competence = competence_text(p)
    sentence = st.recommendation_sentence("Toyota", p.deal_form, p.deal_complement, short(pick, 40), p.group,
                                          competence)
    print("\n=== 4. Recommendation ===\n" + sentence)

    # ------------------------------------------------------------ save
    save_csv(tobe.round(4), "client_technology_map.csv")
    save_csv(ranking.round(4), "candidate_fit.csv")
    save_csv(sensitivity, "choice_sensitivity.csv", index=False)
    save_csv(profiles.round(4), "target_profiles.csv")
    charts(tobe, ranking, profiles, pick, gap_areas, sector_share)
    text = report(pick, sentence, tobe, ranking, profiles, sensitivity, gap_areas, data, sector_share, alt_facts)
    (STEP6_DIR / "recommendation.md").write_text(text, encoding="utf-8")
    print("text saved:  ", STEP6_DIR / "recommendation.md")
    run = {"created_utc": datetime.now(timezone.utc).isoformat(), "config_sha256": sha256(CONFIG_PATH),
           "client": client, "gap_areas": gap_areas, "pick": pick, "sentence": sentence,
           "deal": p.deal, "deal_form": p.deal_form, "deal_complement": p.deal_complement, "profiled": profiled,
           "eligible": eligible, "quality_signal": quality_col, "inputs": data["sources"],
           "choice_sensitivity": sensitivity.to_dict(orient="records")}
    (STEP6_DIR / "step6_manifest.json").write_text(json.dumps(run, indent=2, default=str), encoding="utf-8")
    print("\nStep 6 done. Outputs in", STEP6_DIR)


def choice_sensitivity(fit, quadrant, fit_loose=None, loose_label=""):
    """The pick under other thresholds, other rankings and a looser definition of the gap.

    firms_compared: how many firms each rule ranks. A rule with one eligible firm does not test the choice; the report
    counts only the rules that compare at least two firms. basis: 'size' for the rules that rank by how many gap
    families a firm adds (they differ mostly in the fit threshold: largely one test), 'quality' for the rules that
    rank by the promise of those families alone, 'looser gap' for the rules computed with the looser gap definition.
    """
    rows = []
    for min_fit in [float(CFG["min_fit"])] + [float(v) for v in CFG["fit_sensitivity"]]:
        eligible = fit[fit.fit >= min_fit]
        pick = st.choose(fit, min_fit, quadrant.future_score)[0] if len(eligible) else "none"
        rows.append({"rule": f"fit >= {min_fit:.0%}", "ranked_by": "gap contribution", "pick": pick,
                     "firms_compared": len(eligible)})
    for min_fit in [float(CFG["min_fit"])] + [float(v) for v in CFG["fit_sensitivity"]]:
        eligible = fit[(fit.fit >= min_fit) & fit.gap_quality.notna()]
        rows.append({"rule": f"fit >= {min_fit:.0%}", "ranked_by": "gap quality only",
                     "pick": eligible.gap_quality.idxmax() if len(eligible) else "none", "firms_compared": len(eligible)})
    eligible = fit[fit.fit >= float(CFG["min_fit"])]
    for column, label in [("gap_families", "gap families only"), ("share_of_gap", "share of the gap")]:
        rows.append({"rule": f"fit >= {float(CFG['min_fit']):.0%}", "ranked_by": label,
                     "pick": eligible[column].idxmax() if len(eligible) else "none", "firms_compared": len(eligible)})
    some = fit[fit.gap_families >= 10]
    rows.append({"rule": "no fit threshold (at least 10 gap families)", "ranked_by": "gap quality only",
                 "pick": some.gap_quality.idxmax() if len(some) else "none", "firms_compared": len(some)})
    rows.append({"rule": "no fit threshold", "ranked_by": "gap contribution", "pick": fit.gap_contribution.idxmax(),
                 "firms_compared": len(fit)})
    table = pd.DataFrame(rows)
    table["basis"] = np.where(table.ranked_by.str.contains("quality"), "quality", "size")
    if fit_loose is not None:
        extra = []
        eligible = fit_loose[fit_loose.fit >= float(CFG["min_fit"])]
        for label, column in (("gap contribution", "gap_contribution"), ("gap quality only", "gap_quality")):
            ranked = eligible[column].dropna()
            extra.append({"rule": f"{loose_label}, fit >= {float(CFG['min_fit']):.0%}", "ranked_by": label,
                          "pick": ranked.idxmax() if len(ranked) else "none", "firms_compared": len(ranked),
                          "basis": "looser gap"})
        table = pd.concat([table, pd.DataFrame(extra)], ignore_index=True)
    return table


def robustness_text(pick, ranking, profiles, sensitivity, runner, gap_areas, buyable):
    """The 'Is the choice robust?' paragraphs: what the pick depends on, and what each family of rules says."""
    name = short(pick, 40)
    cmp = sensitivity[sensitivity.firms_compared.ge(2)]
    size, quality = cmp[cmp.basis == "size"], cmp[cmp.basis == "quality"]
    loose = sensitivity[sensitivity.basis == "looser gap"] if "basis" in sensitivity else sensitivity.iloc[0:0]
    listing = ", ".join(f"{short(f, 40)} ({ranking.loc[f, 'gap_contribution']:.0f})" for f in ranking.index[ranking.eligible])
    first = (f"Eligible firms (at least {float(CFG['min_fit']):.0%} of their new families in the gap): {listing} "
             "(quality-weighted families added to the gap).")
    depends = []
    if len(gap_areas) == 1:
        depends.append(f"the gap is a single area ({gap_areas[0].lower()}), so the choice is a choice of who holds that "
                       "area")
    if name and pick in buyable and len(buyable) == 1:
        depends.append(f"{name} is the only scored firm judged buyable (`acquirable` in config/magic_quadrant.yaml, "
                       "from public sources, not from patents)")
    gq = float(ranking.loc[pick, "gap_quality"])
    lines = [first + (" The choice depends on: " + "; ".join(depends) + "." if depends else "")]
    if len(size):
        won = int((size.pick == pick).sum())
        lines.append(f"Rules that rank by how many gap families a firm adds (gap contribution, gap families, share of "
                     f"the gap) choose {name} in {won} of {len(size)} cases; they differ mostly in the fit threshold, "
                     "so they are largely one test, not independent confirmations.")
    if len(quality):
        others = quality.loc[quality.pick != pick]
        if others.empty:
            lines.append(f"Rules that rank by the quality of the gap families alone also choose {name}.")
        else:
            lines.append("Rules that rank by the quality of the gap families alone (100 = the average new family of the "
                         f"scored firms; {name}'s gap families score {gq:.0f}) choose "
                         + "; ".join(f"{short(r.pick, 40)} ({r.rule})" for r in others.itertuples())
                         + ". " + (f"The plan B is {short(runner[0], 40)} ({profiles.loc[runner[0], 'deal_form']}): "
                                    f"it fits less of the gap but its gap families are more promising."
                                    if runner and runner[0] in profiles.index else
                                    "No other scored firm has enough of its new families in the gap to be a scored "
                                    "plan B (see the alternatives below)."))
    if len(loose):
        areas = sensitivity.attrs.get("looser_areas", [])
        by_rule = "; ".join(f"{short(r.pick, 40)} when ranked by {r.ranked_by}" for r in loose.itertuples())
        lines.append("With a looser gap that also counts " + (", ".join(areas) or "the areas just below the growth line")
                     + f", the choice becomes: {by_rule}. The answer depends on how the gap is drawn: the pick is "
                     "conditional on the one-area gap.")
    return lines


def first_upper(text):
    """'a scored firm (...)' -> 'A scored firm (...). ' (the rest of the sentence keeps its capitals); '' stays ''."""
    return f"{text[:1].upper()}{text[1:]}. " if text else ""


def ordinal(n):
    n = int(n)
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def alternative_facts(firm, alt_fit, quadrant, summary, years):
    """The measured facts about an alternative: scored or not (its place on the Step 2 lists), and its fit."""
    parts = []
    if firm in quadrant.index and quadrant.loc[firm, "group"] not in ("client",):
        parts.append(f"a scored firm ({quadrant.loc[firm, 'group']} of the quadrant)")
    else:
        row = summary.set_index("clean_name").reindex([firm]).iloc[0]
        lists = [f"{ordinal(row[col])} on the {name} list" for col, name in
                 (("rank_present_weight", "present-weight"), ("rank_emerging", "emerging")) if pd.notna(row[col])]
        parts.append("not among the scored firms" + (f" ({' and '.join(lists)} of Step 2)" if lists else ""))
    if firm in alt_fit.index:
        y0, y1 = years["newest_years"]
        parts.append(f"{pct(alt_fit.loc[firm, 'fit'])} of its {y0}-{y1} families in the gap (the fit rule asks "
                     f"{float(CFG['min_fit']):.0%})")
    return "; ".join(parts)


def profile(firm, data, areas, prio, links, client_ids, gap_areas, cmap, quadrant, quality, years, concentration):
    """Everything to explain about one firm: VRIO, scope, size, experience, ambidexterity, overlap,
    the stance of its competence for the client, the form of the deal and the measurable risks."""
    ids = set(links.loc[links.firm == firm, "docdb_family_id"])
    newest = st.in_years(areas, prio, years["newest_years"])
    own_new = newest[newest.docdb_family_id.isin(ids)]
    in_gap = own_new[own_new.area.isin(gap_areas)]
    core = in_gap.area.value_counts().idxmax()
    rank, credit_share, holders = st.firm_rank_in_area(areas, links, years["recent_years"], prio, firm, core)
    persistence = st.persistence(areas, prio, ids, core, years["persistence_years"])
    cit_share = st.citation_share(data["citations"], areas, prio, ids, core, years["citation_years"],
                                  int(CFG["citation_horizon"]))
    fam_share = st.family_share(areas, prio, ids, core, years["citation_years"])
    spec_core = st.specialisation(areas, ids, years["recent_years"], prio).get(core, np.nan)
    q = quadrant.loc[firm]
    influence = data["present"].influence.get(firm, np.nan)
    gap_quality = 100 * quality.reindex(in_gap.docdb_family_id.unique()).mean() / quality.mean()
    answers = st.vrio_from_patents(influence, gap_quality, rank, int(CFG["rare_top_rank"]),
                                   int(CFG["rare_partly_rank"]), persistence, int(CFG["min_persistence_years"]),
                                   cit_share, fam_share)
    org = CFG.get("organization", {}).get(firm)
    answers["organization"] = st.normalise_answer(org["answer"]) if org else None
    # scope, size, experience, ambidexterity
    cpc = data["cpc"][data["cpc"].docdb_family_id.isin(own_new.docdb_family_id.unique())]
    cpc = cpc[~st.clean_symbol(cpc.cpc_class_symbol).str.startswith("Y")]        # Y02/Y04 are tags, not technologies
    subclasses = st.clean_symbol(cpc.cpc_class_symbol).str[:4]
    n_new = own_new.docdb_family_id.nunique()
    newest_rows = data["newest"][data["newest"].owners.fillna("").str.split("; ").map(lambda o: firm in o)]
    first_year = data["summary"].set_index("clean_name").first_year.get(firm, np.nan)
    candidates = quadrant[quadrant.group.isin(["Leader", "Challenger", "Visionary", "Niche player"])]
    # appropriability outside China and freedom to operate (measurable risks)
    recent_ids = [i for i in ids if years["recent_years"][0] <= prio.get(i, 0) <= years["recent_years"][1]]
    apps = data["apps"][data["apps"].docdb_family_id.isin(recent_ids)]
    offices_per_family = apps.groupby("docdb_family_id").appln_auth.agg(lambda s: set(s.str.strip()) - {"WO"})
    first = fi.first_office(fi.parse_dates(data["apps"][data["apps"].docdb_family_id.isin(recent_ids)]),
                            ["CN", "US", "JP", "KR", "DE", "EP", "WO"])
    others = [h for h in str(concentration.loc[core, "top_holders"]).split("; ") if not h.startswith(firm + " (")]
    overlap = st.overlap(data["cpc"], prio, client_ids, ids, years["recent_years"])
    cross = st.cross_citations(data["citations"], client_ids, ids)
    stance_for_client = cmap.loc[core, "stance"]
    move, complement, reason = st.deal_form(stance_for_client, q.group, bool(q.buyable))
    return {
        "firm": firm, "group": q.group, "buyable": bool(q.buyable), "stability": q.stability,
        "present_score": q.present_score, "future_score": q.future_score,
        "present_rank_among_candidates": candidates.present_score.rank(ascending=False).get(firm, np.nan),
        "future_rank_among_candidates": candidates.future_score.rank(ascending=False).get(firm, np.nan),
        "core_area": core, "newest_families": n_new, "newest_in_core_area": int((own_new.area == core).sum()),
        "rank_in_core_area": rank, "credit_share_in_core_area": credit_share, "holders_of_core_area": holders,
        "specialisation_in_core_area": spec_core, "years_active_in_core_area": persistence,
        "citation_share_in_core_area": cit_share, "family_share_in_core_area": fam_share,
        "influence": influence, "gap_quality": gap_quality,
        "value": answers["value"], "rarity": answers["rarity"], "imitability": answers["imitability"],
        "organization": answers["organization"] or "not assessed",
        "organization_evidence": org["evidence"] if org else "",
        "vrio_verdict": st.vrio_verdict(answers),
        "scope_areas": int(own_new.area.nunique()), "scope_subclasses": int(subclasses.nunique()),
        "share_outside_b60l": float(1 - cpc.groupby("docdb_family_id").cpc_class_symbol.agg(
            lambda s: st.clean_symbol(s).str[:4].eq("B60L").all()).mean()) if len(cpc) else np.nan,
        "families_per_year": n_new / (years["newest_years"][1] - years["newest_years"][0] + 1),
        "inventors_per_family": float(newest_rows.n_inventors.mean()) if len(newest_rows) else np.nan,
        "first_year_in_sector": first_year,
        "experience_years": LAST_COMPLETE_YEAR - first_year + 1 if pd.notna(first_year) else np.nan,
        "experience_left_censored": bool(first_year == YEAR_MIN),
        "new_combination_share": float(newest_rows.new_pair.mean()) if len(newest_rows) else np.nan,
        "acquirer_knows_target": overlap["acquirer_knows_target"],
        "target_knows_acquirer": overlap["target_knows_acquirer"],
        "overlap_reading": st.overlap_cell(overlap["acquirer_knows_target"], overlap["target_knows_acquirer"],
                                           float(CFG["overlap_threshold"])),
        "client_cites_target": cross["client_cites_target"], "target_cites_client": cross["target_cites_client"],
        "first_filed_in_cn": float(first.eq("CN").mean()) if len(first) else np.nan,
        "filed_outside_cn": float(offices_per_family.map(lambda o: bool(o - {"CN"})).mean())
        if len(offices_per_family) else np.nan,
        "other_top_holders_of_core_area": "; ".join(others),
        "stance_for_client": stance_for_client, "deal_form": move, "deal_complement": complement,
        "deal": st.deal_name(move, complement), "deal_reason": reason,
    }


def client_ranks_text(tobe):
    """Where Toyota is the largest, second- or third-largest patent holder (client_technology_map.csv, client_rank)."""
    names = {1: "the largest", 2: "the second-largest", 3: "the third-largest"}
    parts = []
    for rank, name in names.items():
        areas = [a[:1].lower() + a[1:] for a in tobe.index[tobe.client_rank.eq(rank)]]
        if areas:
            count = f"{len(areas)} of the {len(tobe)} areas" if not parts else str(len(areas))
            parts.append(f"{name} in {count} (" + "; ".join(areas) + ")")
    if not parts:
        return ""
    text = parts[0] if len(parts) == 1 else ", ".join(parts[:-1]) + " and " + parts[-1]
    years = f"{CFG['recent_years'][0]}-{CFG['recent_years'][1]}"
    return f"Among the patent holders of {years}, Toyota is {text} (`client_technology_map.csv`, `client_rank`)."


def competence_text(p):
    """The competence the target brings, in plain words with its numbers."""
    place = {1: "the largest holder", 2: "the second-largest holder", 3: "the third-largest holder"}
    where = place.get(int(p.rank_in_core_area), f"number {int(p.rank_in_core_area)} among {p.holders_of_core_area} "
                                                 "holders") if pd.notna(p.rank_in_core_area) else "a holder"
    return (f"{p.core_area.lower()} technology ({p.newest_in_core_area} new families in "
            f"{CFG['newest_years'][0]}-{CFG['newest_years'][1]}, {where} of the area since {CFG['recent_years'][0]})")


# ================================================================ charts

def charts(tobe, ranking, profiles, pick, gap_areas, sector_share):
    chart_client_map(tobe, pick, gap_areas, sector_share)
    chart_fit(ranking, pick)
    chart_competences(profiles, pick)
    chart_overlap(profiles, pick)
    chart_deal(profiles.loc[pick], pick)
    chart_quadrant(pick)


def chart_client_map(tobe, pick, gap_areas, sector_share):
    """01: the client map, AS-IS (filled) and TO-BE with the pick (hollow, orange, arrow)."""
    from quadrant import place_labels
    fig, ax = plt.subplots(figsize=(12.5, 7.8))
    biggest = max(tobe.client_families_recent.max(), tobe.families_recent_to_be.max())
    size = lambda n: 60 + 2200 * n / biggest
    colours = {"strength": NAVY, "gap to close": ORANGE, "thin, slower": MID}
    xs = pd.concat([tobe.appropriability, tobe.loc[gap_areas, "appropriability_to_be"]])
    ys = 100 * pd.concat([tobe.position, tobe.loc[gap_areas, "position_to_be"]])
    ax.set_xlim(xs.min() - 0.25, xs.max() + 0.85)
    ax.set_yscale("log")
    ax.set_ylim(ys.min() / 1.6, ys.max() * 1.9)
    for area, r in tobe.iterrows():
        ax.scatter(r.appropriability, 100 * r.position, s=size(r.client_families_recent), color=colours[r.role],
                   alpha=0.85, zorder=3, edgecolor="white", linewidth=0.8)
    for area in gap_areas:
        r = tobe.loc[area]
        ax.scatter(r.appropriability_to_be, 100 * r.position_to_be, s=size(r.families_recent_to_be),
                   facecolor="none", edgecolor=ORANGE, linewidth=2, zorder=4)
        ax.annotate("", xy=(r.appropriability_to_be, 100 * r.position_to_be),
                    xytext=(r.appropriability, 100 * r.position),
                    arrowprops=dict(arrowstyle="-|>", color=ORANGE, lw=1.8, connectionstyle="arc3,rad=-0.25",
                                    shrinkA=6, shrinkB=np.sqrt(size(r.families_recent_to_be)) / 2),
                    zorder=4)
    # labels: one per bubble (AS-IS and TO-BE), placed where they overlap neither bubbles nor other labels
    fig.canvas.draw()
    to_pt = 72 / fig.dpi
    points, names, colours_text, radii = [], [], [], []
    for area, r in tobe.iterrows():
        points.append((r.appropriability, 100 * r.position, r.client_families_recent))
        names.append(f"{area} ({r.role}; {r.stance})")
        colours_text.append(colours[r.role] if r.role != "thin, slower" else GREY)
    for area in gap_areas:
        r = tobe.loc[area]
        points.append((r.appropriability_to_be, 100 * r.position_to_be, r.families_recent_to_be))
        names.append(f"TO-BE, portfolios combined with {short(pick)}: {100 * r.position_to_be:.1f}% of {area.lower()}")
        colours_text.append(ORANGE)
    display = [tuple(v * to_pt for v in ax.transData.transform((x, y))) for x, y, _ in points]
    radii = [np.sqrt(size(n)) / 2 for _, _, n in points]
    widths = [len(n) * 4.3 for n in names]
    bubbles = [(px - rad, py - rad, px + rad, py + rad) for (px, py), rad in zip(display, radii)]
    line_y = ax.transData.transform((xs.min(), 100 * sector_share))[1] * to_pt     # keep labels off the dashed line
    x0, x1 = (v * to_pt for v in ax.transAxes.transform([(0, 0), (1, 0)])[:, 0])
    legend_box = tuple(v * to_pt for v in ax.transAxes.transform([(0.68, 0.72), (1, 1)]).ravel())
    avoid = bubbles + [(x0, line_y - 4, x1, line_y + 4), legend_box]
    offsets = place_labels(display, widths, [9] * len(names), avoid=avoid, radius=radii)
    for (x, y, _), name, colour, (dx, dy) in zip(points, names, colours_text, offsets):
        ax.annotate(name, (x, y), xytext=(dx, dy), textcoords="offset points", fontsize=7.5, color=colour,
                    ha="left" if dx >= 0 else "right", va="bottom", zorder=5,
                    weight="bold" if colour == ORANGE else "normal")
    ax.axhline(100 * sector_share, color=GREY, lw=0.9, ls="--")
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:g}%"))
    ax.yaxis.set_minor_formatter(matplotlib.ticker.FuncFormatter(
        lambda v, _: f"{v:g}%" if f"{v:g}"[0] in "25" else ""))
    ax.set(xlabel=f"Appropriability: granted offices per Toyota family (inventions first filed "
                  f"{CFG['decided_years'][0]}-{CFG['decided_years'][1]})",
           ylabel="Competitive position: Toyota's share of the area's families, 2018-2022 (log scale)",
           title="Toyota's charging technologies, AS-IS and TO-BE (bubble = Toyota's families 2018-2022)")
    handles = [plt.scatter([], [], s=120, color=c, label=k) for k, c in colours.items()]
    handles.append(plt.scatter([], [], s=120, facecolor="none", edgecolor=ORANGE, linewidth=2,
                               label=f"TO-BE scenario: Toyota and {short(pick)}\nportfolios combined"))
    handles.append(plt.Line2D([], [], color=GREY, lw=0.9, ls="--",
                              label=f"Toyota's share of the sector ({100 * sector_share:.1f}%):\n"
                                    "above = differentiating, below = basic"))
    ax.legend(handles=handles, frameon=False, fontsize=8, loc="upper right")
    ax.grid(alpha=0.2)
    save_figure(fig, "01_client_map_as_is_to_be.png")


def chart_fit(ranking, pick):
    """02: what each firm brings to the gap: fit (x) and quality (y), bubble = its newest families in the gap."""
    fig, ax = plt.subplots(figsize=(11, 6.5))
    shown = ranking[ranking.gap_families > 0]
    biggest = shown.gap_families.max()
    for f, r in shown.iterrows():
        colour = ORANGE if f == pick else GROUP_COLOURS.get(r.group, GREY)
        ax.scatter(100 * r.fit, r.gap_quality, s=30 + 1500 * r.gap_families / biggest, color=colour, alpha=0.8,
                   edgecolor="white", zorder=3 + (f == pick))
        if r.eligible or r.gap_families >= 40:
            ax.annotate(short(f) + (" (chosen)" if f == pick else ""), (100 * r.fit, r.gap_quality),
                        xytext=(8, 4), textcoords="offset points", fontsize=8,
                        color=ORANGE if f == pick else NAVY, weight="bold" if f == pick else "normal")
    ax.set_xlim(-3, 120)
    ax.axvline(100 * float(CFG["min_fit"]), color=GREY, lw=0.9, ls="--")
    ax.axhline(100, color=GREY, lw=0.9, ls=":")
    ax.text(100 * float(CFG["min_fit"]) + 1, ax.get_ylim()[1], "fills the gap →", va="top", fontsize=8, color=GREY)
    handles = [plt.scatter([], [], s=100, color=c, label=g) for g, c in GROUP_COLOURS.items()]
    handles.append(plt.scatter([], [], s=100, color=ORANGE, label="chosen"))
    ax.legend(handles=handles, frameon=False, fontsize=8, loc="lower right", title="Magic Quadrant group",
              title_fontsize=8)
    y0, y1 = CFG["newest_years"]
    ax.set(xlabel=f"Fit: share of the firm's {y0}-{y1} families in Toyota's gap (%)",
           ylabel="Quality in the gap (100 = average new family of the scored firms, Step 4)",
           title=f"Who fills Toyota's gap (bubble = the firm's {y0}-{y1} families in the gap)")
    ax.grid(alpha=0.2)
    save_figure(fig, "02_candidate_fit.png")


def chart_competences(profiles, pick):
    """03: VRIO grid of the profiled firms, with the verdict, and their scope, size, experience, ambidexterity."""
    keys = list(st.VRIO)
    n_candidates = int(profiles.attrs.get("n_candidates", 0))
    fig, ax = plt.subplots(figsize=(14, 1.2 + 1.35 * len(profiles)))
    for i, (f, r) in enumerate(profiles.iterrows()):
        for j, k in enumerate(keys):
            a = r[k]
            ax.add_patch(plt.Rectangle((j, i), 0.94, 0.86, color=ANSWER_COLOURS.get(a, LIGHT)))
            ax.text(j + 0.47, i + 0.43, a, ha="center", va="center", color="white", fontsize=9, weight="bold")
        ax.text(-0.1, i + 0.43, short(f) + ("\n(chosen)" if f == pick else ""), ha="right", va="center",
                fontsize=9.5, color=ORANGE if f == pick else NAVY, weight="bold" if f == pick else "normal")
        since = f"{'before ' if r.experience_left_censored else ''}{int(r.first_year_in_sector)}"
        ambi = (f"present #{int(r.present_rank_among_candidates)}, future #{int(r.future_rank_among_candidates)}"
                f" of {n_candidates} candidates" if pd.notna(r.present_rank_among_candidates) else "future score only")
        text = (f"{r.vrio_verdict}\n"
                f"Core area: {r.core_area.lower()}, #{int(r.rank_in_core_area)} of {r.holders_of_core_area:,} holders "
                f"({pct(r.credit_share_in_core_area, 1)} of the credits), specialisation {r.specialisation_in_core_area:.1f}\n"
                f"Scope: {r.scope_areas} areas, {r.scope_subclasses} CPC subclasses  ·  Size: "
                f"{r.families_per_year:.0f} new families a year, {r.inventors_per_family:.1f} inventors each\n"
                f"Experience: in the sector since {since}  ·  Ambidexterity: {ambi}, "
                f"{pct(r.new_combination_share)} new CPC combinations")
        ax.text(4.25, i + 0.43, text, ha="left", va="center", fontsize=8.3, color=NAVY, linespacing=1.45)
    ax.set_xlim(-1.6, 12.5)
    ax.set_ylim(len(profiles), -0.25)
    ax.set_xticks([j + 0.47 for j in range(4)], [k.capitalize() for k in keys], fontsize=9)
    ax.xaxis.tick_top()
    ax.tick_params(length=0)
    ax.set_yticks([])
    ax.spines[:].set_visible(False)
    ax.set_title("Core competences in Toyota's gap: VRIO (V, R, I from patents; O from public sources) and profile",
                 pad=28, fontsize=11)
    save_figure(fig, "03_competences.png")


def chart_overlap(profiles, pick):
    """04: the integration paradox: how much each side knows of what the other knows (CPC main groups)."""
    t = float(CFG["overlap_threshold"])
    fig, ax = plt.subplots(figsize=(8.5, 7))
    texts = {(0, 0): "room for innovation,\nlow conflict\n(Nvidia - Mellanox)",
             (0, 1): "opportunity to learn,\nhigh conflict\n(Lenovo - IBM PC)",
             (1, 0): "opportunity to specialise,\nlow conflict\n(Cisco - Linksys)",
             (1, 1): "opportunity to innovate,\nhigh conflict\n(HP - Compaq)"}
    for (i, j), text in texts.items():                 # captions at the top of each cell, away from the firms
        x = t / 2 if i == 0 else t + (1 - t) / 2
        y = t - 0.03 if j == 0 else 0.97
        ax.text(x, y, text, ha="center", va="top", fontsize=9, color=MID)
    ax.axvline(t, color=GREY, lw=0.9)
    ax.axhline(t, color=GREY, lw=0.9)
    for f, r in profiles.iterrows():
        colour = ORANGE if f == pick else NAVY
        ax.scatter(r.acquirer_knows_target, r.target_knows_acquirer, s=160, color=colour, zorder=3)
        ax.annotate(f"{short(f)}\n(Toyota cites it {r.client_cites_target}x, it cites Toyota {r.target_cites_client}x)",
                    (r.acquirer_knows_target, r.target_knows_acquirer), xytext=(8, 6), textcoords="offset points",
                    fontsize=8, color=colour)
    ax.set(xlim=(0, 1), ylim=(0, 1),
           xlabel="Toyota knows the target: share of the target's CPC main groups where Toyota also files",
           ylabel="The target knows Toyota: share of Toyota's CPC main groups where the target files",
           title="Acquirer-target overlap, families 2018-2022 (the integration paradox)")
    ax.xaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1))
    ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1))
    save_figure(fig, "04_overlap.png")


def chart_quadrant(pick):
    """06: the Step 5 Magic Quadrant again, with the recommended firm in orange (the course's convention)."""
    spec = importlib.util.spec_from_file_location("magic_quadrant_step5", ROOT / "src" / "06_magic_quadrant.py")
    step5 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(step5)
    table = read_table("quadrant_file", index_col="firm")
    for col in ("reading", "shares_portfolio_with"):
        table[col] = table[col].fillna("") if col in table else ""
    if "borderline" not in table:
        table["borderline"] = False
    if "newest_families" not in table:                  # bubble size: the firm's newest families (Step 4)
        future = read_table("future_file", index_col="firm")
        table["newest_families"] = future.newest_families.reindex(table.index).fillna(1).astype(int) \
            if "newest_families" in future else 1
    _, fm, pm = step5.q.quadrant_group(table.future_score, table.present_score, CFG["client"])
    step5.draw(table, fm, pm, CFG["client"], path=STEP6_DIR / "06_quadrant_recommendation.png", highlight=pick)


def chart_deal(p, pick):
    """05: the speed vs appropriability chart, with the recommended form of the deal."""
    fig, ax = plt.subplots(figsize=(9, 6))
    for mode, (x, y) in st.MODES.items():
        chosen = mode == p.deal_form
        extra = mode == p.deal_complement
        colour = ORANGE if chosen else (TEAL if extra else MID)
        ax.scatter(x, y, s=260 if chosen or extra else 120, color=colour, zorder=3)
        tag = " ← recommended" if chosen else (" ← with it" if extra else "")
        ax.annotate(mode + tag, (x, y), xytext=(-10 if x > 8 else 10, 0), textcoords="offset points",
                    ha="right" if x > 8 else "left", va="center", fontsize=9, color=colour,
                    weight="bold" if chosen or extra else "normal")
    ax.set(xlim=(0, 13), ylim=(1, 10), xticks=[], yticks=[],
           xlabel="speed: how fast the client gets the competence →",
           ylabel="appropriability: how much of the value it keeps →",
           title=f"Ways to get the competence: Toyota and {short(pick)} ({p.stance_for_client} for Toyota)\n"
                 f"recommended: {p.deal}")
    ax.text(12.9, 1.2, "indicative positions", ha="right", fontsize=7, color=MID)
    save_figure(fig, "05_deal_form.png")


# ================================================================ the text for the deck

def pct(v, digits=0):
    return f"{100 * v:.{digits}f}%" if pd.notna(v) else "n/a"


def report(pick, sentence, tobe, ranking, profiles, sensitivity, gap_areas, data, sector_share, alt_facts=None):
    p = profiles.loc[pick]
    g = tobe.loc[gap_areas[0]]
    q_manifest = OUTPUT_DIR / "step5" / "quadrant_manifest.json"
    n_versions = json.loads(q_manifest.read_text(encoding="utf-8")).get("pairs", "all") if q_manifest.is_file() else "all"
    no_self = float(data["present"].get("influence_without_self_citations", pd.Series(dtype=float)).get(pick, np.nan))
    growth = data["growth"]
    fam = growth[(growth.level == "family") & (growth["base year"] == 2010)].set_index("scope")
    sector_cagr, all_cagr = fam.loc[fam.index != "all patents", "CAGR (%)"].iloc[0], fam.loc["all patents", "CAGR (%)"]
    sub = data["subfields"]
    comparable = sub[sub.growth_status.eq("comparable_base")].sort_values("relative_growth_index")
    title = lambda code: st.CPC_TITLES.get(code, code)
    fastest = ", ".join(f"{title(r.cpc_subgroup)} ({r.cpc_subgroup}, {r.relative_growth_index:.1f}x)"
                        for r in comparable.tail(3)[::-1].itertuples())
    slowest = ", ".join(f"{title(r.cpc_subgroup)} ({r.cpc_subgroup}, {r.relative_growth_index:.2f}x)"
                        for r in comparable.head(3).itertuples())
    strengths = tobe[tobe.role == "strength"].sort_values("specialisation", ascending=False)
    fading = tobe[tobe.relative_growth < 1].sort_values("relative_growth")
    runner = [f for f in ranking.index[ranking.eligible] if f != pick]
    ctx = CFG.get("client_context", {})
    risks = CFG.get("qualitative_risks", {}).get(pick, {})
    quadrant_buyable = [f for f in ranking.index if bool(ranking.loc[f, "buyable"])]
    lines = [
        f"# Step 6 · Recommendation for {CFG['client'].title()}",
        "",
        "Generated by `python src/07_recommendation.py` from the outputs of Steps 1-5 (do not edit by hand: change",
        "`config/recommendation.yaml` and rerun). Figures in `outputs/step6/`; method in `docs/step6_method_notes.md`.",
        "",
        "## The recommendation",
        "",
        f"**{sentence}**",
        "",
        f"Form of the deal: **{p.deal}** — {p.deal_reason}. The competence is **{p.stance_for_client}** for Toyota "
          "(core is owned, specialised is shared, generic is bought).",
        "",
        "## Three arguments (one chart each)",
        "",
        f"**1. Why this company?** (`03_competences.png`, quadrant of Step 5) {short(pick, 40)} is a {p.group} of the "
        f"Magic Quadrant (present score {p.present_score:.1f}, future score {p.future_score:.1f}; same group in "
        f"{pct(p.stability)} of the {n_versions} versions). In {p.core_area.lower()} it is "
        f"{'the largest' if p.rank_in_core_area == 1 else 'number ' + str(int(p.rank_in_core_area))} of "
        f"{p.holders_of_core_area:,} patent holders since {CFG['recent_years'][0]} ({pct(p.credit_share_in_core_area, 1)} "
        f"of the area's patent credits), {p.specialisation_in_core_area:.1f} times more specialised there than the "
        f"sector, and has filed in it in {p.years_active_in_core_area} of the "
        f"{CFG['persistence_years'][1] - CFG['persistence_years'][0] + 1} years {CFG['persistence_years'][0]}-"
        f"{CFG['persistence_years'][1]}. VRIO: value {p.value}, rarity {p.rarity}, imitability {p.imitability}, "
        f"organization {p.organization} → **{p.vrio_verdict}**. Its patents of {CFG['decided_years'][0]}-"
        f"{CFG['decided_years'][1]} are cited "
        f"{p.influence:.1f} times the average family of the same year and office"
        + (f" ({no_self:.1f} without the citations from its own later families)" if no_self == no_self else "")
        + f", but its {CFG['newest_years'][0]}-{CFG['newest_years'][1]} families in the gap are "
        f"{'more' if p.gap_quality >= 100 else 'less'} promising than the average new family of the scored firms ({p.gap_quality:.0f}): "
        "it brings scale and an installed base more than breakthrough inventions.",
        "",
        f"**2. Why does it fit Toyota?** (`01_client_map_as_is_to_be.png`, `02_candidate_fit.png`) Toyota is "
        f"specialised in {len(strengths)} of the {len(tobe)} technology areas "
        f"({'; '.join(a.lower() for a in strengths.index[:4])}; ...). Its only thin area that grows faster than the "
        f"sector is **{gap_areas[0].lower()}** (families x{g.families_recent / max(g.families_past, 1):.1f} from "
        f"{CFG['past_years'][0]}-{CFG['past_years'][1]} to {CFG['recent_years'][0]}-{CFG['recent_years'][1]}, "
        f"{g.relative_growth:.1f} times the sector's growth), where Toyota holds {pct(g.position, 1)} of the families "
        f"against {pct(sector_share, 1)} of the sector. {pct(p.newest_in_core_area / p.newest_families)} of "
        f"{short(pick, 40)}'s new families fall there; Toyota's and {short(pick, 40)}'s portfolios together hold "
        f"{pct(g.position_to_be, 1)} of the area's families (the TO-BE scenario: what access to its technology could "
        "add; the deal gives access on negotiated terms, not ownership of its patents). Overlap (`04_overlap.png`): "
        "Toyota files in "
        f"{pct(p.acquirer_knows_target)} of its technology groups and it in {pct(p.target_knows_acquirer)} of "
        f"Toyota's → {p.overlap_reading}."
        + (f" {ctx['ties_to_target'][pick].strip()}" if pick in ctx.get("ties_to_target", {}) else "")
        + (f"\n\n**Why Toyota needs it.** {ctx['why_the_gap'].strip()}" if ctx.get("why_the_gap") else ""),
        "",
        f"**3. Why this form?** (`05_deal_form.png`) {p.core_area} is {p.stance_for_client} for Toyota: "
        f"it sits on the {CFG['areas'][p.core_area]['side']} between car and station, so it is tied to Toyota's "
        f"vehicles but is not where Toyota's advantage lies today: share it, do not own it. {short(pick, 40)} is a "
        f"{p.group} ({p.deal_reason.split(': ', 1)[-1]})"
        + (" that Toyota could buy" if p.buyable else ", too large or state-owned to buy") +
        f". The {p.deal_form} is fast;"
        + (f" the {p.deal_complement} makes it an {p.deal.split(' (')[0]}: the stake aligns incentives and can carry a "
           "board seat and an option to buy later, if they are negotiated, at a fraction of the price of an "
           "acquisition, while the technology proves itself."
           if p.deal_complement == "corporate venturing (minority stake)" else
           (f" the {p.deal_complement} keeps an option to buy later." if p.deal_complement else "")),
        "",
        "## Risks",
        "",
        f"- **Freedom to operate.** The other main holders of {p.core_area.lower()} are "
        + "; ".join(short(h.rsplit(" (", 1)[0], 40) + " (" + h.rsplit(" (", 1)[1]
                    for h in p.other_top_holders_of_core_area.split("; ") if h) +
        "; check their claims before any product. "
        f"{pct(p.first_filed_in_cn)} of {short(pick, 40)}'s families of {CFG['recent_years'][0]}-"
        f"{CFG['recent_years'][1]} were first filed in China and only {pct(p.filed_outside_cn)} were also filed "
        f"outside China: its patents protect the technology in China, much less elsewhere (in the area, Toyota's "
        f"families are granted in {g.appropriability:.2f} offices on average, the two portfolios combined in "
        f"{g.appropriability_to_be:.2f}).",
        f"- **Integration or relationship.** Knowledge flows between the two portfolios are thin (Toyota cites "
        f"{short(pick, 40)} {p.client_cites_target} times, it cites Toyota {p.target_cites_client} times): set up a "
        "steering committee, agree background and foreground IP, and keep the key inventors "
        f"({p.inventors_per_family:.1f} inventors per family, {p.families_per_year:.0f} new families a year).",
    ]
    for key, label in (("price", "Price"), ("co_investors", "Co-investors"), ("technology", "Technology")):
        if key in risks:
            lines.append(f"- **{label}.** {risks[key].strip()}")
    lines += [
        "",
        "## Is the choice robust?",
        "",
        *robustness_text(pick, ranking, profiles, sensitivity, runner, gap_areas, quadrant_buyable),
        "",
        *([("Alternatives a board will ask about: "
            + " ".join(f"**{short(k, 40)}.** {first_upper((alt_facts or {}).get(k, ''))}" + v.strip()
                       for k, v in CFG["alternatives"].items())), ""]
          if CFG.get("alternatives") else []),
        "## Closing the loop: the client's three questions",
        "",
        f"1. **How is the sector doing overall?** Growing: EV-charging families grew {sector_cagr:.1f}% a year from "
        f"2010 to {LAST_COMPLETE_YEAR}, against {all_cagr:.1f}% for all patents (Step 1); 2023-2025 are incomplete, "
        "not a decline.",
        f"2. **Which segments grow, which fade?** Fastest-growing subgroups relative to the sector (Step 2): {fastest}; "
        f"fading: {slowest}. By technology area: {tobe.relative_growth.idxmax().lower()} grows fastest "
        f"({tobe.relative_growth.max():.1f}x the sector); "
        + ", ".join(f"{a.lower()} ({r.relative_growth:.2f}x)" for a, r in fading.head(2).iterrows())
        + " grow slower than the sector.",
        f"3. **Who to buy or partner with?** {sentence}",
        "",
        "## Toyota as-is",
        "",
        client_ranks_text(tobe) + " " + ctx.get("has", "").strip(),
        "",
        "## Sources",
        "",
    ]
    sources = (list(ctx.get("sources", [])) + list(ctx.get("why_the_gap_sources", [])) + list(risks.get("sources", []))
               + list(CFG.get("alternatives_sources", [])))
    for f in profiles.index:
        sources += CFG.get("organization", {}).get(f, {}).get("sources", [])
    lines += [f"- {s}" for s in dict.fromkeys(sources)]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    main()
