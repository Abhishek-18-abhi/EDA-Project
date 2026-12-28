"""FastAPI backend serving Netflix EDA analytics and AI assistant endpoints."""
import base64
import hashlib
import io
import math
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from scipy.stats import gaussian_kde

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ai.chatbot import answer as run_chat
from ai.llm_provider import configured_key, configured_model
from utils.data_loader import RAW_PATH, apply_filters, clean_data, load_data, make_tables
from utils.statistics import NUMERIC, count_table, iqr_outliers, summarize, z_outliers
import json
import joblib
from ml.train_models import ARTIFACTS_DIR, recommend_titles, train_all

app = FastAPI(title="Netflix Insight API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Lazy-loaded dataset cache (fast across serverless warm invocations)
_CACHE: Dict[str, Any] = {}


def get_data():
    if "raw" not in _CACHE:
        raw = load_data(RAW_PATH)
        clean, audit = clean_data(raw)
        tables = make_tables(clean)
        _CACHE.update({"raw": raw, "clean": clean, "audit": audit, "tables": tables})
    return _CACHE["raw"], _CACHE["clean"], _CACHE["audit"], _CACHE["tables"]


def safe_val(v: Any) -> Any:
    if v is None:
        return None
    if isinstance(v, (np.floating, float)):
        if math.isnan(v) or math.isinf(v):
            return None
        return round(float(v), 4)
    if isinstance(v, (np.integer, int)):
        return int(v)
    if isinstance(v, pd.Timestamp):
        return v.isoformat()[:10]
    if pd.isna(v):
        return None
    return v


def df_to_records(df: pd.DataFrame, limit: Optional[int] = None) -> List[Dict[str, Any]]:
    if limit is not None:
        df = df.head(limit)
    out = []
    for rec in df.to_dict(orient="records"):
        out.append({str(k): safe_val(v) for k, v in rec.items()})
    return out


class Filters(BaseModel):
    types: List[str] = Field(default_factory=list)
    year_min: Optional[int] = None
    year_max: Optional[int] = None
    countries: List[str] = Field(default_factory=list)
    genres: List[str] = Field(default_factory=list)
    ratings: List[str] = Field(default_factory=list)


class ExplorerRequest(BaseModel):
    filters: Filters = Field(default_factory=Filters)
    raw_mode: bool = False
    search: str = ""
    page: int = 1
    page_size: int = 50


class DescriptiveRequest(BaseModel):
    filters: Filters = Field(default_factory=Filters)
    freq_col: str = "rating"


class UnivariateRequest(BaseModel):
    filters: Filters = Field(default_factory=Filters)
    column: str = "movie_minutes"


class BivariateRequest(BaseModel):
    filters: Filters = Field(default_factory=Filters)
    x_col: str = "release_year"
    y_col: str = "movie_minutes"


class MultivariateRequest(BaseModel):
    filters: Filters = Field(default_factory=Filters)
    subset: str = "Movies"


class OutlierRequest(BaseModel):
    filters: Filters = Field(default_factory=Filters)
    column: str = "movie_minutes"


class ChatRequest(BaseModel):
    question: str
    filters: Filters = Field(default_factory=Filters)
    history: List[str] = Field(default_factory=list)
    api_key: str = ""
    model: str = ""
    page: str = "Overview"


def filter_df(f: Filters):
    raw, clean, audit, _ = get_data()
    years = None
    if f.year_min is not None and f.year_max is not None:
        years = (int(f.year_min), int(f.year_max))
    d = apply_filters(
        clean,
        types=f.types or None,
        years=years,
        countries=f.countries or None,
        genres=f.genres or None,
        ratings=f.ratings or None,
    )
    return d, make_tables(d), raw, clean, audit


def groups(d, table, label, by=None):
    t = table.merge(d[["show_id"] + ([by] if by else [])], on="show_id")
    g = [label] + ([by] if by else [])
    return t.groupby(g, dropna=False).show_id.nunique().reset_index(name="titles").sort_values("titles", ascending=False)


PAGES = [
    "Overview",
    "Dataset explorer",
    "Data quality",
    "Descriptive statistics",
    "Univariate analysis",
    "Bivariate analysis",
    "Multivariate analysis",
    "Genre analysis",
    "Rating analysis",
    "Country & region analysis",
    "Trend analysis",
    "Outlier analysis",
    "ML Lab",
    "Reports & insights",
    "EDA study guide",
]


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/meta")
def meta():
    raw, clean, _, tables = get_data()
    valid_years = clean.release_year.dropna()
    return {
        "pages": PAGES,
        "total_raw": int(len(raw)),
        "total_clean": int(len(clean)),
        "types": sorted(str(x) for x in clean.type.dropna().unique()),
        "year_min": int(valid_years.min()) if not valid_years.empty else 1925,
        "year_max": int(valid_years.max()) if not valid_years.empty else 2021,
        "countries": sorted(str(x) for x in tables["countries"].country.dropna().unique()),
        "genres": sorted(str(x) for x in tables["genres"].genre.dropna().unique()),
        "ratings": sorted(str(x) for x in clean.rating.dropna().unique()),
        "numeric_columns": NUMERIC,
        "gemini_model": configured_model(),
        "has_env_gemini_key": bool(configured_key()),
    }


@app.post("/api/overview")
def overview(filters: Filters):
    d, tables, _, clean, _ = filter_df(filters)
    n = len(d)
    movies = int((d.type == "Movie").sum())
    tv = int((d.type == "TV Show").sum())
    countries_count = int(tables["countries"].country.nunique()) if n else 0
    content_mix = df_to_records(count_table(d.type, "type")) if n else []
    trend = (
        df_to_records(
            d.dropna(subset=["added_year"])
            .groupby("added_year")
            .size()
            .rename("titles")
            .reset_index()
            .sort_values("added_year")
        )
        if n
        else []
    )
    top_genres = df_to_records(count_table(tables["genres"].genre, "genre", 10)) if n else []
    top_countries = df_to_records(count_table(tables["countries"].country, "country", 10)) if n else []
    return {
        "selected_count": n,
        "total_count": int(len(clean)),
        "kpis": {"titles": n, "movies": movies, "tv_shows": tv, "countries": countries_count},
        "content_mix": content_mix,
        "trend": trend,
        "top_genres": top_genres,
        "top_countries": top_countries,
        "insight": (
            f"Of {n:,} selected titles, {movies:,} are movies ({100*movies/max(n,1):.1f}%) "
            f"and {tv:,} are TV shows ({100*tv/max(n,1):.1f}%). Genre and country counts can "
            "exceed the total because a title can belong to more than one group."
        ),
    }


@app.post("/api/explorer")
def explorer(req: ExplorerRequest):
    d, _, raw, _, _ = filter_df(req.filters)
    data = raw if req.raw_mode else d
    if req.search.strip():
        q = req.search.strip()
        mask = pd.Series(False, index=data.index)
        for c in ["title", "director", "description", "cast"]:
            if c in data.columns:
                mask |= data[c].astype("string").str.contains(q, case=False, regex=False, na=False)
        data = data[mask]
    total = len(data)
    page_size = max(10, min(200, req.page_size))
    page = max(1, req.page)
    start = (page - 1) * page_size
    chunk = data.iloc[start : start + page_size]
    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "columns": [str(c) for c in data.columns],
        "rows": df_to_records(chunk),
    }


@app.get("/api/quality")
def quality():
    raw, _, audit, _ = get_data()
    missing = raw.isna().sum().rename("missing").rename_axis("column").reset_index()
    missing["percent"] = (100 * missing.missing / max(len(raw), 1)).round(2)
    var_types = [
        {"field": str(col), "raw_dtype": str(dtype), "type": t}
        for col, dtype, t in zip(
            raw.columns,
            raw.dtypes,
            [
                "Identifier", "Nominal", "Text", "Text / nominal", "Multi-label", "Multi-label",
                "Temporal", "Discrete quantitative", "Ordinal/nominal classification",
                "Mixed units", "Multi-label", "Text",
            ],
        )
    ]
    sample_raw = raw.iloc[: min(120, len(raw))]
    matrix_cols = [str(c) for c in raw.columns]
    matrix = [[int(x) for x in row] for row in sample_raw.isna().astype(int).values.tolist()]
    return {
        "audit": {k: safe_val(v) for k, v in audit.items()},
        "missing": df_to_records(missing),
        "variable_types": var_types,
        "matrix_columns": matrix_cols,
        "matrix": matrix,
    }


@app.post("/api/descriptive")
def descriptive(req: DescriptiveRequest):
    d, _, _, _, _ = filter_df(req.filters)
    if d.empty:
        return {"selected_count": 0, "summary": [], "frequency": [], "freq_col": req.freq_col}
    summary_df = pd.DataFrame({c: summarize(d[c]) for c in NUMERIC}).T.reset_index().rename(columns={"index": "variable"})
    col = req.freq_col if req.freq_col in {"type", "rating", "primary_country", "primary_region", "release_year", "tv_seasons"} else "rating"
    freq = df_to_records(count_table(d[col], col, 20))
    return {
        "selected_count": len(d),
        "summary": df_to_records(summary_df),
        "frequency": [{**r, "label": str(r[col])} for r in freq],
        "freq_col": col,
    }


@app.post("/api/univariate")
def univariate(req: UnivariateRequest):
    d, _, _, _, _ = filter_df(req.filters)
    col = req.column if req.column in NUMERIC else "movie_minutes"
    s = d[col].dropna().astype(float)
    if s.empty:
        return {"selected_count": len(d), "column": col, "empty": True}
    counts, edges = np.histogram(s, bins=min(28, max(8, int(s.nunique()))))
    histogram = [
        {"bin": f"{edges[i]:.0f}-{edges[i+1]:.0f}", "mid": round(float((edges[i] + edges[i + 1]) / 2), 2), "count": int(counts[i])}
        for i in range(len(counts))
    ]
    q1, med, q3 = float(s.quantile(0.25)), float(s.median()), float(s.quantile(0.75))
    iqr = q3 - q1
    box = {
        "min": round(float(s.min()), 2),
        "q1": round(q1, 2),
        "median": round(med, 2),
        "q3": round(q3, 2),
        "max": round(float(s.max()), 2),
        "mean": round(float(s.mean()), 2),
        "std": round(float(s.std(ddof=1)), 2) if len(s) > 1 else 0.0,
        "lower_fence": round(q1 - 1.5 * iqr, 2),
        "upper_fence": round(q3 + 1.5 * iqr, 2),
        "count": int(len(s)),
    }
    kde = []
    if len(s) > 2 and s.nunique() > 1:
        xs = np.linspace(float(s.min()), float(s.max()), 80)
        ys = gaussian_kde(s)(xs)
        kde = [{"x": round(float(x), 2), "density": round(float(y), 6)} for x, y in zip(xs, ys)]
    return {
        "selected_count": len(d),
        "column": col,
        "empty": False,
        "histogram": histogram,
        "box": box,
        "kde": kde,
        "type_counts": df_to_records(count_table(d.type, "type", 10)),
        "rating_counts": df_to_records(count_table(d.rating, "rating", 15)),
    }


@app.post("/api/bivariate")
def bivariate(req: BivariateRequest):
    d, _, _, _, _ = filter_df(req.filters)
    x_col = req.x_col if req.x_col in NUMERIC else "release_year"
    y_col = req.y_col if req.y_col in NUMERIC else "movie_minutes"
    scatter = []
    stats = None
    line = []
    if x_col != y_col and not d.empty:
        pair = d[[x_col, y_col, "type", "title"]].dropna()
        if len(pair) > 1:
            corr = pair[x_col].corr(pair[y_col])
            cov = pair[x_col].cov(pair[y_col])
            slope = intercept = None
            if pair[x_col].nunique() > 1 and pair[y_col].nunique() > 1:
                slope, intercept = np.polyfit(pair[x_col].astype(float), pair[y_col].astype(float), 1)
                x0, x1 = float(pair[x_col].min()), float(pair[x_col].max())
                line = [
                    {"x": round(x0, 2), "y": round(float(slope * x0 + intercept), 2)},
                    {"x": round(x1, 2), "y": round(float(slope * x1 + intercept), 2)},
                ]
            stats = {
                "n": int(len(pair)),
                "pearson_r": safe_val(corr),
                "covariance": safe_val(cov),
                "slope": safe_val(slope),
            }
            sample = pair.sample(n=min(400, len(pair)), random_state=42)
            scatter = [
                {"x": safe_val(r[x_col]), "y": safe_val(r[y_col]), "type": str(r["type"]), "title": str(r["title"])}
                for r in sample.to_dict(orient="records")
            ]
    cross = d.groupby(["rating", "type"]).size().unstack(fill_value=0).reset_index() if not d.empty else pd.DataFrame()
    rating_by_type = []
    if not cross.empty:
        for rec in cross.to_dict(orient="records"):
            rating_by_type.append({
                "rating": str(rec["rating"]),
                "Movie": int(rec.get("Movie", 0)),
                "TV Show": int(rec.get("TV Show", 0)),
            })
    movie = d[d.type == "Movie"].dropna(subset=["movie_minutes"]) if not d.empty else pd.DataFrame()
    movie_by_rating = []
    if not movie.empty:
        grp = movie.groupby("rating")["movie_minutes"].agg(["count", "median", "mean", "min", "max"]).reset_index()
        movie_by_rating = df_to_records(grp.sort_values("count", ascending=False))
    return {
        "selected_count": len(d),
        "x_col": x_col,
        "y_col": y_col,
        "stats": stats,
        "scatter": scatter,
        "trend_line": line,
        "rating_by_type": rating_by_type,
        "movie_by_rating": movie_by_rating,
    }


@app.post("/api/multivariate")
def multivariate(req: MultivariateRequest):
    d, tables, _, _, _ = filter_df(req.filters)
    is_movies = req.subset != "TV shows"
    subset = d[d.type == ("Movie" if is_movies else "TV Show")]
    fields = ["release_year", "movie_minutes" if is_movies else "tv_seasons", "addition_gap_years", "country_count", "genre_count"]
    nums = subset[fields].astype(float) if not subset.empty else pd.DataFrame(columns=fields)
    if len(nums.dropna()) < 3:
        return {"selected_count": len(d), "subset": req.subset, "empty": True, "fields": fields, "corr": [], "cov": [], "genres_by_type": []}
    corr = nums.corr(min_periods=3)
    cov = nums.cov(min_periods=3)
    corr_rows = [{"row": r, **{c: safe_val(corr.loc[r, c]) for c in fields}} for r in fields]
    cov_rows = [{"row": r, **{c: safe_val(cov.loc[r, c]) for c in fields}} for r in fields]
    g = groups(d, tables["genres"], "genre", "type")
    top = g.groupby("genre").titles.sum().nlargest(10).index
    piv = g[g.genre.isin(top)].pivot_table(index="genre", columns="type", values="titles", fill_value=0).reset_index()
    genres_by_type = [
        {"genre": str(r["genre"]), "Movie": int(r.get("Movie", 0)), "TV Show": int(r.get("TV Show", 0))}
        for r in piv.to_dict(orient="records")
    ]
    return {
        "selected_count": len(d),
        "subset": req.subset,
        "empty": False,
        "fields": fields,
        "corr": corr_rows,
        "cov": cov_rows,
        "genres_by_type": genres_by_type,
    }


@app.post("/api/genre")
def genre(filters: Filters):
    d, tables, _, _, _ = filter_df(filters)
    if d.empty:
        return {"selected_count": 0, "top_genres": [], "combinations": [], "trends": [], "trend_keys": []}
    g = groups(d, tables["genres"], "genre")
    combos = groups(d, d[["show_id", "listed_in"]].rename(columns={"listed_in": "combination"}), "combination")
    top6 = list(g.head(6).genre)
    t = tables["genres"].merge(d[["show_id", "release_year"]], on="show_id")
    t = t[t.genre.isin(top6)].dropna(subset=["release_year"])
    piv = t.groupby(["release_year", "genre"]).show_id.nunique().unstack(fill_value=0).reset_index().sort_values("release_year")
    trends = [
        {"release_year": int(r["release_year"]), **{k: int(r.get(k, 0)) for k in top6}}
        for r in piv.to_dict(orient="records")
    ]
    return {
        "selected_count": len(d),
        "top_genres": df_to_records(g.head(15)),
        "combinations": df_to_records(combos.head(12)),
        "trends": trends,
        "trend_keys": top6,
    }


@app.post("/api/rating")
def rating(filters: Filters):
    d, tables, _, _, _ = filter_df(filters)
    if d.empty:
        return {"selected_count": 0, "counts": [], "by_type": [], "heatmap": [], "heatmap_cols": []}
    counts = df_to_records(count_table(d.rating, "rating", 20))
    cross = d.groupby(["rating", "type"]).size().unstack(fill_value=0).reset_index()
    by_type = [
        {"rating": str(r["rating"]), "Movie": int(r.get("Movie", 0)), "TV Show": int(r.get("TV Show", 0))}
        for r in cross.to_dict(orient="records")
    ]
    g = tables["genres"].merge(d[["show_id", "rating"]], on="show_id")
    top_g = g.genre.value_counts().head(8).index
    piv = pd.crosstab(g[g.genre.isin(top_g)].genre, g[g.genre.isin(top_g)].rating)
    cols = [str(c) for c in piv.columns]
    heatmap = [{"genre": str(idx), **{str(c): int(piv.loc[idx, c]) for c in piv.columns}} for idx in piv.index]
    return {
        "selected_count": len(d),
        "counts": counts,
        "by_type": by_type,
        "heatmap": heatmap,
        "heatmap_cols": cols,
    }


@app.post("/api/countries")
def countries(filters: Filters):
    d, tables, _, _, _ = filter_df(filters)
    if d.empty:
        return {"selected_count": 0, "top_countries": [], "regions": [], "by_type": [], "all_countries": []}
    c = groups(d, tables["countries"], "country")
    r = groups(d, tables["regions"], "region")
    g = groups(d, tables["countries"], "country", "type")
    top10 = list(c.head(10).country)
    piv = g[g.country.isin(top10)].pivot_table(index="country", columns="type", values="titles", fill_value=0).reset_index()
    by_type = [
        {"country": str(row["country"]), "Movie": int(row.get("Movie", 0)), "TV Show": int(row.get("TV Show", 0))}
        for row in piv.to_dict(orient="records")
    ]
    by_type.sort(key=lambda x: x["Movie"] + x["TV Show"], reverse=True)
    return {
        "selected_count": len(d),
        "top_countries": df_to_records(c.head(15)),
        "regions": df_to_records(r),
        "by_type": by_type,
        "all_countries": df_to_records(c),
    }


@app.post("/api/trends")
def trends(filters: Filters):
    d, _, _, _, _ = filter_df(filters)
    if d.empty:
        return {"selected_count": 0, "release": [], "added": [], "monthly": [], "heatmap": []}
    rel = d.dropna(subset=["release_year"]).groupby(["release_year", "type"]).size().unstack(fill_value=0).reset_index().sort_values("release_year")
    release = [{"year": int(r["release_year"]), "Movie": int(r.get("Movie", 0)), "TV Show": int(r.get("TV Show", 0))} for r in rel.to_dict(orient="records")]
    add = d.dropna(subset=["added_year"]).groupby(["added_year", "type"]).size().unstack(fill_value=0).reset_index().sort_values("added_year")
    added = [{"year": int(r["added_year"]), "Movie": int(r.get("Movie", 0)), "TV Show": int(r.get("TV Show", 0))} for r in add.to_dict(orient="records")]
    dated = d.dropna(subset=["date_added"]).copy()
    monthly_list = []
    heat = []
    if not dated.empty:
        dated["month"] = dated.date_added.dt.to_period("M").dt.to_timestamp()
        m = dated.groupby("month").size().rename("titles").reset_index()
        m = m.set_index("month").asfreq("MS", fill_value=0).reset_index()
        m["ma3"] = m.titles.rolling(3, min_periods=3).mean()
        monthly_list = [{"month": str(r["month"])[:7], "titles": int(r["titles"]), "ma3": safe_val(r["ma3"])} for r in m.to_dict(orient="records")]
        ct = pd.crosstab(dated.added_year, dated.added_month)
        heat = [{"year": int(yr), **{str(mo): int(ct.loc[yr, mo]) if mo in ct.columns else 0 for mo in range(1, 13)}} for yr in sorted(ct.index)]
    return {"selected_count": len(d), "release": release, "added": added, "monthly": monthly_list, "heatmap": heat}


@app.post("/api/outliers")
def outliers(req: OutlierRequest):
    d, _, _, _, _ = filter_df(req.filters)
    allowed = ["movie_minutes", "tv_seasons", "addition_gap_years", "release_year", "country_count", "genre_count"]
    col = req.column if req.column in allowed else "movie_minutes"
    s = d[col].dropna()
    if s.empty:
        return {"selected_count": len(d), "column": col, "empty": True}
    out, lo, hi = iqr_outliers(d, col)
    z = z_outliers(d, col)
    t = d[["title", col]].dropna().reset_index(drop=True)
    t["row"] = t.index
    t["flag"] = np.where((t[col] < lo) | (t[col] > hi), "Potential outlier", "Typical")
    sample = t.sample(n=min(450, len(t)), random_state=42).sort_values("row")
    return {
        "selected_count": len(d),
        "column": col,
        "empty": False,
        "iqr_count": int(len(out)),
        "z_count": int(len(z)),
        "valid_count": int(len(s)),
        "lower_fence": round(float(lo), 2),
        "upper_fence": round(float(hi), 2),
        "points": [{"row": int(r["row"]), "value": safe_val(r[col]), "title": str(r["title"]), "flag": str(r["flag"])} for r in sample.to_dict(orient="records")],
        "rows": df_to_records(out[["title", "type", col, "rating", "country"]].sort_values(col, ascending=False).head(150)),
    }


@app.post("/api/reports")
def reports(filters: Filters):
    d, tables, _, _, _ = filter_df(filters)
    n = len(d)
    m = int((d.type == "Movie").sum())
    topg = tables["genres"].genre.value_counts()
    topc = tables["countries"].country.value_counts()
    rated = d.rating.value_counts()
    lines = [
        f"Selection: {n:,} catalogue titles.",
        f"Movies: {m:,} ({100*m/max(n,1):.1f}%).",
    ]
    if not topg.empty:
        lines.append(f"Most common genre association: {topg.index[0]} ({int(topg.iloc[0]):,} titles).")
    if not topc.empty:
        lines.append(f"Most common country association: {topc.index[0]} ({int(topc.iloc[0]):,} titles).")
    if not rated.empty:
        lines.append(f"Most common maturity rating: {rated.index[0]} ({int(rated.iloc[0]):,} titles).")
    md = (
        "# Netflix catalogue — filtered EDA report\n\n"
        + "\n".join("- " + x for x in lines)
        + "\n\n## Limitations\nHistorical catalogue snapshot. No audience ratings, views, revenue or live availability. Multi-label title associations.\n\n## Recommendation\nInvestigate catalogue composition with additional verified market data.\n"
    )
    return {
        "selected_count": n,
        "insights": lines,
        "recommendations": "Compare underrepresented genres across regions before investigating catalogue diversification. Monitor title mix by year, and audit missing metadata and unusual duration/gap records. Combine this catalogue with licensed viewing or revenue data before judging popularity, demand or commercial success.",
        "limitations": "Historical snapshot through 2021; multi-label countries and genres; incomplete metadata; no subscriber or viewing counts, revenue, user reviews, current availability or causal evidence.",
        "markdown": md,
    }


@app.post("/api/chat")
def chat(req: ChatRequest):
    q = req.question.strip()
    if not q:
        raise HTTPException(status_code=400, detail="Question cannot be empty.")
    d, _, raw, _, _ = filter_df(req.filters)
    key = req.api_key.strip() or configured_key()
    if not key:
        raise HTTPException(status_code=400, detail="GEMINI_API_KEY is not configured. Add it in Gemini AI Settings or .env.")
    model = req.model.strip() or configured_model()
    ans = run_chat(q, d, req.history[-8:], key=key, model=model, mode="gemini", raw=raw)
    image_b64 = base64.b64encode(ans["image"]).decode("ascii") if ans.get("image") else None
    table = None
    if ans.get("table") is not None and not ans["table"].empty:
        tbl_df = ans["table"]
        table = {
            "columns": [str(c) for c in tbl_df.columns],
            "rows": df_to_records(tbl_df, limit=200),
            "csv": tbl_df.to_csv(index=False),
        }
    return {
        "question": q,
        "text": ans.get("text", ""),
        "provider": ans.get("provider", "Gemini AI"),
        "sql": ans.get("sql", ""),
        "title": ans.get("title", ""),
        "image_base64": image_b64,
        "table": table,
        "scope": f"Kaggle · {len(d):,} selected titles · {req.page}",
    }


class RecommendRequest(BaseModel):
    title: str
    top_n: int = 8


class PredictRatingRequest(BaseModel):
    description: str = ""
    listed_in: str = ""
    type: str = "Movie"
    primary_region: str = "North America"


class PredictTypeRequest(BaseModel):
    description: str = ""
    listed_in: str = ""
    rating: str = "TV-MA"
    release_year: int = 2020
    country_count: int = 1
    genre_count: int = 2


def _ensure_ml_artifacts():
    if "ml_rec" not in _CACHE:
        metrics_path = ARTIFACTS_DIR / "metrics.json"
        if not metrics_path.exists():
            train_all(save=True)
        _CACHE["ml_metrics"] = json.loads(metrics_path.read_text(encoding="utf-8"))
        _CACHE["ml_rec"] = joblib.load(ARTIFACTS_DIR / "recommender.joblib")
        _CACHE["ml_rating"] = joblib.load(ARTIFACTS_DIR / "rating_clf.joblib")
        _CACHE["ml_type"] = joblib.load(ARTIFACTS_DIR / "type_clf.joblib")
    return _CACHE["ml_metrics"], _CACHE["ml_rec"], _CACHE["ml_rating"], _CACHE["ml_type"]


@app.get("/api/ml/metrics")
def ml_metrics():
    metrics, rec, _, _ = _ensure_ml_artifacts()
    return {**metrics, "sample_titles": rec["titles"][:200]}


@app.post("/api/ml/recommend")
def ml_recommend(req: RecommendRequest):
    _, rec, _, _ = _ensure_ml_artifacts()
    try:
        matched, results = recommend_titles(rec, req.title, top_n=max(1, min(20, req.top_n)))
        return {"matched_title": matched, "recommendations": results}
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.post("/api/ml/predict-rating")
def ml_predict_rating(req: PredictRatingRequest):
    _, _, rating_pipe, _ = _ensure_ml_artifacts()
    text = f"{req.description} {req.listed_in}".strip()
    if not text:
        raise HTTPException(status_code=400, detail="Enter a description or genre.")
    X = pd.DataFrame([{"text": text, "type": req.type, "primary_region": req.primary_region}])
    pred = str(rating_pipe.predict(X)[0])
    probs = rating_pipe.predict_proba(X)[0]
    classes = rating_pipe.classes_
    ranked = sorted(
        [{"rating": str(c), "probability": round(float(p) * 100, 1)} for c, p in zip(classes, probs)],
        key=lambda x: x["probability"],
        reverse=True,
    )
    return {"predicted_rating": pred, "probabilities": ranked[:6]}


@app.post("/api/ml/predict-type")
def ml_predict_type(req: PredictTypeRequest):
    _, _, _, type_pipe = _ensure_ml_artifacts()
    text = f"{req.description} {req.listed_in}".strip()
    if not text:
        raise HTTPException(status_code=400, detail="Enter a description or genre.")
    X = pd.DataFrame([{
        "text": text,
        "rating": req.rating,
        "release_year_num": req.release_year,
        "country_count_num": req.country_count,
        "genre_count_num": req.genre_count,
    }])
    pred = str(type_pipe.predict(X)[0])
    probs = type_pipe.predict_proba(X)[0]
    classes = type_pipe.classes_
    ranked = sorted(
        [{"type": str(c), "probability": round(float(p) * 100, 1)} for c, p in zip(classes, probs)],
        key=lambda x: x["probability"],
        reverse=True,
    )
    return {"predicted_type": pred, "probabilities": ranked}


@app.post("/api/export/csv")
def export_csv(filters: Filters, raw_mode: bool = Query(False)):
    d, _, raw, _, _ = filter_df(filters)
    data = raw if raw_mode else d
    buf = io.StringIO()
    data.to_csv(buf, index=False)
    filename = "netflix_original.csv" if raw_mode else "netflix_filtered.csv"
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
