#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Import Guangdong official admission group data into gaokao-data-service.

Source expected:
  data_query/db/guangdong_gaokao_admissions_2023_2025_cleaned.sqlite3

This importer does two things:
1. Stores official rows in official_admission_group for provenance/cross-checking.
2. Upserts Guangdong physics admission rows into major_group_score, filling
   official score/rank and plan fields where available.
"""

from __future__ import annotations

import argparse
import json
import os
import sqlite3
import sys
from pathlib import Path
from typing import Any


SERVICE_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SERVICE_DIR))

from db.db_conn import DBConn  # noqa: E402


def clean_text(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip()


def clean_int(value: Any) -> int | None:
    text = clean_text(value)
    if not text:
        return None
    try:
        return int(float(text))
    except ValueError:
        return None


def normalize_group_code(group_code: Any) -> str:
    text = clean_text(group_code)
    if not text:
        return "专业组待确认"
    return text if text.startswith("专业组") else f"专业组{text}"


def normalize_curriculum(subject_category: str) -> str:
    if "物理" in subject_category:
        return "3+1+2物理"
    if "历史" in subject_category:
        return "3+1+2历史"
    return subject_category or "待确认 [无来源]"


def default_subject_requirement(subject_category: str) -> str:
    if "物理" in subject_category:
        return "首选物理，再选科目待确认 [无来源]"
    if "历史" in subject_category:
        return "首选历史，再选科目待确认 [无来源]"
    return "选科要求待确认 [无来源]"


def load_source_map(config_path: str | None) -> dict[int, dict[str, str]]:
    if not config_path:
        return {}
    path = Path(config_path)
    if not path.exists():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    result: dict[int, dict[str, str]] = {}
    for year, source in data.get("official_sources", {}).items():
        result[int(year)] = {
            "source_title": clean_text(source.get("title")),
            "source_name": clean_text(source.get("publisher")) or "广东省教育考试院",
            "source_url": clean_text(source.get("file_url")) or clean_text(source.get("landing_url")),
            "landing_url": clean_text(source.get("landing_url")),
        }
    return result


def ensure_official_table(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS official_admission_group (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            province TEXT NOT NULL,
            year TEXT NOT NULL,
            curriculum TEXT NOT NULL,
            batchName TEXT,
            plan_category TEXT,
            subject_category TEXT,
            school_code TEXT,
            legalName TEXT NOT NULL,
            majorGroup TEXT NOT NULL,
            groupName TEXT,
            minScore TEXT,
            minScoreOrder TEXT,
            planEnrollNum TEXT,
            submittedCount TEXT,
            source TEXT DEFAULT 'gd_exam_authority',
            source_name TEXT,
            source_url TEXT,
            landing_url TEXT,
            confidence TEXT DEFAULT 'official',
            imported_at TEXT DEFAULT (datetime('now')),
            UNIQUE(province, year, school_code, majorGroup, curriculum, batchName, plan_category)
        )
        """
    )
    conn.execute(
        """
        CREATE INDEX IF NOT EXISTS idx_oag_lookup
        ON official_admission_group(province, year, legalName, majorGroup, curriculum)
        """
    )
    conn.commit()


def append_note(existing: str | None, note: str) -> str:
    existing = clean_text(existing)
    if not existing:
        return note
    if note in existing:
        return existing
    return f"{existing}；{note}"


def plan_change(current: int | None, previous: int | None) -> str:
    if current is None or previous is None or previous <= 0:
        return ""
    return str(round((current - previous) / previous * 100, 2))


def fetch_source_rows(source_db: str, only_physics: bool) -> list[sqlite3.Row]:
    src = sqlite3.connect(source_db)
    src.row_factory = sqlite3.Row
    try:
        where = "WHERE subject_category LIKE '%物理%'" if only_physics else ""
        return src.execute(
            f"""
            SELECT *
            FROM admission_groups
            {where}
            ORDER BY year, school_code, group_code
            """
        ).fetchall()
    finally:
        src.close()


def build_prev_plan_map(rows: list[sqlite3.Row]) -> dict[tuple[int, str, str, str], int]:
    result: dict[tuple[int, str, str, str], int] = {}
    for row in rows:
        year = clean_int(row["year"])
        plan = clean_int(row["admission_plan_count"])
        if year is None or plan is None:
            continue
        key = (
            year,
            clean_text(row["school_code"]),
            clean_text(row["group_code"]),
            clean_text(row["subject_category"]),
        )
        result[key] = plan
    return result


def upsert_official_row(
    conn: sqlite3.Connection,
    row: sqlite3.Row,
    source_map: dict[int, dict[str, str]],
) -> None:
    year = int(row["year"])
    subject_category = clean_text(row["subject_category"])
    source = source_map.get(year, {})
    curriculum = normalize_curriculum(subject_category)
    major_group = normalize_group_code(row["group_code"])
    group_name = clean_text(row["group_name"]) or f"第{clean_text(row['group_code'])}组"

    conn.execute(
        """
        INSERT OR REPLACE INTO official_admission_group (
            province, year, curriculum, batchName, plan_category, subject_category,
            school_code, legalName, majorGroup, groupName, minScore, minScoreOrder,
            planEnrollNum, submittedCount, source, source_name, source_url,
            landing_url, confidence
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'gd_exam_authority', ?, ?, ?, 'official')
        """,
        (
            "广东",
            str(year),
            curriculum,
            clean_text(row["batch"]),
            clean_text(row["plan_category"]),
            subject_category,
            clean_text(row["school_code"]),
            clean_text(row["school_name"]),
            major_group,
            group_name,
            clean_text(row["score"]),
            clean_text(row["min_rank"]),
            clean_text(row["admission_plan_count"]),
            clean_text(row["submitted_count"]),
            source.get("source_name") or "广东省教育考试院",
            source.get("source_url") or "",
            source.get("landing_url") or "",
        ),
    )


def upsert_major_group_score(
    conn: sqlite3.Connection,
    row: sqlite3.Row,
    source_map: dict[int, dict[str, str]],
    prev_map: dict[tuple[int, str, str, str], int],
) -> tuple[str, bool]:
    year = int(row["year"])
    subject_category = clean_text(row["subject_category"])
    curriculum = normalize_curriculum(subject_category)
    legal_name = clean_text(row["school_name"])
    major_group = normalize_group_code(row["group_code"])
    group_name = f"{legal_name}-{major_group}组"
    score = clean_text(row["score"])
    min_rank = clean_text(row["min_rank"])
    current_plan = clean_int(row["admission_plan_count"])
    submitted_count = clean_text(row["submitted_count"])
    source = source_map.get(year, {})
    prev_plan = prev_map.get(
        (
            year - 1,
            clean_text(row["school_code"]),
            clean_text(row["group_code"]),
            subject_category,
        )
    )
    change = plan_change(current_plan, prev_plan)
    source_url = source.get("source_url") or ""
    official_note = "官方投档表导入"
    if submitted_count:
        official_note += f"；投档人数:{submitted_count}"
    if current_plan is None:
        official_note += "；招生计划待确认 [无来源]"
    if "待确认" in default_subject_requirement(subject_category):
        official_note += "；再选科目要求需以招生专业目录核验"

    existing = conn.execute(
        """
        SELECT subjectRequirement, notes, college_tier
        FROM major_group_score
        WHERE legalName=? AND majorGroup=? AND province='广东' AND year=?
        """,
        (legal_name, major_group, str(year)),
    ).fetchone()

    if existing:
        subject_requirement = clean_text(existing["subjectRequirement"]) or default_subject_requirement(subject_category)
        notes = append_note(existing["notes"], official_note)
        conn.execute(
            """
            UPDATE major_group_score
            SET groupName=?,
                curriculum=?,
                batchName=?,
                subjectRequirement=?,
                minScore=?,
                minScoreOrder=?,
                planEnrollNum=?,
                prevYearPlanNum=?,
                planChangePercent=?,
                source='gd_exam_authority',
                source_url=?,
                confidence='official',
                notes=?,
                updated_at=datetime('now')
            WHERE legalName=? AND majorGroup=? AND province='广东' AND year=?
            """,
            (
                group_name,
                curriculum,
                clean_text(row["batch"]) or "本科批",
                subject_requirement,
                score,
                min_rank,
                str(current_plan) if current_plan is not None else "",
                str(prev_plan) if prev_plan is not None else "",
                change,
                source_url,
                notes,
                legal_name,
                major_group,
                str(year),
            ),
        )
        return "updated", bool(change)

    conn.execute(
        """
        INSERT INTO major_group_score (
            legalName, college_tier, majorGroup, groupName, province, year,
            curriculum, batchName, subjectRequirement, minScore, minScoreOrder,
            avgScore, majorCount, planEnrollNum, prevYearPlanNum,
            planChangePercent, source, source_url, confidence, notes
        ) VALUES (?, ?, ?, ?, '广东', ?, ?, ?, ?, ?, ?, '', 0, ?, ?, ?, 'gd_exam_authority', ?, 'official', ?)
        """,
        (
            legal_name,
            "待确认 [无来源]",
            major_group,
            group_name,
            str(year),
            curriculum,
            clean_text(row["batch"]) or "本科批",
            default_subject_requirement(subject_category),
            score,
            min_rank,
            str(current_plan) if current_plan is not None else "",
            str(prev_plan) if prev_plan is not None else "",
            change,
            source_url,
            official_note,
        ),
    )
    return "inserted", bool(change)


def import_official(args: argparse.Namespace) -> None:
    rows = fetch_source_rows(args.source_db, args.only_physics)
    source_map = load_source_map(args.source_config)
    prev_map = build_prev_plan_map(rows)

    target = DBConn(args.target_db)
    conn = target.conn
    conn.row_factory = sqlite3.Row
    ensure_official_table(conn)

    inserted = updated = plan_changes = official_rows = 0
    try:
        for row in rows:
            upsert_official_row(conn, row, source_map)
            official_rows += 1
            action, has_change = upsert_major_group_score(conn, row, source_map, prev_map)
            if action == "inserted":
                inserted += 1
            else:
                updated += 1
            if has_change:
                plan_changes += 1
        conn.execute(
            """
            INSERT INTO data_source_log (
                domain, table_name, source_type, source_url, record_count,
                status, started_at, finished_at
            ) VALUES (?, ?, ?, ?, ?, 'success', datetime('now'), datetime('now'))
            """,
            (
                "gaokao",
                "official_admission_group,major_group_score",
                "official_import",
                args.source_db,
                official_rows,
            ),
        )
        conn.commit()
    finally:
        target.close()

    print("导入完成")
    print(f"  official_admission_group: {official_rows} rows")
    print(f"  major_group_score inserted: {inserted}")
    print(f"  major_group_score updated: {updated}")
    print(f"  planChangePercent filled: {plan_changes}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Import Guangdong official admission data.")
    parser.add_argument("--source-db", required=True, help="Path to guangdong official cleaned sqlite3")
    parser.add_argument("--source-config", help="Path to data_query/configs/provinces/guangdong.json")
    parser.add_argument("--target-db", default=None, help="Target gaokao-data-service sqlite path")
    parser.add_argument("--only-physics", action="store_true", default=True, help="Import physics rows only")
    args = parser.parse_args()
    import_official(args)


if __name__ == "__main__":
    main()
