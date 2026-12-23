"""Step 6 · Matching the client's needs: choose one company, explain its competences, recommend the deal.

Pure pandas/numpy, no database: every function is checked on hand-computed examples in tests/test_step6.py.
Three tasks:
  1 Choose     map the client from AS-IS to TO-BE; the target must fill the client's gap, not only score well;
  2 Explain    core competences (VRIO from a technological perspective), scope, size, experience, ambidexterity,
               and the strategic stance of the competence for the client (core, non-core specialised, generic);
  3 Recommend  the form of the deal (acquisition, corporate venturing, alliance, joint venture, co-development,
               buy from the market), the acquirer-target overlap and the risks.

Input tables (one row per item, docdb_family_id as integer):
  cpc        docdb_family_id, cpc_class_symbol         (Step 4 cache: every CPC code of every sector family)
  prio       Series docdb_family_id -> priority year   (Step 3 cache)
  links      docdb_family_id, firm, share              (Step 0 harmonised applicants; share = fractional credit)
  members    appln_id, docdb_family_id, appln_auth, appln_kind, granted   (Step 3 cache)
"""
import numpy as np
import pandas as pd

from present_indicators import national_members

STANCES = ("core", "non-core specialised", "non-core generic")
VRIO = ("value", "rarity", "imitability", "organization")
# The verdict when a VRIO question is answered "no" (Barney, 1991)
VRIO_FAILURE = {"value": "competitive disadvantage", "rarity": "competitive parity",
                "imitability": "temporary advantage", "organization": "advantage left unexploited"}


# Official CPC titles of the sector's subgroups (scheme B60L, shortened), for the text of the deck
CPC_TITLES = {
    "B60L53/00": "charging methods (general)", "B60L53/10": "energy transfer station-vehicle",
    "B60L53/11": "DC charging controlled by the station", "B60L53/12": "inductive energy transfer",
    "B60L53/122": "driving the primary coil", "B60L53/124": "detection or removal of foreign bodies",
    "B60L53/126": "pairing vehicle and charging station", "B60L53/14": "conductive energy transfer",
    "B60L53/16": "connectors, plugs, sockets", "B60L53/18": "charging cables",
    "B60L53/20": "converters in the vehicle", "B60L53/22": "charging converters, construction",
    "B60L53/24": "charging with the propulsion converter", "B60L53/30": "charging stations, construction",
    "B60L53/302": "cooling of charging equipment", "B60L53/305": "communication interfaces",
    "B60L53/31": "charging columns", "B60L53/32": "charging during short stops",
    "B60L53/34": "contactless plug-like devices", "B60L53/35": "automatic positioning of charger and vehicle",
    "B60L53/36": "positioning the vehicle", "B60L53/37": "optical position determination",
    "B60L53/38": "positioning for inductive charging", "B60L53/39": "position-responsive primary coils",
    "B60L53/50": "stations with storage or generation", "B60L53/51": "photovoltaic at the station",
    "B60L53/52": "wind at the station", "B60L53/53": "batteries at the station", "B60L53/54": "fuel cells at the station",
    "B60L53/55": "capacitors at the station", "B60L53/56": "mechanical storage at the station",
    "B60L53/57": "off-grid charging stations", "B60L53/60": "monitoring or controlling charging stations",
    "B60L53/62": "control by charging parameters", "B60L53/63": "control by network capacity",
    "B60L53/64": "optimising energy costs", "B60L53/65": "identification of vehicles or batteries",
    "B60L53/66": "data transfer station-vehicle", "B60L53/665": "measuring, billing, payment",
    "B60L53/67": "controlling several charging stations", "B60L53/68": "remote monitoring or control",
    "B60L53/80": "exchanging batteries (battery swapping)", "B60L55/00": "vehicle-to-grid",
}


# ================================================================ technology areas (the units of the client map)

def clean_symbol(symbols):
    return symbols.astype(str).str.replace(" ", "", regex=False)


def family_areas(cpc, mapping):
    """One row per (family, technology area). mapping: area -> list of CPC codes (exact symbols, blanks ignored).

    Returns the table and the sector codes (B60L53/, B60L55/) that no area claims, so the caller can stop:
    a code left out would silently shrink an area.
    """
    code_to_area = {c.replace(" ", ""): area for area, codes in mapping.items() for c in codes}
    symbols = clean_symbol(cpc.cpc_class_symbol)
    sector_code = symbols.str.startswith(("B60L53/", "B60L55/"))
    unmapped = sorted(set(symbols[sector_code]) - set(code_to_area))
    out = pd.DataFrame({"docdb_family_id": cpc.docdb_family_id.astype("int64").to_numpy(),
                        "area": symbols.map(code_to_area).to_numpy()}).dropna().drop_duplicates()
    return out.reset_index(drop=True), unmapped


def in_years(table, prio, years):
    """Rows of a family table whose priority year is inside years (both ends included)."""
    y = table.docdb_family_id.map(prio)
    return table[y.between(*years)]


def area_growth(areas, prio, past, recent):
    """Annual families per area in two periods, and the growth relative to the whole sector (Step 2 rule).

    relative_growth = (area recent / area past) / (sector recent / sector past), with annual means; above 1 the
    area grows faster than the sector. Missing when the area had no family in the past period.
    """
    n_past, n_recent = past[1] - past[0] + 1, recent[1] - recent[0] + 1
    before = in_years(areas, prio, past).groupby("area").docdb_family_id.nunique()
    after = in_years(areas, prio, recent).groupby("area").docdb_family_id.nunique()
    out = pd.DataFrame({"families_past": before, "families_recent": after}).fillna(0).astype(int)
    sector = (prio.between(*recent).sum() / n_recent) / (prio.between(*past).sum() / n_past)
    annual = (out.families_recent / n_recent) / (out.families_past / n_past).replace(0, np.nan)
    out["relative_growth"] = annual / sector
    out["growth_pct"] = 100 * (annual - 1)
    return out


def specialisation(areas, ids, years, prio):
    """Revealed technological advantage of a portfolio in each area (Patel & Pavitt, 1997), inside `years`:

    (portfolio families in the area / portfolio families with an area) / (sector families in the area /
    sector families with an area). 1 = like the sector; above 1 the portfolio is specialised there.
    """
    a = in_years(areas, prio, years)
    sector = a.groupby("area").docdb_family_id.nunique() / a.docdb_family_id.nunique()
    own = a[a.docdb_family_id.isin(ids)]
    if own.empty:
        return pd.Series(0.0, index=sector.index)
    share = own.groupby("area").docdb_family_id.nunique() / own.docdb_family_id.nunique()
    return (share.reindex(sector.index, fill_value=0) / sector).rename("specialisation")


def granted_offices(members):
    """For each family: number of distinct offices that granted it (WO requests and EP translations excluded).

    "In how many markets is the invention actually protected": the client keeps the value of an invention only
    where a granted patent stops others (our proxy of appropriability, the x axis of the client map).
    """
    national = national_members(members)
    return national[national.is_granted].groupby("docdb_family_id").appln_auth.nunique()


def appropriability(areas, ids, years, prio, offices):
    """Mean number of granted offices per family of the portfolio in each area (families inside `years`)."""
    a = in_years(areas, prio, years)
    own = a[a.docdb_family_id.isin(ids)]
    values = own.assign(offices=own.docdb_family_id.map(offices).fillna(0))
    return values.groupby("area").offices.mean()


def area_concentration(areas, links, years, prio, top=4):
    """Who holds each area in `years`: active applicants, CR4 and HHI of the fractional credits, top holders.

    links: docdb_family_id, firm, share (one credit per family, split among its applicants as in Step 2).
    """
    a = in_years(areas, prio, years)
    held = a.merge(links, on="docdb_family_id")
    rows = {}
    for area, g in held.groupby("area"):
        credits = g.groupby("firm").share.sum().sort_values(ascending=False)
        shares = credits / credits.sum()
        rows[area] = {"active_applicants": len(credits), "cr4": shares.head(top).sum(),
                      "hhi": float((shares ** 2).sum()),
                      "top_holders": "; ".join(f"{f} ({s:.0%})" for f, s in shares.head(top).items())}
    return pd.DataFrame(rows).T


def firm_rank_in_area(areas, links, years, prio, firm, area):
    """Position of a firm among the holders of an area (1 = largest), its credit share, and the number of holders."""
    a = in_years(areas, prio, years)
    held = a[a.area == area].merge(links, on="docdb_family_id")
    credits = held.groupby("firm").share.sum()
    if firm not in credits.index:
        return np.nan, 0.0, len(credits)
    # ties (equal credits, to 9 decimals) are broken by name, so the rank does not depend on the sort algorithm
    order = credits.round(9).rename("credit").reset_index().sort_values(["credit", "firm"], ascending=[False, True])
    position = order.firm.tolist().index(firm) + 1
    return int(position), float(credits[firm] / credits.sum()), len(credits)


# ================================================================ 1. Choose: the client's map, AS-IS -> TO-BE

def stance(spec, side, cr4, cr4_specialised):
    """The strategic stance of an area for the client.

    core                 the client is specialised there (specialisation >= 1): its advantage depends on it;
    non-core specialised the client is thin there, but the technology is tied to the client's product (it sits on
                         the vehicle or on the vehicle-charger interface) or few firms hold it (CR4 >= cr4_specialised);
    non-core generic     the client is thin there, it is charging-station infrastructure, and many firms supply it.
    """
    if spec >= 1:
        return "core"
    if side in ("vehicle", "interface") or cr4 >= cr4_specialised:
        return "non-core specialised"
    return "non-core generic"


def client_role(spec, relative_growth):
    """Where the area sits in the AS-IS -> TO-BE plan of the client.

    strength      the client is specialised (keep and defend);
    gap to close  the client is thin AND the area grows faster than the sector: the TO-BE must move this bubble;
    thin, slower  the client is thin and the area grows no faster than the sector: buy from the market if needed.
    """
    if spec >= 1:
        return "strength"
    if relative_growth > 1:
        return "gap to close"
    return "thin, slower"


def client_gap_areas(areas, prio, client_ids, recent, past):
    """The client's gap: the technology areas where it is thin (specialisation < 1 in `recent`) and that grow faster
    than the sector (from `past` to `recent`). One rule for Steps 4, 5 and 6 (client_role "gap to close").

    Returns the gap areas, the client's specialisation in every area and the growth table.
    """
    growth = area_growth(areas, prio, past, recent)
    spec = specialisation(areas, client_ids, recent, prio).reindex(growth.index).fillna(0.0)
    roles = pd.Series([client_role(s, g) for s, g in zip(spec, growth.relative_growth.fillna(0))], index=growth.index)
    return list(roles.index[roles.eq("gap to close")]), spec, growth


def position(areas, ids, years, prio):
    """Share of each area's families (priority in `years`) held by the portfolio (full counting): its weight in the
    area. Unlike the specialisation, adding a target's families can only move it up, so it shows the TO-BE."""
    a = in_years(areas, prio, years)
    total = a.groupby("area").docdb_family_id.nunique()
    own = a[a.docdb_family_id.isin(ids)].groupby("area").docdb_family_id.nunique()
    return (own.reindex(total.index, fill_value=0) / total).rename("position")


def client_map(areas, prio, client_ids, recent, decided, past, offices, sides, concentration, cr4_specialised):
    """One row per technology area: the client's AS-IS position and the area's dynamics.

    y (competitive position, basic -> differentiating): the client's share of the area's families in `recent`
    years (position); the client is specialised (differentiating) where this share is above its share of the whole
    sector, i.e. specialisation >= 1;
    x (appropriability): granted offices per client family with priority years in `decided` (old enough to be granted);
    bubble: the client's families in `recent`; role and stance as defined above.
    """
    growth = area_growth(areas, prio, past, recent)
    spec = specialisation(areas, client_ids, recent, prio)
    recent_own = in_years(areas, prio, recent)
    recent_own = recent_own[recent_own.docdb_family_id.isin(client_ids)]
    out = pd.DataFrame({
        "client_families_recent": recent_own.groupby("area").docdb_family_id.nunique(),
        "position": position(areas, client_ids, recent, prio),
        "specialisation": spec,
        "appropriability": appropriability(areas, client_ids, decided, prio, offices),
    }).reindex(growth.index)
    out["position"] = out.position.fillna(0.0)
    out["client_families_recent"] = out.client_families_recent.fillna(0).astype(int)
    out["specialisation"] = out.specialisation.fillna(0.0)
    out = out.join(growth).join(concentration[["active_applicants", "cr4", "hhi", "top_holders"]])
    out["side"] = out.index.map(sides)
    out["stance"] = [stance(s, side, c, cr4_specialised) for s, side, c in zip(out.specialisation, out.side, out.cr4)]
    out["role"] = [client_role(s, g) for s, g in zip(out.specialisation, out.relative_growth.fillna(0))]
    return out.sort_values("families_recent", ascending=False)


def to_be(areas, prio, client_ids, target_ids, recent, decided, offices):
    """The TO-BE scenario: the two portfolios combined (client + target), on the same two axes as the AS-IS map.

    It shows how far access to the target's technology could move the client's bubbles ("the target must move the
    client's bubbles, not only score well"). It is a scenario of combined portfolios, not a claim of ownership: an
    alliance or a minority stake gives access to the target's technology on the terms negotiated, not its patents.
    """
    both = pd.Index(client_ids).union(pd.Index(target_ids))
    recent_rows = in_years(areas, prio, recent)
    n = recent_rows[recent_rows.docdb_family_id.isin(both)].groupby("area").docdb_family_id.nunique()
    out = pd.DataFrame({"families_recent_to_be": n, "position_to_be": position(areas, both, recent, prio),
                        "appropriability_to_be": appropriability(areas, both, decided, prio, offices)})
    out["families_recent_to_be"] = out.families_recent_to_be.fillna(0).astype(int)
    return out


# ================================================================ 1. Choose: which firm fills the gap

def candidate_fit(areas, prio, links, firms, client, gap_areas, newest, quality):
    """What each candidate's newest families (priority years `newest`) bring to the client's gap areas.

    quality: Series docdb_family_id -> model score of becoming a winner (Step 4, chosen method; a ranking score,
             not a calibrated probability).
    fit                share of the firm's newest families (with an area) that fall in a gap area;
    gap_families       its newest families in the gap areas;
    gap_quality        100 x mean model score of those families / mean of all scored firms' newest families
                       (100 = as promising as the average new family of the scored firms, the Step 4 unit);
    gap_contribution   gap_families x gap_quality / 100: quality-weighted families it adds to the gap, i.e. how far
                       it can move the client's gap bubbles;
    share_of_gap       its share of all the sector's newest families in the gap areas (how rare its competence is).
    """
    new = in_years(areas, prio, newest)
    in_gap = new[new.area.isin(gap_areas)]
    sector_gap = in_gap.docdb_family_id.nunique()
    average = quality.mean()
    rows = []
    for firm in firms:
        if firm == client:
            continue
        ids = links.loc[links.firm == firm, "docdb_family_id"].unique()
        own = new[new.docdb_family_id.isin(ids)].docdb_family_id.unique()
        gap = in_gap[in_gap.docdb_family_id.isin(ids)].docdb_family_id.unique()
        q = 100 * quality.reindex(gap).mean() / average if len(gap) and average > 0 else np.nan
        rows.append({"firm": firm, "newest_families_with_area": len(own), "gap_families": len(gap),
                     "fit": len(gap) / len(own) if len(own) else 0.0, "gap_quality": q,
                     "gap_contribution": len(gap) * (q if pd.notna(q) else 0) / 100,
                     "share_of_gap": len(gap) / sector_gap if sector_gap else 0.0})
    return pd.DataFrame(rows).set_index("firm")


def choose(fit, min_fit, tie_break):
    """THE company: among the firms whose newest families mostly fill the gap (fit >= min_fit), the one that adds
    the most quality-weighted families to it (gap_contribution); ties broken by tie_break (e.g. the future score).

    Returns the pick and the ranking table (eligible firms first).
    """
    table = fit.join(tie_break.rename("tie_break"))
    table["eligible"] = table.fit >= min_fit
    table = table.sort_values(["eligible", "gap_contribution", "tie_break"], ascending=False)
    table["choice_rank"] = np.where(table.eligible, np.arange(1, len(table) + 1), np.nan)
    if not table.eligible.any():
        raise ValueError(f"No firm has at least {min_fit:.0%} of its newest families in the client's gap areas.")
    return table.index[0], table.drop(columns="tie_break")


# ================================================================ 2. Explain: core competences

def normalise_answer(answer):
    """yes / partly / no, also when YAML has read yes and no as booleans; None stays None (not assessed)."""
    if answer is None:
        return None
    if isinstance(answer, bool):
        return "yes" if answer else "no"
    answer = str(answer).strip().lower()
    if answer not in ("yes", "partly", "no"):
        raise ValueError(f"A VRIO answer must be yes, partly or no, not {answer!r}.")
    return answer


def vrio_verdict(answers):
    """The VRIO chain: the first 'no' decides; four 'yes' = sustained competitive advantage.

    answers: dict value/rarity/imitability/organization -> 'yes', 'partly', 'no' or None (not assessed).
    With no 'no' but some 'partly', the advantage is there but its sustainability is not proven: the verdict says so
    and names the weak links. None stops the chain with "not assessed".
    """
    partly = []
    for key in VRIO:
        a = normalise_answer(answers.get(key))
        if a is None:
            return f"not assessed ({key})"
        if a == "no":
            return VRIO_FAILURE[key]
        if a == "partly":
            partly.append(key)
    if partly:
        return f"competitive advantage, not proven sustained (partly: {', '.join(partly)})"
    return "sustained competitive advantage"


def two_signs(first, second):
    """yes when both patent signs hold, partly when one does, no when neither."""
    return "yes" if first and second else ("partly" if first or second else "no")


def vrio_from_patents(influence, gap_quality, rank, rare_top_rank, rare_partly_rank, years_active,
                      min_persistence_years, citation_share_in_area, family_share_in_area):
    """The three VRIO answers that patent data can give (the O needs qualitative evidence).

    value        cited above the average family of its year today (influence >= 1) and new families in the gap at
                 least as promising as the average (gap_quality >= 100);
    rarity       few competitors possess it: among the top rare_top_rank holders of the area (partly: top
                 rare_partly_rank);
    imitability  costly to imitate: persistent in the area (years_active >= min_persistence_years) and central (its
                 share of the area's citations >= its share of the area's families: others build on its patents).
    """
    value = two_signs(pd.notna(influence) and influence >= 1, pd.notna(gap_quality) and gap_quality >= 100)
    if pd.isna(rank):
        rarity = "no"
    else:
        rarity = "yes" if rank <= rare_top_rank else ("partly" if rank <= rare_partly_rank else "no")
    central = (pd.notna(citation_share_in_area) and family_share_in_area > 0
               and citation_share_in_area >= family_share_in_area)
    imitability = two_signs(years_active >= min_persistence_years, central)
    return {"value": value, "rarity": rarity, "imitability": imitability}


def persistence(areas, prio, ids, area, years):
    """Years in `years` in which the firm filed at least one family in the area (persistence over time)."""
    a = in_years(areas, prio, years)
    own = a[(a.area == area) & a.docdb_family_id.isin(ids)]
    return int(own.docdb_family_id.map(prio).nunique())


def family_share(areas, prio, ids, area, years):
    """Share of the area's families (priority in `years`) that belong to the firm (full counting)."""
    a = in_years(areas, prio, years)
    fams = a.loc[a.area == area, "docdb_family_id"].unique()
    return float(pd.Index(fams).isin(list(ids)).mean()) if len(fams) else np.nan


def citation_share(citations, areas, prio, ids, area, years, horizon):
    """Share of the citations received by the area's families (priority in `years`, cited within `horizon` years of
    the priority year, self-citations dropped) that go to the firm's families: its centrality in the area."""
    a = in_years(areas, prio, years)
    fams = a.loc[a.area == area, "docdb_family_id"].unique()
    c = citations[citations.cited_family.isin(fams) & (citations.citing_family != citations.cited_family)]
    c = c[(c.citing_year - c.cited_family.map(prio)).between(0, horizon)]
    if c.empty:
        return np.nan
    return float(c.cited_family.isin(ids).mean())


def overlap(cpc, prio, client_ids, target_ids, years):
    """Acquirer-target overlap, on CPC main groups of the two portfolios.

    acquirer_knows_target: share of the target's main groups where the client also files (absorptive capacity);
    target_knows_acquirer: share of the client's main groups where the target also files.
    Tags are left out: main groups 2000 and above (indexing codes, as in Step 4) and the Y section (Y02, Y04: tagging
    schemes for climate and smart-grid technologies, not technologies of their own).
    """
    sym = clean_symbol(cpc.cpc_class_symbol)
    groups = pd.DataFrame({"docdb_family_id": cpc.docdb_family_id.to_numpy(), "group": sym.str.split("/").str[0]})
    number = pd.to_numeric(groups.group.str[4:], errors="coerce")
    technology = (number < 2000) & ~groups.group.str.startswith("Y")
    groups = in_years(groups[technology.to_numpy()].drop_duplicates(), prio, years)
    client = set(groups.loc[groups.docdb_family_id.isin(client_ids), "group"])
    target = set(groups.loc[groups.docdb_family_id.isin(target_ids), "group"])
    common = client & target
    return {"client_groups": len(client), "target_groups": len(target), "common_groups": len(common),
            "acquirer_knows_target": len(common) / len(target) if target else np.nan,
            "target_knows_acquirer": len(common) / len(client) if client else np.nan}


def overlap_cell(acquirer_knows_target, target_knows_acquirer, threshold=0.5):
    """The 2 x 2 of the integration paradox, with its example and reading."""
    high_acq, high_tgt = acquirer_knows_target >= threshold, target_knows_acquirer >= threshold
    cells = {(False, False): "low absorptive capacity, high diversity: room for innovation, low conflict "
                             "(Nvidia - Mellanox)",
             (False, True): "low absorptive capacity, high diversity: opportunity to learn, high conflict "
                            "(Lenovo - IBM PC)",
             (True, False): "high absorptive capacity, low diversity: opportunity to specialise, low conflict "
                            "(Cisco - Linksys)",
             (True, True): "high absorptive capacity, low diversity: opportunity to innovate, high conflict "
                           "(HP - Compaq)"}
    return cells[(bool(high_acq), bool(high_tgt))]


def cross_citations(citations, client_ids, target_ids):
    """Citations between the two portfolios (sector families cited by any family): who builds on whom."""
    c = citations[citations.citing_family != citations.cited_family]
    return {"client_cites_target": int((c.citing_family.isin(client_ids) & c.cited_family.isin(target_ids)).sum()),
            "target_cites_client": int((c.citing_family.isin(target_ids) & c.cited_family.isin(client_ids)).sum())}


# ================================================================ 3. Recommend: the form of the deal

# Speed (how fast the client gets the competence) and appropriability (how much of its value it keeps) of each way
# to get a competence: indicative positions on a 0-10 scale.
MODES = {
    "internal R&D": (1.2, 9.0), "hiring experts": (3.3, 7.6), "joint venture": (5.3, 6.9),
    "co-development": (4.4, 5.9), "corporate venturing (minority stake)": (6.1, 5.2),
    "alliance (contract)": (7.6, 4.3), "licensing-in": (9.1, 3.1), "buying off the shelf": (10.0, 2.2),
    "acquisition": (9.0, 8.7),
}


def deal_form(stance_for_client, group, buyable):
    """The form of the deal. Returns (main mode, complement or '', reason).

    core:                 own it: acquisition if the target is buyable, otherwise a joint venture (the client cannot
                          buy it, but must control the competence);
    non-core specialised: share it: Visionary -> corporate venturing (minority stake, an option to buy later) if
                          buyable, joint venture otherwise; Leader, Challenger -> alliance (a contract; plus a minority
                          stake when the target is buyable, which makes it an equity alliance: a window on the
                          technology and a seat at the table); Niche player ->
                          co-development; no present score -> corporate venturing if buyable;
    non-core generic:     buy it from the market (supply contract), whatever the target.
    """
    if stance_for_client == "core":
        if buyable:
            return "acquisition", "", "core competence for the client, and the target can be bought"
        return "joint venture", "", "core competence for the client, but the target is too large or state-owned to buy"
    if stance_for_client == "non-core generic":
        return "buying off the shelf", "", "generic for the client: many firms can supply it"
    if group == "Visionary":
        if buyable:
            return ("corporate venturing (minority stake)", "option to acquire",
                    "specialised competence, promising but uncertain, and the target can be bought")
        return "joint venture", "", "specialised competence of a large or state-owned Visionary"
    if group in ("Leader", "Challenger"):
        extra = "corporate venturing (minority stake)" if buyable else ""
        why = ("strong today and tomorrow, usually too big to buy" if group == "Leader" else
               "strong assets and market today, less promising new filings")
        return "alliance (contract)", extra, f"specialised competence held by a {group}: {why}"
    if group == "Niche player":
        return "co-development", "", "specialised know-how in a narrow field the client lacks"
    if buyable:
        return "corporate venturing (minority stake)", "", "too young to judge on present strength"
    return "alliance (contract)", "", "specialised competence, target not buyable"


def deal_name(move, extra):
    """The name of the whole deal. An alliance (a contract, no shared equity) plus a minority stake is an EQUITY
    alliance: the two are one deal, not a non-equity alliance with a stake on the side."""
    if move == "alliance (contract)" and extra == "corporate venturing (minority stake)":
        return "equity alliance (alliance contract + minority stake)"
    if extra == "option to acquire":
        return f"{move}, with an option to acquire"
    return f"{move} + {extra}" if extra else move


def recommendation_sentence(client, move, extra, company, group, competence):
    """The template: <Client> should <acquire / invest in / ally with / co-develop with> <Company>,
    a <category> that brings <competence>."""
    verbs = {"acquisition": "acquire", "corporate venturing (minority stake)": "take a minority stake in",
             "alliance (contract)": "ally with", "joint venture": "form a joint venture with",
             "co-development": "co-develop with", "buying off the shelf": "buy from", "internal R&D": "build on its own",
             "licensing-in": "license from", "hiring experts": "hire from"}
    verb = verbs[move]
    if extra == "corporate venturing (minority stake)":
        verb += " (and take a minority stake in)"
    elif extra == "option to acquire":
        verb += " (with an option to acquire)"
    article = "an" if group[:1].lower() in "aeiou" else "a"
    return f"{client} should {verb} {company}, {article} {group} that brings {competence}."
