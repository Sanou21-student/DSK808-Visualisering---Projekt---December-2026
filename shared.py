# shared.py  (all)
# Data, colours and helpers used by rq1, rq2 and rq3, so all parts match.

from pathlib import Path
import pandas as pd

CLEAN = Path(__file__).parent / "data" / "clean"     # works from any folder


# Data (all), made by data_prep.py
municipalities = pd.read_parquet(CLEAN / "municipalities.parquet")
migration = pd.read_parquet(CLEAN / "migration_year.parquet")       # immigrants, emigrants, population
by_citizenship = pd.read_parquet(CLEAN / "immigration_citizenship.parquet")
by_age = pd.read_parquet(CLEAN / "immigration_age.parquet")
context = pd.read_parquet(CLEAN / "context.parquet")                # unemployment, income

municipality_names = sorted(municipalities["municipality"])
group_of = dict(zip(municipalities["municipality"], municipalities["group"]))
FIRST_YEAR = 2007
LAST_YEAR = 2025


# Colours (Okabe & Ito)
SELECTED_COLOR = "#D55E00"     # orange: selected municipality (RQ1, RQ3)
COMPARE_COLOR = "#0072B2"      # blue: comparison municipality (RQ3)
IMMIGRANT_COLOR = "#0072B2"    # blue: moving in (RQ2)
EMIGRANT_COLOR = "#999999"     # grey: moving out (RQ2)

# Citizenship groups: colours (RQ2) and order (RQ2, RQ3). Colour-blind check: check_colours.py
ORIGIN_COLORS = {
    "EU-27": "#56B4E9",
    "Asia": "#E69F00",
    "Ukraine": "#F0E442",
    "Other Europe": "#009E73",
    "Africa, Americas & other": "#CC79A7",
    "Danish citizens": "#555555",
}
ORIGIN_ORDER = list(ORIGIN_COLORS)
AGE_ORDER = ["0-19", "20-29", "30-49", "50+"]  # RQ3

EVENTS = {2009: "Financial crisis", 2015: "Refugees", 2020: "COVID-19", 2022: "War in Ukraine"}   # RQ2


# Helper functions
def filter_sex(table, sex):
    """RQ2, RQ3. 'All' = men + women (no total row in these tables)."""
    if sex == "All":
        return table[table["sex"].isin(["Men", "Women"])]
    return table[table["sex"] == sex]


def period_table(start, end, sex="All"):
    """RQ1. One row per municipality for the period.
    rate = immigrants / sum of yearly populations * 1000 (average per year).
    Unemployment and income: averages, only for the hover."""
    rows = migration[(migration["sex"] == sex) & migration["year"].between(start, end)
                     & (migration["municipality"] != "All Denmark")]
    table = rows.groupby("municipality")[["immigrants", "population"]].sum().reset_index()
    table["rate"] = (table["immigrants"] / table["population"] * 1000).round(1)
    ctx = context[context["year"].between(start, end)].groupby("municipality")[["unemployment", "income"]].mean()
    table = table.merge(ctx.round(1).reset_index(), on="municipality", how="left")
    table = table.merge(municipalities, on="municipality", how="left")   # adds group, lat, lon
    return table


def compare_options(municipality):
    """RQ3. All other municipalities, same type first, each labelled with its type."""
    group = group_of[municipality]
    same = [m for m in municipality_names if group_of[m] == group and m != municipality]
    others = [m for m in municipality_names if group_of[m] != group]
    options = [{"label": f"{m}  ·  {group.lower()} (same type)", "value": m} for m in same]
    options += [{"label": f"{m}  ·  {group_of[m].lower()}", "value": m} for m in others]
    return options, same[0]


def period_text(start, end, sex):
    """RQ1. Title text, e.g. '2021–2025, men'."""
    if start == end:
        text = str(start)
    else:
        text = f"{start}–{end}"
    if sex != "All":
        text += ", " + sex.lower()
    return text
