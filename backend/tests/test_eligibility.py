"""Unit tests for the deterministic EligibilityEngine."""

from pathlib import Path

from app.models.schemas import WorkerProfile
from app.services.eligibility_engine import EligibilityEngine

SCHEMES_PATH = Path(__file__).resolve().parents[2] / "data" / "schemes.json"


def test_eligible_artisan_matches_pm_vishwakarma():
    engine = EligibilityEngine(SCHEMES_PATH)
    profile = WorkerProfile(
        session_id="test-1",
        age=30,
        occupation="artisan",
        annual_income=120000,
        state="Maharashtra",
    )
    verdicts = engine.evaluate(profile)
    by_id = {v.scheme_id: v for v in verdicts}

    assert by_id["pm-vishwakarma"].status == "eligible"
    assert by_id["eshram"].status == "eligible"
    assert by_id["pm-sym"].status == "eligible"


def test_high_age_and_income_excludes_pm_sym():
    engine = EligibilityEngine(SCHEMES_PATH)
    profile = WorkerProfile(
        session_id="test-2",
        age=48,
        occupation="daily_wage",
        annual_income=240000,
    )
    verdicts = engine.evaluate(profile)
    by_id = {v.scheme_id: v for v in verdicts}

    assert by_id["pm-sym"].status == "not_eligible"
    assert any("age" in r.lower() or "income" in r.lower() for r in by_id["pm-sym"].reasons)


def test_missing_profile_fields_reported():
    engine = EligibilityEngine(SCHEMES_PATH)
    profile = WorkerProfile(session_id="test-3")
    missing = engine.get_missing_profile_fields(profile)
    assert set(missing) == {"age", "occupation", "annual_income", "state"}
