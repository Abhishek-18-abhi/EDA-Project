"""Train and evaluate all 3 Netflix ML models:
1. Content-based Title Recommender (TF-IDF + cosine similarity)
2. Maturity Rating Classifier (TF-IDF + Logistic Regression)
3. Content Type Classifier: Movie vs TV Show (TF-IDF + metadata + Logistic Regression)

Run:
    .\.venv\Scripts\python.exe -m ml.train_models
"""
import json
import sys
from pathlib import Path
from typing import Dict, List, Tuple

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, f1_score
from sklearn.metrics.pairwise import linear_kernel
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from utils.data_loader import RAW_PATH, clean_data, load_data

ARTIFACTS_DIR = ROOT / "ml" / "artifacts"


def _build_text_soup(df: pd.DataFrame) -> pd.Series:
    return (
        df["title"].fillna("").astype(str) + " "
        + df["listed_in"].fillna("").astype(str) + " "
        + df["description"].fillna("").astype(str) + " "
        + df["cast"].fillna("").astype(str) + " "
        + df["director"].fillna("").astype(str) + " "
        + df["country"].fillna("").astype(str)
    )


def train_recommender(df: pd.DataFrame) -> Tuple[dict, dict]:
    soup = _build_text_soup(df)
    vectorizer = TfidfVectorizer(stop_words="english", max_features=12000, ngram_range=(1, 2))
    matrix = vectorizer.fit_transform(soup)
    meta = df[["show_id", "title", "type", "rating", "release_year", "listed_in", "country", "description"]].fillna("").to_dict(orient="records")
    title_to_idx = {str(t).strip().lower(): i for i, t in enumerate(df["title"].fillna("").astype(str))}
    artifact = {
        "matrix": matrix,
        "titles": [str(t) for t in df["title"].fillna("").astype(str)],
        "title_to_idx": title_to_idx,
        "meta": meta,
    }
    metrics = {
        "num_titles": int(len(df)),
        "vocab_size": int(len(vectorizer.vocabulary_)),
        "ngram_range": [1, 2],
        "method": "TF-IDF + Cosine Similarity",
    }
    return artifact, metrics


def train_rating_classifier(df: pd.DataFrame) -> Tuple[Pipeline, dict]:
    # Keep ratings with at least 20 examples for stable stratified training/eval
    valid = df[df["rating"].notna() & (df["rating"] != "Unknown")].copy()
    counts = valid["rating"].value_counts()
    keep = counts[counts >= 20].index
    valid = valid[valid["rating"].isin(keep)].copy()

    valid["text"] = (
        valid["description"].fillna("").astype(str) + " "
        + valid["listed_in"].fillna("").astype(str)
    )
    X = valid[["text", "type", "primary_region"]]
    y = valid["rating"].astype(str)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    pre = ColumnTransformer(
        transformers=[
            ("text", TfidfVectorizer(stop_words="english", max_features=6000, ngram_range=(1, 2)), "text"),
            ("cat", OneHotEncoder(handle_unknown="ignore"), ["type", "primary_region"]),
        ]
    )
    pipe = Pipeline([
        ("pre", pre),
        ("clf", LogisticRegression(max_iter=1000, class_weight="balanced")),
    ])
    pipe.fit(X_train, y_train)
    preds = pipe.predict(X_test)
    report = classification_report(y_test, preds, output_dict=True, zero_division=0)
    metrics = {
        "task": "Maturity Rating Classification",
        "method": "TF-IDF + OneHot + Logistic Regression",
        "train_size": int(len(X_train)),
        "test_size": int(len(X_test)),
        "classes": sorted(y.unique().tolist()),
        "accuracy": round(float(accuracy_score(y_test, preds)), 4),
        "macro_f1": round(float(f1_score(y_test, preds, average="macro")), 4),
        "weighted_f1": round(float(f1_score(y_test, preds, average="weighted")), 4),
        "per_class": {
            k: {
                "precision": round(float(v["precision"]), 3),
                "recall": round(float(v["recall"]), 3),
                "f1": round(float(v["f1-score"]), 3),
                "support": int(v["support"]),
            }
            for k, v in report.items()
            if k in keep
        },
    }
    return pipe, metrics


def train_type_classifier(df: pd.DataFrame) -> Tuple[Pipeline, dict]:
    valid = df[df["type"].isin(["Movie", "TV Show"])].copy()
    valid["text"] = (
        valid["description"].fillna("").astype(str) + " "
        + valid["listed_in"].fillna("").astype(str)
    )
    valid["release_year_num"] = pd.to_numeric(valid["release_year"], errors="coerce").fillna(valid["release_year"].median())
    valid["country_count_num"] = pd.to_numeric(valid["country_count"], errors="coerce").fillna(0)
    valid["genre_count_num"] = pd.to_numeric(valid["genre_count"], errors="coerce").fillna(1)

    X = valid[["text", "rating", "release_year_num", "country_count_num", "genre_count_num"]]
    y = valid["type"].astype(str)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    pre = ColumnTransformer(
        transformers=[
            ("text", TfidfVectorizer(stop_words="english", max_features=6000, ngram_range=(1, 2)), "text"),
            ("cat", OneHotEncoder(handle_unknown="ignore"), ["rating"]),
            ("num", StandardScaler(), ["release_year_num", "country_count_num", "genre_count_num"]),
        ]
    )
    pipe = Pipeline([
        ("pre", pre),
        ("clf", LogisticRegression(max_iter=1000, class_weight="balanced")),
    ])
    pipe.fit(X_train, y_train)
    preds = pipe.predict(X_test)
    report = classification_report(y_test, preds, output_dict=True, zero_division=0)
    metrics = {
        "task": "Content Type Classification (Movie vs TV Show)",
        "method": "TF-IDF + OneHot + Scaled Metadata + Logistic Regression",
        "train_size": int(len(X_train)),
        "test_size": int(len(X_test)),
        "classes": sorted(y.unique().tolist()),
        "accuracy": round(float(accuracy_score(y_test, preds)), 4),
        "macro_f1": round(float(f1_score(y_test, preds, average="macro")), 4),
        "weighted_f1": round(float(f1_score(y_test, preds, average="weighted")), 4),
        "per_class": {
            k: {
                "precision": round(float(v["precision"]), 3),
                "recall": round(float(v["recall"]), 3),
                "f1": round(float(v["f1-score"]), 3),
                "support": int(v["support"]),
            }
            for k, v in report.items()
            if k in ["Movie", "TV Show"]
        },
    }
    return pipe, metrics


def train_all(save: bool = True) -> dict:
    raw = load_data(RAW_PATH)
    clean, _ = clean_data(raw)

    print("Training 1/3: Title Recommender (TF-IDF + cosine similarity)...")
    rec_art, rec_metrics = train_recommender(clean)

    print("Training 2/3: Maturity Rating Classifier...")
    rating_pipe, rating_metrics = train_rating_classifier(clean)

    print("Training 3/3: Movie vs TV Show Classifier...")
    type_pipe, type_metrics = train_type_classifier(clean)

    all_metrics = {
        "recommender": rec_metrics,
        "rating_classifier": rating_metrics,
        "type_classifier": type_metrics,
    }

    if save:
        ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
        joblib.dump(rec_art, ARTIFACTS_DIR / "recommender.joblib", compress=3)
        joblib.dump(rating_pipe, ARTIFACTS_DIR / "rating_clf.joblib", compress=3)
        joblib.dump(type_pipe, ARTIFACTS_DIR / "type_clf.joblib", compress=3)
        (ARTIFACTS_DIR / "metrics.json").write_text(json.dumps(all_metrics, indent=2), encoding="utf-8")
        print(f"Saved artifacts to {ARTIFACTS_DIR}")

    print(json.dumps(all_metrics, indent=2))
    return all_metrics


def recommend_titles(rec_art: dict, query_title: str, top_n: int = 8) -> Tuple[str, List[dict]]:
    q = query_title.strip().lower()
    if not q:
        raise ValueError("Please provide a title.")
    idx = rec_art["title_to_idx"].get(q)
    if idx is None:
        # Substring fallback match
        matches = [i for i, t in enumerate(rec_art["titles"]) if q in t.lower()]
        if not matches:
            raise KeyError(f"Title '{query_title}' not found in the catalogue.")
        idx = matches[0]
    sims = linear_kernel(rec_art["matrix"][idx], rec_art["matrix"]).flatten()
    ranked = np.argsort(-sims)
    results = []
    for i in ranked:
        if i == idx:
            continue
        item = dict(rec_art["meta"][i])
        item["similarity"] = round(float(sims[i]) * 100, 1)
        results.append(item)
        if len(results) >= top_n:
            break
    return rec_art["titles"][idx], results


if __name__ == "__main__":
    train_all(save=True)
