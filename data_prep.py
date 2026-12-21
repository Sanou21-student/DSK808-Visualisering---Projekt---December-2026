# data_prep.py  (all)
# Raw files (data/raw/) -> clean tables (data/clean/). Sources: README.md
# Run once:  python data_prep.py
# Encoding: AULKP01 + INDKP101 = UTF-8, other StatBank files = cp1252

from pathlib import Path
import pandas as pd

FOLDER = Path(__file__).parent
RAW = FOLDER / "data" / "raw"
CLEAN = FOLDER / "data" / "clean"
CLEAN.mkdir(parents=True, exist_ok=True)       # makes data/clean/ if missing
YEARS = [str(y) for y in range(2007, 2026)]

# only name that differs between Danish and English files
DANISH_TO_ENGLISH = {"København": "Copenhagen"}

GROUP_NAMES = {
    "Hovedstadskommuner": "Capital",
    "Storbykommuner": "Metropolitan",
    "Provinsbykommuner": "Provincial",
    "Oplandskommuner": "Commuter",
    "Landkommuner": "Rural",
}

# 10 DST citizenship groups -> our 6 (RQ2, RQ3)
CITIZENSHIP_GROUP = {
    "EU-27 (without the United Kingdom)": "EU-27",
    "Asia": "Asia",
    "Europe outside EU27": "Other Europe",      # Ukraine removed below
    "Africa": "Africa, Americas & other",
    "North America": "Africa, Americas & other",
    "South and Central America": "Africa, Americas & other",
    "Oceania": "Africa, Americas & other",
    "Stateless": "Africa, Americas & other",
    "Unknown": "Africa, Americas & other",
    "Denmark": "Danish citizens",
}


def age_group(label):
    """'30-39 years' -> '30-49'. 10-year groups -> 4 life phases."""
    start = int(label.split("-")[0].split(" ")[0])
    if start < 20:
        return "0-19"
    if start < 30:
        return "20-29"
    if start < 50:
        return "30-49"
    return "50+"


# Helper (all): reads a StatBank text matrix
def read_text_matrix(file_name, encoding="cp1252"):
    """Tab-separated, one column per year (or quarter)."""
    table = pd.read_csv(RAW / "statbank" / file_name, sep="\t", encoding=encoding, dtype=str)
    table = table.dropna(axis=1, how="all")                 # empty last column
    year_cols = [c for c in table.columns if c[:4].isdigit()]
    for column in year_cols:
        table[column] = pd.to_numeric(table[column], errors="coerce")       # text -> numbers
    table = table.rename(columns={"region": "municipality"})
    return table, year_cols


# Municipalities (all): name, type, map point
groups = pd.read_csv(RAW / "groups" / "KOMMUNEGRUPPER_V1_2018.csv", sep=";", encoding="utf-8-sig")
rows = []
current_group = None
for _, r in groups.iterrows():
    if r["NIVEAU"] == 1:
        current_group = GROUP_NAMES[r["TITEL"]]
    else:
        rows.append({"municipality": DANISH_TO_ENGLISH.get(r["TITEL"], r["TITEL"]),
                     "group": current_group})
municipalities = pd.DataFrame(rows)

# GeoNames centre points (ADM2 = municipality)
geo = pd.read_csv(RAW / "geonames" / "DK.txt", sep="\t", header=None, dtype=str)
geo = geo[geo[7] == "ADM2"][[1, 4, 5]]
geo.columns = ["geoname", "lat", "lon"]
geo["lat"] = geo["lat"].astype(float)
geo["lon"] = geo["lon"].astype(float)
geo["municipality"] = geo["geoname"].str.replace(" Kommune", "", regex=False).str.replace(" Municipality", "", regex=False)
GEONAMES_FIX = {"København": "Copenhagen", "Ålborg": "Aalborg", "Vesthimmerland": "Vesthimmerlands",
                "Lyngby-Tårbæk": "Lyngby-Taarbæk", "Læso": "Læsø"}   # GeoNames spellings
geo["municipality"] = geo["municipality"].replace(GEONAMES_FIX)
municipalities = municipalities.merge(geo[["municipality", "lat", "lon"]], on="municipality", how="left")
missing = municipalities[municipalities["lat"].isna()]["municipality"].tolist()
print("municipalities:", len(municipalities), "| without a GeoNames point:", missing)
municipalities.to_parquet(CLEAN / "municipalities.parquet", index=False)

# Citizenship (RQ2, RQ3), Ukraine as its own group
cit, _ = read_text_matrix("VAN1AAR_citizenship_2007-2025.txt")
ukr, _ = read_text_matrix("VAN1AAR_ukraine_2007-2025.txt")
cit["group"] = cit["citizenship"].map(CITIZENSHIP_GROUP)
ukr["group"] = "Ukraine"
ukr_minus = ukr.copy()
ukr_minus["group"] = "Other Europe"                      # Other Europe minus Ukraine, so nobody counts twice
ukr_minus[YEARS] = -ukr_minus[YEARS]
cit = pd.concat([cit, ukr, ukr_minus])
cit = cit.groupby(["municipality", "sex", "group"])[YEARS].sum().reset_index()
cit = cit.melt(id_vars=["municipality", "sex", "group"], var_name="year", value_name="immigrants")
cit["year"] = cit["year"].astype(int)
cit.to_parquet(CLEAN / "immigration_citizenship.parquet", index=False)

# Age (RQ3)
age, _ = read_text_matrix("VAN1AAR_age_2007-2025.txt")
age["age_group"] = age["age"].map(age_group)
age = age.groupby(["municipality", "sex", "age_group"])[YEARS].sum().reset_index()
age = age.melt(id_vars=["municipality", "sex", "age_group"], var_name="year", value_name="immigrants")
age["year"] = age["year"].astype(int)
age.to_parquet(CLEAN / "immigration_age.parquet", index=False)

# Migration (RQ1, RQ2): immigrants, emigrants, population per year
imm = cit.groupby(["municipality", "year", "sex"])["immigrants"].sum().reset_index()
emi, _ = read_text_matrix("VAN2AAR_emigration_2007-2025.txt")
emi = emi.melt(id_vars=["sex", "municipality"], var_name="year", value_name="emigrants")
emi["year"] = emi["year"].astype(int)
both = imm.merge(emi, on=["municipality", "year", "sex"], how="left")
total = both.groupby(["municipality", "year"])[["immigrants", "emigrants"]].sum().reset_index()
total["sex"] = "All"
both = pd.concat([both, total])

# Population 1 Jan (RQ1 rate): FOLK1A from 2008, BEF1A07 for 2007
# no sex split, so Men/Women rows use the total
pop, cols = read_text_matrix("FOLK1A_population_1jan_2008-2026.txt")
pop = pop.melt(id_vars=["municipality"], value_vars=cols, var_name="quarter", value_name="population")
pop["year"] = pop["quarter"].str[:4].astype(int)
pop07, _ = read_text_matrix("BEF1A07_population_1jan_2007-2008.txt")
pop07 = pop07.melt(id_vars=["municipality"], value_vars=["2007"], var_name="year", value_name="population")
pop07["year"] = pop07["year"].astype(int)
pop = pd.concat([pop07, pop[["municipality", "year", "population"]]])
check = pop[(pop["municipality"] == "All Denmark") & (pop["year"] == 2008)]["population"].iloc[0]
print("population 1 Jan 2008 (should be 5,475,791):", f"{check:,.0f}")
both = both.merge(pop, on=["municipality", "year"], how="left")
both.to_parquet(CLEAN / "migration_year.parquet", index=False)

# Context (RQ1 hover): unemployment, income
unemp, cols = read_text_matrix("AULKP01_unemployment_2007Q1-2026Q2.txt", encoding="utf-8")
unemp = unemp.melt(id_vars=["municipality"], value_vars=cols, var_name="quarter", value_name="unemployment")
unemp["year"] = unemp["quarter"].str[:4].astype(int)
unemp = unemp.groupby(["municipality", "year"])["unemployment"].mean().round(1).reset_index()  # mean of 4 quarters
inc, cols = read_text_matrix("INDKP101_income_1987-2025.txt", encoding="utf-8")
inc = inc.melt(id_vars=["municipality"], value_vars=cols, var_name="year", value_name="income")
inc["year"] = inc["year"].astype(int)
context = unemp.merge(inc, on=["municipality", "year"], how="inner")   # only years in both (2007-2025)
context.to_parquet(CLEAN / "context.parquet", index=False)

# Checks (all): print only, nothing saved
national = both[(both["municipality"] == "All Denmark") & (both["sex"] == "All")].set_index("year")
print("immigrants in Denmark 2022 (should be 121,183):", f"{national.loc[2022, 'immigrants']:,.0f}")
names = set(municipalities["municipality"])
for name, table in [("migration", both), ("context", context)]:
    found = set(table["municipality"])
    print(name, "- municipalities missing:", sorted(names - found))
print("missing values in migration_year:", int(both[both["municipality"] != "All Denmark"].isna().sum().sum()))
print("done, clean files are in data/clean/")
