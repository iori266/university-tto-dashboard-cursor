"""FastAPI backend for TTO dashboard."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any, Optional

from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scraper.db import connect, ensure_db  # noqa: E402

ensure_db()

app = FastAPI(title="高校 TTO Dashboard API", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

CATEGORY_LABELS = {
    "news": "新闻动态",
    "notice": "通知公告",
    "achievement": "成果发布",
    "patent": "专利信息",
    "case": "转化案例",
}


@app.get("/api/health")
def health():
    with connect() as conn:
        total = conn.execute("SELECT COUNT(*) FROM records").fetchone()[0]
    return {"status": "ok", "total_records": total}


@app.get("/api/stats/overview")
def overview():
    with connect() as conn:
        total = conn.execute("SELECT COUNT(*) FROM records").fetchone()[0]
        by_uni = [
            dict(r)
            for r in conn.execute(
                """
                SELECT university_id, university_name, region, COUNT(*) AS count
                FROM records GROUP BY university_id ORDER BY count DESC
                """
            ).fetchall()
        ]
        by_cat = [
            {
                "category": r["category"],
                "label": CATEGORY_LABELS.get(r["category"], r["category"]),
                "count": r["count"],
            }
            for r in conn.execute(
                """
                SELECT category, COUNT(*) AS count
                FROM records GROUP BY category ORDER BY count DESC
                """
            ).fetchall()
        ]
        by_region = [
            dict(r)
            for r in conn.execute(
                """
                SELECT region, COUNT(*) AS count
                FROM records WHERE region IS NOT NULL
                GROUP BY region ORDER BY count DESC
                """
            ).fetchall()
        ]
    return {
        "total": total,
        "universities": len(by_uni),
        "by_university": by_uni,
        "by_category": by_cat,
        "by_region": by_region,
        "category_labels": CATEGORY_LABELS,
    }


@app.get("/api/records")
def list_records(
    university_id: Optional[str] = None,
    category: Optional[str] = None,
    region: Optional[str] = None,
    q: Optional[str] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
):
    clauses: list[str] = []
    params: list[Any] = []

    if university_id:
        clauses.append("university_id = ?")
        params.append(university_id)
    if category:
        clauses.append("category = ?")
        params.append(category)
    if region:
        clauses.append("region = ?")
        params.append(region)
    if q:
        clauses.append("title LIKE ?")
        params.append(f"%{q}%")

    where = ("WHERE " + " AND ".join(clauses)) if clauses else ""
    offset = (page - 1) * page_size

    with connect() as conn:
        total = conn.execute(
            f"SELECT COUNT(*) FROM records {where}", params
        ).fetchone()[0]
        rows = conn.execute(
            f"""
            SELECT id, university_id, university_name, region, category,
                   feed_label, title, url, published_at, summary, scraped_at
            FROM records {where}
            ORDER BY published_at DESC NULLS LAST, id DESC
            LIMIT ? OFFSET ?
            """,
            [*params, page_size, offset],
        ).fetchall()

    items = []
    for r in rows:
        d = dict(r)
        d["category_label"] = CATEGORY_LABELS.get(d["category"], d["category"])
        items.append(d)

    return {
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size,
        "pages": (total + page_size - 1) // page_size if total else 0,
    }


@app.get("/api/universities")
def list_universities():
    with connect() as conn:
        rows = conn.execute(
            """
            SELECT university_id AS id, university_name AS name, region,
                   COUNT(*) AS record_count
            FROM records
            GROUP BY university_id
            ORDER BY university_name
            """
        ).fetchall()
    return {"items": [dict(r) for r in rows]}
