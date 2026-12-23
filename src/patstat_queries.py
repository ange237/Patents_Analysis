"""PATSTAT connection, sector selection, scopes and counting functions.

SQLAlchemy queries, run through the PATSTAT client on TIP. Importing this module opens the
connection to the database named in config/sector.yaml (TEST or PROD).
"""
from dataclasses import dataclass

from sqlalchemy import and_, case, distinct, func, or_

from epo.tipdata.patstat import PatstatClient
from epo.tipdata.patstat.database.models import (
    TLS201_APPLN,               # import the needed tables for the extractions
    TLS202_APPLN_TITLE,
    TLS203_APPLN_ABSTR,
    TLS206_PERSON,
    TLS207_PERS_APPLN,
    TLS224_APPLN_CPC,
    TLS230_APPLN_TECHN_FIELD,
    TLS901_TECHN_FIELD_IPC,
)

from settings import (
    APPLN_TIME_COLUMN, ENV, EXCLUDE_CPC_PREFIXES, EXCLUDE_KEYWORD_ONLY_PREFIXES, FAMILY_TIME_COLUMN, IPR_TYPE,
    LAST_COMPLETE_YEAR, SECTOR_CPC_PREFIXES, SECTOR_KEYWORDS, SECTOR_NAME, YEAR_MAX, YEAR_MIN,
)

patstat = PatstatClient(env=ENV)
db = patstat.orm()
print(f"Sector: {SECTOR_NAME} | env: {ENV} | years {YEAR_MIN}-{YEAR_MAX} "
      f"| family year: {FAMILY_TIME_COLUMN} | application year: {APPLN_TIME_COLUMN} "
      f"| complete years up to {LAST_COMPLETE_YEAR}")


# ================================================================ 2.1 Selecting the sector

def symbol_prefix_condition(symbol_column, codes):
    """OR-condition: the blank-stripped classification symbol starts with one of the codes."""
    symbol = func.replace(symbol_column, " ", "")
    return or_(*(symbol.like(code.replace(" ", "") + "%") for code in codes))


def keyword_condition(terms):
    """OR-condition: any term appears in the title or abstract (case-insensitive)."""
    title = func.lower(TLS202_APPLN_TITLE.appln_title)
    abstract = func.lower(TLS203_APPLN_ABSTR.appln_abstract)
    return or_(*(col.like(f"%{t.lower()}%") for t in terms for col in (title, abstract)))


def keyword_family_ids(keywords=SECTOR_KEYWORDS):
    """Query of the docdb_family_ids found by the keywords alone (titles and abstracts)."""
    return (
        db.query(TLS201_APPLN.docdb_family_id.label("docdb_family_id"))
        .outerjoin(TLS202_APPLN_TITLE, TLS201_APPLN.appln_id == TLS202_APPLN_TITLE.appln_id)
        .outerjoin(TLS203_APPLN_ABSTR, TLS201_APPLN.appln_id == TLS203_APPLN_ABSTR.appln_id)
        .filter(keyword_condition(keywords))
        .distinct()
    )


def sector_family_ids(cpc_prefixes=SECTOR_CPC_PREFIXES, keywords=SECTOR_KEYWORDS):
    """Query of the docdb_family_ids that belong to the sector (CPC codes OR keywords)."""
    family_id = TLS201_APPLN.docdb_family_id.label("docdb_family_id")
    by_cpc = (
        db.query(family_id)
        .join(TLS224_APPLN_CPC, TLS201_APPLN.appln_id == TLS224_APPLN_CPC.appln_id)
        .filter(symbol_prefix_condition(TLS224_APPLN_CPC.cpc_class_symbol, cpc_prefixes))
    )
    if not keywords:
        return by_cpc.distinct()
    by_keywords = (
        db.query(family_id)
        .outerjoin(TLS202_APPLN_TITLE, TLS201_APPLN.appln_id == TLS202_APPLN_TITLE.appln_id)
        .outerjoin(TLS203_APPLN_ABSTR, TLS201_APPLN.appln_id == TLS203_APPLN_ABSTR.appln_id)
        .filter(keyword_condition(keywords))
    )
    # UNION ALL of the two blocks, then DISTINCT: each family once.
    return by_cpc.union_all(by_keywords).distinct()


# Exclusion rule (from the hand check of the query). Ships (B63), aircraft and drones (B64) are other vehicle
# types, outside the client's scope: their families are dropped even when classified in B60L 53 (drone charging pads,
# electric aircraft). Wind turbines (F03D) are dropped only from the families found by the keywords alone: a B60L 53
# charging station with a wind-driven generator is still car charging.
cpc_block_ids = sector_family_ids(keywords=())


def _families_with(prefixes):
    return (db.query(TLS201_APPLN.docdb_family_id)
            .join(TLS224_APPLN_CPC, TLS201_APPLN.appln_id == TLS224_APPLN_CPC.appln_id)
            .filter(symbol_prefix_condition(TLS224_APPLN_CPC.cpc_class_symbol, prefixes))
            .distinct())


excluded_ids = _families_with(EXCLUDE_CPC_PREFIXES)
sector_ids = (
    db.query(TLS201_APPLN.docdb_family_id.label("docdb_family_id"))
    .filter(TLS201_APPLN.docdb_family_id.in_(sector_family_ids().subquery().select()))
    .filter(TLS201_APPLN.docdb_family_id.notin_(excluded_ids.subquery().select()))
)
if EXCLUDE_KEYWORD_ONLY_PREFIXES:
    keyword_only_excluded_ids = _families_with(EXCLUDE_KEYWORD_ONLY_PREFIXES)
    sector_ids = sector_ids.filter(or_(
        TLS201_APPLN.docdb_family_id.in_(cpc_block_ids.subquery().select()),
        TLS201_APPLN.docdb_family_id.notin_(keyword_only_excluded_ids.subquery().select())))
sector_ids = sector_ids.distinct()


# ================================================================ 6.1 Scopes

IS_PCT_APPLN = and_(TLS201_APPLN.appln_auth == "WO", TLS201_APPLN.appln_kind.like("W%"))


def _restrict(q, family_ids):
    """Keep only the families in family_ids (None = all patents)."""
    if family_ids is None:
        return q
    return q.filter(TLS201_APPLN.docdb_family_id.in_(family_ids.subquery().select()))


def family_scope(family_ids=None):
    """Family level: one row per DOCDB family."""
    year = func.min(getattr(TLS201_APPLN, FAMILY_TIME_COLUMN))
    q = db.query(
        TLS201_APPLN.docdb_family_id.label("unit_id"),
        year.label("year"),
        func.max(case((IS_PCT_APPLN, 1), else_=0)).label("is_pct"),
        func.max(case((TLS201_APPLN.granted == "Y", 1), else_=0)).label("is_granted"),
        func.max(TLS201_APPLN.docdb_family_size).label("family_size"),
    ).filter(TLS201_APPLN.ipr_type == IPR_TYPE)
    return (
        _restrict(q, family_ids)
        .group_by(TLS201_APPLN.docdb_family_id)
        .having(year.between(YEAR_MIN, YEAR_MAX))
        .subquery()
    )


def application_scope(family_ids=None, time_column=APPLN_TIME_COLUMN):
    """Application level: one row per appln_id, dated by its own time_column."""
    year = getattr(TLS201_APPLN, time_column)
    q = db.query(
        TLS201_APPLN.appln_id.label("unit_id"),
        year.label("year"),
        case((IS_PCT_APPLN, 1), else_=0).label("is_pct"),
        case((TLS201_APPLN.granted == "Y", 1), else_=0).label("is_granted"),
        TLS201_APPLN.docdb_family_size.label("family_size"),
    ).filter(TLS201_APPLN.ipr_type == IPR_TYPE, year.between(YEAR_MIN, YEAR_MAX))
    return _restrict(q, family_ids).subquery()


@dataclass(frozen=True)
class Scope:
    name: str     # "all patents" or the sector name
    level: str    # "family" or "application"
    sq: object    # SQLAlchemy subquery, one row per unit


SCOPES = [
    Scope("all patents", "family", family_scope()),
    Scope(SECTOR_NAME, "family", family_scope(sector_ids)),
    Scope("all patents", "application", application_scope()),
    Scope(SECTOR_NAME, "application", application_scope(sector_ids)),
]
SECTOR_SCOPES = [s for s in SCOPES if s.name == SECTOR_NAME]   # family first, then application


# ================================================================ 6.2 Counting functions

def _join_applications(q, scope):
    """Join the applications of each unit: all applications of a family, or the application itself."""
    key = TLS201_APPLN.docdb_family_id if scope.level == "family" else TLS201_APPLN.appln_id
    return q.join(TLS201_APPLN, key == scope.sq.c.unit_id).filter(TLS201_APPLN.ipr_type == IPR_TYPE)


def _tag(df, scope):
    return df.assign(scope=scope.name, level=scope.level)


def count_per_year(scope, only_pct=False):
    """Number of units (families or applications) per year; only_pct keeps those via PCT."""
    sq = scope.sq
    q = db.query(sq.c.year, func.count().label("n")).group_by(sq.c.year).order_by(sq.c.year)
    if only_pct:
        q = q.filter(sq.c.is_pct == 1)
    return _tag(patstat.df(q), scope)


def _split_equally(scope, unit_category, category):
    """Fractional counting: each unit is split equally across its distinct categories (sums to 1)."""
    pairs = unit_category.distinct().subquery()
    k = db.query(pairs.c.unit_id, func.count().label("k")).group_by(pairs.c.unit_id).subquery()
    q = (
        db.query(getattr(pairs.c, category), pairs.c.year, func.sum(1.0 / k.c.k).label("n_frac"))
        .join(k, k.c.unit_id == pairs.c.unit_id)
        .group_by(getattr(pairs.c, category), pairs.c.year)
    )
    return _tag(patstat.df(q), scope)


def fractional_by_country(scope, role="applicant"):
    """Fractional counts by person country and year (role: 'applicant' or 'inventor').

    Each unit is split among its distinct persons with a known country.
    """
    sq = scope.sq
    seq_nr = TLS207_PERS_APPLN.applt_seq_nr if role == "applicant" else TLS207_PERS_APPLN.invt_seq_nr
    ctry = func.trim(TLS206_PERSON.person_ctry_code)   # unknown countries are NULL, '' or blanks ('  ')
    persons = (
        _join_applications(
            db.query(sq.c.unit_id, sq.c.year, TLS207_PERS_APPLN.person_id, ctry.label("ctry")).distinct(), scope
        )
        .join(TLS207_PERS_APPLN, TLS207_PERS_APPLN.appln_id == TLS201_APPLN.appln_id)
        .join(TLS206_PERSON, TLS206_PERSON.person_id == TLS207_PERS_APPLN.person_id)
        .filter(seq_nr > 0, ctry.isnot(None), ctry != "")
        .subquery()
    )
    # one person = one share of the unit; a country with 2 of 3 persons gets 2/3
    k = db.query(persons.c.unit_id, func.count().label("k")).group_by(persons.c.unit_id).subquery()
    q = (
        db.query(persons.c.ctry, persons.c.year, func.sum(1.0 / k.c.k).label("n_frac"))
        .join(k, k.c.unit_id == persons.c.unit_id)
        .group_by(persons.c.ctry, persons.c.year)
    )
    return _tag(patstat.df(q), scope).assign(role=role)


def fractional_by_cpc_subclass(scope):
    """Fractional counts by CPC subclass (first 4 characters) and year, technologies only.

    Tags are left out, as in Steps 4 and 6: the Y section (Y02, Y04: climate and smart-grid tagging schemes added
    on top of the technical codes) and indexing codes (main group 2000 and above, e.g. B60Y 2200/91, B60L 2200/12).
    In a blank-stripped symbol a 4-digit main group puts the "/" in 9th position.
    """
    sq = scope.sq
    symbol = func.replace(TLS224_APPLN_CPC.cpc_class_symbol, " ", "")
    subclass = func.substr(symbol, 1, 4)
    q = (
        _join_applications(db.query(sq.c.unit_id, sq.c.year, subclass.label("subclass")), scope)
        .join(TLS224_APPLN_CPC, TLS224_APPLN_CPC.appln_id == TLS201_APPLN.appln_id)
        .filter(~symbol.like("Y%"), ~symbol.like("________/%"))
    )
    return _split_equally(scope, q, "subclass")


def fractional_by_techn_field(scope):
    """Fractional counts by WIPO technology field (1-35) and year.

    tls230 weights sum to 1 per application; at family level they are rescaled
    so that every family also sums to 1.
    """
    sq = scope.sq
    unit_field = (
        _join_applications(
            db.query(sq.c.unit_id, sq.c.year, TLS230_APPLN_TECHN_FIELD.techn_field_nr,
                     func.sum(TLS230_APPLN_TECHN_FIELD.weight).label("w")),
            scope,
        )
        .join(TLS230_APPLN_TECHN_FIELD, TLS230_APPLN_TECHN_FIELD.appln_id == TLS201_APPLN.appln_id)
        .group_by(sq.c.unit_id, sq.c.year, TLS230_APPLN_TECHN_FIELD.techn_field_nr)
        .subquery()
    )
    unit_total = (
        db.query(unit_field.c.unit_id, func.sum(unit_field.c.w).label("w_total"))
        .group_by(unit_field.c.unit_id)
        .subquery()
    )
    q = (
        db.query(unit_field.c.techn_field_nr, unit_field.c.year,
                 func.sum(unit_field.c.w / unit_total.c.w_total).label("n_frac"))
        .join(unit_total, unit_total.c.unit_id == unit_field.c.unit_id)
        .group_by(unit_field.c.techn_field_nr, unit_field.c.year)
    )
    return _tag(patstat.df(q), scope)


def techn_field_names():
    """WIPO field and sector names (tls901), one row per field."""
    return patstat.df(
        db.query(TLS901_TECHN_FIELD_IPC.techn_field_nr, TLS901_TECHN_FIELD_IPC.techn_field,
                 TLS901_TECHN_FIELD_IPC.techn_sector).distinct()
    ).drop_duplicates("techn_field_nr")


def count_by_office(scope):
    """Units per office and year.

    Family level: families with at least one application at the office.
    Application level: applications filed at the office.
    """
    sq = scope.sq
    q = (
        _join_applications(
            db.query(TLS201_APPLN.appln_auth.label("office"), sq.c.year,
                     func.count(distinct(sq.c.unit_id)).label("n")),
            scope,
        )
        .group_by(TLS201_APPLN.appln_auth, sq.c.year)
    )
    return _tag(patstat.df(q), scope)


def scope_profile(scope):
    """Number of units, units via PCT, granted units and mean family size (complete years only)."""
    sq = scope.sq
    q = db.query(
        func.count().label("n"),
        func.sum(sq.c.is_pct).label("n_pct"),
        func.sum(sq.c.is_granted).label("n_granted"),
        func.avg(sq.c.family_size * 1.0).label("mean_family_size"),
    ).filter(sq.c.year <= LAST_COMPLETE_YEAR)
    return _tag(patstat.df(q), scope)


def _known_country_families():
    """Sector families (all years, as fractional_by_country) with at least one applicant whose country is known.

    Not limited to the complete years: a 2023-2025 family with a known country must not also take the country of its
    first filing office in imputed_country_counts (it would be counted twice).
    """
    fam = SECTOR_SCOPES[0]   # family level
    ctry = func.trim(TLS206_PERSON.person_ctry_code)
    return (
        db.query(fam.sq.c.unit_id)
        .join(TLS201_APPLN, TLS201_APPLN.docdb_family_id == fam.sq.c.unit_id)
        .join(TLS207_PERS_APPLN, TLS207_PERS_APPLN.appln_id == TLS201_APPLN.appln_id)
        .join(TLS206_PERSON, TLS206_PERSON.person_id == TLS207_PERS_APPLN.person_id)
        .filter(TLS207_PERS_APPLN.applt_seq_nr > 0, ctry != "")
        .distinct()
    )


def family_first_filings():
    """Every PI application of the sector families with its office and filing date, plus whether the family has an
    applicant with a known country. Used to find each family's office of FIRST filing (Step 1 geography: the
    country of first filing stands in for the applicant country when PATSTAT has none, mostly Chinese families)."""
    fam = SECTOR_SCOPES[0]
    q = _join_applications(
        db.query(fam.sq.c.unit_id.label("docdb_family_id"), fam.sq.c.year, TLS201_APPLN.appln_id,
                 TLS201_APPLN.appln_auth, TLS201_APPLN.appln_filing_date).distinct(), fam)
    apps = patstat.df(q)
    known = set(patstat.df(_known_country_families()).iloc[:, 0])
    apps["applicant_country_known"] = apps.docdb_family_id.isin(known)
    return apps


def missing_applicant_country():
    """Sector families (complete years) with no applicant that has a known country."""
    fam = SECTOR_SCOPES[0]   # family level
    ctry = func.trim(TLS206_PERSON.person_ctry_code)
    known = (
        db.query(fam.sq.c.unit_id)
        .join(TLS201_APPLN, TLS201_APPLN.docdb_family_id == fam.sq.c.unit_id)
        .join(TLS207_PERS_APPLN, TLS207_PERS_APPLN.appln_id == TLS201_APPLN.appln_id)
        .join(TLS206_PERSON, TLS206_PERSON.person_id == TLS207_PERS_APPLN.person_id)
        .filter(TLS207_PERS_APPLN.applt_seq_nr > 0, ctry != "", fam.sq.c.year <= LAST_COMPLETE_YEAR)
        .distinct()
        .subquery()
    )
    n_total = patstat.df(
        db.query(func.count().label("n")).select_from(fam.sq).filter(fam.sq.c.year <= LAST_COMPLETE_YEAR)
    ).iloc[0, 0]
    n_known = patstat.df(db.query(func.count().label("n")).select_from(known)).iloc[0, 0]
    return int(n_total), int(n_total - n_known)


# ================================================================ Step 0 queries

def sector_blocks():
    """How the sector is built: families found by each block of the query, and families without a patent of
    invention (utility models only), which the PI rule leaves out of every count."""
    cpc_ids, kw_ids = cpc_block_ids.subquery().select(), keyword_family_ids().subquery().select()
    kw_only = (db.query(TLS201_APPLN.docdb_family_id).filter(TLS201_APPLN.docdb_family_id.in_(sector_ids.subquery().select()),
                                                        TLS201_APPLN.docdb_family_id.notin_(cpc_ids)).distinct())
    pi_flag = func.max(case((TLS201_APPLN.ipr_type == IPR_TYPE, 1), else_=0))
    no_pi = (db.query(TLS201_APPLN.docdb_family_id)
             .filter(TLS201_APPLN.docdb_family_id.in_(sector_ids.subquery().select()))
             .group_by(TLS201_APPLN.docdb_family_id).having(pi_flag == 0))
    return {"CPC block (B60L 53, B60L 55/00)": count_rows(cpc_block_ids),
            "keyword block": count_rows(db.query(TLS201_APPLN.docdb_family_id).filter(TLS201_APPLN.docdb_family_id.in_(kw_ids)).distinct()),
            "found by keywords only (after exclusion)": count_rows(kw_only),
            "without a patent of invention (utility models only)": count_rows(no_pi)}


def count_rows(query):
    """Number of rows returned by a query (used for the sector size before/after the exclusion)."""
    return int(patstat.df(db.query(func.count().label("n")).select_from(query.subquery())).iloc[0, 0])


def validation_sample(n=100):
    """Random sample of n sector families with titles, abstracts and CPC codes, for manual review."""
    sample_query = (
        db.query(TLS201_APPLN.docdb_family_id)
        .filter(TLS201_APPLN.docdb_family_id.in_(sector_ids.statement))
        .distinct()
        .order_by(func.rand())
        .limit(n)
    )
    sample_family_ids = [row[0] for row in sample_query.all()]

    patent_query = (
        db.query(
            TLS201_APPLN.docdb_family_id,
            TLS201_APPLN.appln_id,
            TLS202_APPLN_TITLE.appln_title,
            TLS203_APPLN_ABSTR.appln_abstract,
        )
        .select_from(TLS201_APPLN)
        .outerjoin(TLS202_APPLN_TITLE, TLS201_APPLN.appln_id == TLS202_APPLN_TITLE.appln_id)
        .outerjoin(TLS203_APPLN_ABSTR, TLS201_APPLN.appln_id == TLS203_APPLN_ABSTR.appln_id)
        .filter(TLS201_APPLN.docdb_family_id.in_(sample_family_ids))
    )
    patent_data = (
        patstat.df(patent_query).groupby("docdb_family_id")
        .agg({
            "appln_id": lambda x: "; ".join(map(str, x.dropna().unique())),
            "appln_title": lambda x: " | ".join(str(v) for v in x.dropna().unique()),
            "appln_abstract": lambda x: " | ".join(str(v) for v in x.dropna().unique()),
        })
        .reset_index()
    )
    cpc_query = (
        db.query(TLS201_APPLN.docdb_family_id, TLS224_APPLN_CPC.cpc_class_symbol)
        .join(TLS224_APPLN_CPC, TLS201_APPLN.appln_id == TLS224_APPLN_CPC.appln_id)
        .filter(TLS201_APPLN.docdb_family_id.in_(sample_family_ids))
        .distinct()
    )
    cpc_data = (
        patstat.df(cpc_query).groupby("docdb_family_id")["cpc_class_symbol"]
        .apply(lambda x: "; ".join(sorted(set(x.dropna()))))
        .reset_index(name="CPC_codes")
    )
    review_data = patent_data.merge(cpc_data, on="docdb_family_id", how="left")
    by_cpc = {r[0] for r in cpc_block_ids.filter(TLS201_APPLN.docdb_family_id.in_(sample_family_ids)).all()}
    by_kw = {r[0] for r in keyword_family_ids().filter(TLS201_APPLN.docdb_family_id.in_(sample_family_ids)).all()}
    review_data["found_by_cpc"] = review_data.docdb_family_id.isin(by_cpc)
    review_data["found_by_keywords"] = review_data.docdb_family_id.isin(by_kw)
    review_data["relevance"] = ""     # fill in by hand: 1 = EV charging, 0 = not EV charging
    review_data["notes"] = ""
    return review_data


def applicants_by_family():
    """Every applicant of every sector family, with PATSTAT's name versions (section 10.1).

    person_name = name as written on the application; psn_name = EPO standardised name;
    han_name = OECD harmonised name.
    """
    fam = SECTOR_SCOPES[0]   # family level
    q = (
        _join_applications(
            db.query(
                fam.sq.c.unit_id.label("family_id"),
                fam.sq.c.year,
                TLS206_PERSON.person_id,
                TLS206_PERSON.person_name,
                TLS206_PERSON.psn_name,
                TLS206_PERSON.psn_sector,
                TLS206_PERSON.han_name,
                TLS206_PERSON.person_ctry_code,
                TLS207_PERS_APPLN.invt_seq_nr,     # > 0: the applicant is also an inventor of that application
            ).distinct(),
            fam,
        )
        .join(TLS207_PERS_APPLN, TLS207_PERS_APPLN.appln_id == TLS201_APPLN.appln_id)
        .join(TLS206_PERSON, TLS206_PERSON.person_id == TLS207_PERS_APPLN.person_id)
        .filter(TLS207_PERS_APPLN.applt_seq_nr > 0)   # applicants only, not inventors
    )
    return patstat.df(q)


def sector_family_cpc():
    """One row per selected family/year/CPC, including families with no applicant."""
    scope = next(s for s in SECTOR_SCOPES if s.level == "family")
    q = (db.query(scope.sq.c.unit_id.label("family_id"), scope.sq.c.year,
                  TLS224_APPLN_CPC.cpc_class_symbol)
         .select_from(scope.sq))
    q = _join_applications(q, scope)
    q = q.join(TLS224_APPLN_CPC, TLS201_APPLN.appln_id == TLS224_APPLN_CPC.appln_id).distinct()
    return patstat.df(q)


def sector_family_members():
    """Every PI application of the sector families, without person joins."""
    scope = next(s for s in SECTOR_SCOPES if s.level == "family")
    q = db.query(scope.sq.c.unit_id.label("docdb_family_id"), scope.sq.c.year,
                 TLS201_APPLN.appln_id).select_from(scope.sq)
    return patstat.df(_join_applications(q, scope).distinct())


def comparison_family_counts(prefixes):
    """A comparison field defined by CPC codes only; same PI, dating and year rules as Step 1."""
    benchmark = family_scope(sector_family_ids(cpc_prefixes=tuple(prefixes), keywords=()))
    q = db.query(benchmark.c.year, func.count().label("n")).group_by(benchmark.c.year)
    main = next(s for s in SECTOR_SCOPES if s.level == "family").sq
    overlap = (db.query(func.count()).select_from(main)
               .join(benchmark, main.c.unit_id == benchmark.c.unit_id)
               .filter(main.c.year <= LAST_COMPLETE_YEAR))
    return patstat.df(q), int(overlap.scalar())
