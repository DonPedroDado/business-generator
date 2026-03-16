"""TDD tests for dashboard/history_db.py — DASH-05 analysis history SQLite CRUD."""

import pytest
from pathlib import Path


def test_init_db_creates_table(tmp_path):
    """init_db() creates analysis_history table in a tmp path."""
    import sqlite3
    from business_generator.dashboard.history_db import init_db

    db_path = tmp_path / "test_history.db"
    init_db(db_path=db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name='analysis_history'"
    )
    assert cur.fetchone() is not None, "analysis_history table should exist"
    conn.close()


def test_save_analysis_returns_integer_id(tmp_path):
    """save_analysis() returns integer id."""
    from business_generator.dashboard.history_db import init_db, save_analysis

    db_path = tmp_path / "test_history.db"
    init_db(db_path=db_path)

    row_id = save_analysis(
        question="What is the market trend?",
        blend_ratio=0.7,
        result_dict={"narrative": "Some analysis"},
        db_path=db_path,
    )

    assert isinstance(row_id, int)
    assert row_id > 0


def test_list_analyses_returns_list_ordered_by_id_desc(tmp_path):
    """list_analyses() returns list ordered by id DESC, includes question/blend_ratio/created_at."""
    from business_generator.dashboard.history_db import init_db, save_analysis, list_analyses

    db_path = tmp_path / "test_history.db"
    init_db(db_path=db_path)

    save_analysis("First question", 0.3, {"narrative": "first"}, db_path=db_path)
    save_analysis("Second question", 0.7, {"narrative": "second"}, db_path=db_path)

    results = list_analyses(db_path=db_path)

    assert len(results) == 2
    # Ordered by id DESC — second item first
    assert results[0]["question"] == "Second question"
    assert results[1]["question"] == "First question"
    # Includes required fields
    assert "question" in results[0]
    assert "blend_ratio" in results[0]
    assert "created_at" in results[0]
    assert "id" in results[0]
    # Does NOT include result_json
    assert "result_json" not in results[0]


def test_get_analysis_returns_full_row_for_valid_id(tmp_path):
    """get_analysis() returns dict with result_json key for valid id."""
    from business_generator.dashboard.history_db import init_db, save_analysis, get_analysis

    db_path = tmp_path / "test_history.db"
    init_db(db_path=db_path)

    row_id = save_analysis(
        "Test question", 0.5, {"narrative": "test result"}, db_path=db_path
    )

    result = get_analysis(row_id, db_path=db_path)

    assert result is not None
    assert "result_json" in result
    assert result["question"] == "Test question"
    assert result["blend_ratio"] == 0.5


def test_get_analysis_returns_none_for_missing_id(tmp_path):
    """get_analysis() returns None for missing id."""
    from business_generator.dashboard.history_db import init_db, get_analysis

    db_path = tmp_path / "test_history.db"
    init_db(db_path=db_path)

    result = get_analysis(9999, db_path=db_path)

    assert result is None


def test_delete_analysis_removes_row(tmp_path):
    """delete_analysis() removes row; subsequent get_analysis() returns None."""
    from business_generator.dashboard.history_db import (
        init_db,
        save_analysis,
        get_analysis,
        delete_analysis,
    )

    db_path = tmp_path / "test_history.db"
    init_db(db_path=db_path)

    row_id = save_analysis("To delete", 0.6, {"narrative": "delete me"}, db_path=db_path)
    assert get_analysis(row_id, db_path=db_path) is not None

    delete_analysis(row_id, db_path=db_path)

    assert get_analysis(row_id, db_path=db_path) is None


def test_list_analyses_respects_limit(tmp_path):
    """list_analyses(limit=2) respects limit."""
    from business_generator.dashboard.history_db import init_db, save_analysis, list_analyses

    db_path = tmp_path / "test_history.db"
    init_db(db_path=db_path)

    for i in range(5):
        save_analysis(f"Question {i}", float(i) / 10, {"narrative": f"result {i}"}, db_path=db_path)

    results = list_analyses(limit=2, db_path=db_path)

    assert len(results) == 2
