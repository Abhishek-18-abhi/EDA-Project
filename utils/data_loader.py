"""Load, validate and clean the CC0 Netflix catalogue snapshot."""
from pathlib import Path
import pandas as pd
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
RAW_PATH = ROOT / "data/raw/netflix_titles.csv"
CLEAN_PATH = ROOT / "data/processed/netflix_cleaned.csv"
REQUIRED = ["show_id","type","title","director","cast","country","date_added",
            "release_year","rating","duration","listed_in","description"]
# Explicit, reproducible geographic conventions. Historical names are retained.
REGIONS = {
 "Africa":"Algeria|Angola|Botswana|Burkina Faso|Cameroon|Egypt|Ethiopia|Ghana|Kenya|Malawi|Mauritius|Morocco|Mozambique|Namibia|Nigeria|Senegal|Somalia|South Africa|Sudan|Uganda|Zimbabwe",
 "Asia":"Afghanistan|Armenia|Azerbaijan|Bangladesh|Cambodia|China|Cyprus|Georgia|Hong Kong|India|Indonesia|Iran|Iraq|Israel|Japan|Jordan|Kazakhstan|Kuwait|Lebanon|Malaysia|Mongolia|Nepal|Pakistan|Palestine|Philippines|Qatar|Saudi Arabia|Singapore|South Korea|Sri Lanka|Syria|Taiwan|Thailand|Turkey|United Arab Emirates|Vietnam",
 "Europe":"Albania|Austria|Belarus|Belgium|Bulgaria|Croatia|Czech Republic|Denmark|East Germany|Finland|France|Germany|Greece|Hungary|Iceland|Ireland|Italy|Latvia|Liechtenstein|Lithuania|Luxembourg|Malta|Montenegro|Netherlands|Norway|Poland|Portugal|Romania|Russia|Serbia|Slovakia|Slovenia|Soviet Union|Spain|Sweden|Switzerland|Ukraine|United Kingdom|Vatican City|West Germany",
 "North America":"Bahamas|Bermuda|Canada|Cayman Islands|Cuba|Dominican Republic|Guatemala|Jamaica|Mexico|Nicaragua|Panama|Puerto Rico|United States",
 "South America":"Argentina|Brazil|Chile|Colombia|Ecuador|Paraguay|Peru|Uruguay|Venezuela",
 "Oceania":"Australia|New Zealand|Samoa"
}
REGION_MAP = {c:r for r,cs in REGIONS.items() for c in cs.split("|")}

def load_data(source=RAW_PATH):
    raw = pd.read_csv(source, dtype={"show_id":"string"}, encoding="utf-8-sig")
    missing = set(REQUIRED)-set(raw.columns)
    if missing: raise ValueError("Missing required columns: "+", ".join(sorted(missing)))
    return raw[REQUIRED].copy()

def split_labels(value):
    if pd.isna(value): return []
    return list(dict.fromkeys(x.strip() for x in str(value).split(",") if x.strip() and x.strip()!="Unknown"))

def clean_data(raw):
    d = raw.copy()
    for col in d.columns:
        if col!="release_year":
            d[col] = d[col].astype("string").str.strip().replace("",pd.NA)
    audit = {"raw_rows":len(d),"exact_duplicates":int(d.duplicated().sum())}
    d = d.drop_duplicates()
    audit["duplicate_ids"] = int(d["show_id"].duplicated().sum())
    d = d.drop_duplicates("show_id")
    # Recover minutes mistakenly located in rating when duration is absent.
    repair = d.duration.isna() & d.rating.str.fullmatch(r"\d+ min",na=False)
    audit["misplaced_durations_repaired"] = int(repair.sum())
    d.loc[repair,"duration"] = d.loc[repair,"rating"]
    d.loc[repair,"rating"] = pd.NA
    for col in ["director","cast","country","rating","listed_in","description"]:
        d[col] = d[col].fillna("Unknown")
    d["type"] = d["type"].fillna("Unknown")
    d["release_year"] = pd.to_numeric(d.release_year,errors="coerce").astype("Int64")
    d["date_added"] = pd.to_datetime(d.date_added,format="mixed",errors="coerce")
    d["added_year"] = d.date_added.dt.year.astype("Int64")
    d["added_month"] = d.date_added.dt.month.astype("Int64")
    d["addition_gap_years"] = (d.added_year-d.release_year).astype("Int64")
    dur = d.duration.str.extract(r"^(\d+)\s*(min|Season(?:s)?)$",flags=0)
    val = pd.to_numeric(dur[0],errors="coerce").astype("Int64")
    d["movie_minutes"] = val.where((d.type=="Movie") & (dur[1]=="min"))
    d["tv_seasons"] = val.where((d.type=="TV Show") & dur[1].str.startswith("Season",na=False))
    d["country_count"] = d.country.map(lambda s:len(split_labels(s)))
    d["genre_count"] = d.listed_in.map(lambda s:len(split_labels(s)))
    d["primary_country"] = d.country.map(lambda x:next(iter(split_labels(x)),"Unknown"))
    d["primary_region"] = d.primary_country.map(REGION_MAP).fillna("Unknown")
    audit["clean_rows"] = len(d)
    audit["unparsed_dates"] = int(d.date_added.isna().sum())
    audit["negative_addition_gaps"] = int((d.addition_gap_years<0).sum())
    audit["movie_runtime_missing"] = int(d.loc[d.type=="Movie","movie_minutes"].isna().sum())
    audit["tv_seasons_missing"] = int(d.loc[d.type=="TV Show","tv_seasons"].isna().sum())
    return d.reset_index(drop=True),audit

def labels_table(d, col, label):
    t = d[["show_id",col]].copy()
    t[col] = t[col].map(split_labels)
    t = t.explode(col).rename(columns={col:label}).dropna(subset=[label])
    return t.drop_duplicates(["show_id",label]).reset_index(drop=True)

def make_tables(d):
    countries = labels_table(d,"country","country")
    countries["region"] = countries.country.map(REGION_MAP).fillna("Unknown")
    regions = countries[["show_id","region"]].drop_duplicates()
    genres = labels_table(d,"listed_in","genre")
    return {"netflix":d,"countries":countries,"genres":genres,"regions":regions}

def apply_filters(d,types=None,years=None,countries=None,genres=None,ratings=None):
    mask = pd.Series(True,index=d.index)
    if types: mask &= d["type"].isin(types)
    if years: mask &= d.release_year.between(*years).fillna(False)
    if countries:
        chosen=set(countries)
        mask &= d.country.map(lambda x:bool(chosen.intersection(split_labels(x))))
    if genres:
        chosen=set(genres)
        mask &= d.listed_in.map(lambda x:bool(chosen.intersection(split_labels(x))))
    if ratings: mask &= d.rating.isin(ratings)
    return d.loc[mask].copy()

if __name__=="__main__":
    d,audit=clean_data(load_data())
    CLEAN_PATH.parent.mkdir(parents=True,exist_ok=True)
    d.to_csv(CLEAN_PATH,index=False)
    print(audit)
