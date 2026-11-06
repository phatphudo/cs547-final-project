"""SQLite metadata store and local TF-IDF vector index."""

from __future__ import annotations

import os
import re
import sqlite3
from pathlib import Path
from typing import Any

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

from bayrent.data import LISTINGS

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = Path(os.getenv("BAYRENT_DB_PATH", ROOT / "data" / "bayrent.sqlite3"))
INDEX_PATH = Path(os.getenv("BAYRENT_INDEX_PATH", ROOT / "data" / "vector_index.npz"))


def clean_text(value: str) -> str:
    """Normalize whitespace while preserving readable listing content."""
    return re.sub(r"\s+", " ", value).strip()


def connect() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def initialize() -> None:
    """Create the schema and seed sample rows; safe to run repeatedly."""
    with connect() as conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS listings (
            id TEXT PRIMARY KEY, title TEXT NOT NULL, city TEXT NOT NULL,
            zip_code TEXT NOT NULL, rent INTEGER NOT NULL CHECK(rent >= 0),
            room_type TEXT NOT NULL, bedrooms REAL NOT NULL, bathrooms REAL NOT NULL,
            smoking_policy TEXT NOT NULL, pet_policy TEXT NOT NULL,
            available_date TEXT NOT NULL, description TEXT NOT NULL,
            document_text TEXT NOT NULL, fictional INTEGER NOT NULL DEFAULT 1
        )""")
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_listings_city_rent ON listings(city, rent)"
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_listings_room_type ON listings(room_type)"
        )
        for item in LISTINGS:
            text = clean_text(
                " ".join(
                    [
                        item["title"],
                        item["description"],
                        item["city"],
                        item["room_type"],
                        item["pet_policy"],
                        item["smoking_policy"],
                    ]
                )
            )
            conn.execute(
                """INSERT OR IGNORE INTO listings
                (id,title,city,zip_code,rent,room_type,bedrooms,bathrooms,smoking_policy,pet_policy,available_date,description,document_text,fictional)
                VALUES (:id,:title,:city,:zip_code,:rent,:room_type,:bedrooms,:bathrooms,:smoking_policy,:pet_policy,:available_date,:description,:document_text,1)""",
                {**item, "document_text": text},
            )
        # Remove records deleted from the authoritative JSON corpus.
        corpus_ids = [item["id"] for item in LISTINGS]
        placeholders = ",".join("?" for _ in corpus_ids)
        conn.execute(
            f"DELETE FROM listings WHERE id NOT IN ({placeholders})", corpus_ids
        )
    build_index()


def build_index() -> None:
    """Chunk at listing boundaries (one document per listing) and save a local TF-IDF vector index."""
    rows = list_listings()
    texts = [r["document_text"] for r in rows]
    ids = [r["id"] for r in rows]
    vectorizer = TfidfVectorizer(
        ngram_range=(1, 2), stop_words="english", sublinear_tf=True
    )
    matrix = vectorizer.fit_transform(texts)
    INDEX_PATH.parent.mkdir(parents=True, exist_ok=True)
    with INDEX_PATH.open("wb") as f:
        # Explicit Unicode dtypes keep the archive loadable with allow_pickle=False.
        np.savez_compressed(
            f,
            ids=np.asarray(ids, dtype=np.str_),
            terms=np.asarray(vectorizer.get_feature_names_out(), dtype=np.str_),
            matrix=matrix.toarray(),
        )


def list_listings(filters: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    filters = filters or {}
    clauses, params = [], []
    for key in ("city", "room_type", "pet_policy", "smoking_policy"):
        if filters.get(key):
            clauses.append(f"lower({key}) = lower(?)")
            params.append(filters[key])
    if filters.get("pets_allowed"):
        clauses.append("lower(pet_policy) != 'no pets'")
    if filters.get("max_rent") is not None:
        clauses.append("rent <= ?")
        params.append(int(filters["max_rent"]))
    if filters.get("min_rent") is not None:
        clauses.append("rent >= ?")
        params.append(int(filters["min_rent"]))
    if filters.get("bedrooms") is not None:
        clauses.append("bedrooms = ?")
        params.append(float(filters["bedrooms"]))
    sql = (
        "SELECT * FROM listings"
        + (" WHERE " + " AND ".join(clauses) if clauses else "")
        + " ORDER BY id"
    )
    with connect() as conn:
        return [dict(r) for r in conn.execute(sql, params).fetchall()]


def get_listing(listing_id: str) -> dict[str, Any] | None:
    with connect() as conn:
        row = conn.execute(
            "SELECT * FROM listings WHERE upper(id)=upper(?)", (listing_id,)
        ).fetchone()
        return dict(row) if row else None


def search(
    query: str,
    filters: dict[str, Any] | None = None,
    method: str = "vector",
    limit: int = 5,
) -> list[dict[str, Any]]:
    """Search using keyword overlap or local TF-IDF cosine similarity; exact filters use SQLite."""
    candidates = list_listings(filters)
    if not candidates or not query.strip():
        return []
    terms = re.findall(r"[a-z0-9]+", query.lower())
    if method == "keyword":

        def score(row: dict[str, Any]) -> float:
            text = row["document_text"].lower()
            return sum(text.count(term) for term in terms) / max(1, len(set(terms)))

        ranked = [(score(r), r) for r in candidates]
    elif method == "vector":
        if not INDEX_PATH.exists():
            initialize()
        try:
            with np.load(INDEX_PATH, allow_pickle=False) as data:
                ids = data["ids"].tolist()
                corpus = data["matrix"]
                vocab = {term: i for i, term in enumerate(data["terms"].tolist())}
        except ValueError as exc:
            # Recover from the legacy archive, whose variable length strings were
            # saved as object arrays. Rebuild with fixed-width Unicode above.
            if "Object arrays cannot be loaded" not in str(exc):
                raise
            build_index()
            with np.load(INDEX_PATH, allow_pickle=False) as data:
                ids = data["ids"].tolist()
                corpus = data["matrix"]
                vocab = {term: i for i, term in enumerate(data["terms"].tolist())}
        qv = np.zeros(corpus.shape[1], dtype=float)
        for term, i in vocab.items():
            if term in query.lower():
                qv[i] = 1.0
        # Include simple word tokens, including terms absent from any exact substring match.
        for token in set(terms):
            if token in vocab:
                qv[vocab[token]] = 1.0
        norm = np.linalg.norm(qv)
        sims = corpus @ (qv / norm) if norm else np.zeros(len(ids))
        scores = dict(zip(ids, sims.tolist()))
        ranked = [(scores.get(r["id"], 0.0), r) for r in candidates]
    else:
        raise ValueError("method must be 'keyword' or 'vector'")
    ranked.sort(key=lambda pair: (pair[0], pair[1]["id"]), reverse=True)
    return [
        {**row, "score": round(float(score), 4)}
        for score, row in ranked[:limit]
        if score > 0
    ]


def stats() -> dict[str, Any]:
    rows = list_listings()
    return {
        "count": len(rows),
        "cities": sorted({r["city"] for r in rows}),
    }
