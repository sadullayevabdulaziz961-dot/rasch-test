import json
import sqlite3
import pytest
from app import db


def setup_db(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB", str(tmp_path / "test.sqlite3"))
    db.init()


def test_only_one_active_test_at_a_time(tmp_path, monkeypatch):
    setup_db(tmp_path, monkeypatch)
    db.create_test("1234", "Birinchi")
    db.create_test("5678", "Ikkinchi")
    db.set_status("1234", "active")
    db.set_status("5678", "active")
    assert db.test("1234")["status"] == "closed"
    assert db.test("5678")["status"] == "active"


def test_test_code_must_be_four_digits(tmp_path, monkeypatch):
    setup_db(tmp_path, monkeypatch)
    with pytest.raises(ValueError):
        db.create_test("123", "Noto‘g‘ri kod")


def test_key_requires_existing_test(tmp_path, monkeypatch):
    setup_db(tmp_path, monkeypatch)
    with pytest.raises(ValueError):
        db.set_key("1234", {"1": "A"})


def test_submission_is_unique_per_candidate_and_test(tmp_path, monkeypatch):
    setup_db(tmp_path, monkeypatch)
    db.create_test("1234", "Sinov")
    db.register(101, "Test Ishtirokchi")
    result = {"test": 1, "written": 2, "final": 1.5, "correct": [1]}
    db.save_submission("1234", 101, {"1": "A"}, result)
    assert db.submitted("1234", 101)
    with pytest.raises(sqlite3.IntegrityError):
        db.save_submission("1234", 101, {"1": "B"}, result)
    assert len(db.ranking("1234")) == 1


def test_ranking_pdf_is_created_with_uzbek_name():
    from app.export import build_ranking_pdf
    pdf = build_ranking_pdf(
        [{"full_name": "Oʻzbekiston Gʻolibi", "result": {"final": "75"}}],
        "Biologiya sinov natijalari",
    )
    assert pdf.getvalue().startswith(b"%PDF")

def test_ranking_pdf_handles_cyrillic_candidate_names():
    from app.export import build_ranking_pdf
    pdf = build_ranking_pdf(
        [{"full_name": "Абдуллаев Ғолиб", "result": {"final": "68.5"}}],
        "Biologiya sinov natijalari",
    )
    assert pdf.getvalue().startswith(b"%PDF")
