"""Unit tests for the OpsBridge golden evaluation runner."""

import os
import tempfile

import pytest

_TEMP_DB = os.path.join(tempfile.gettempdir(), "opsbridge_eval_unit.db")
if os.path.exists(_TEMP_DB):
    os.remove(_TEMP_DB)
os.environ["DATABASE_URL"] = f"sqlite:///{_TEMP_DB}"
os.environ["LLM_PROVIDER"] = "demo"

from app.database import Base, SessionLocal, engine  # noqa: E402
from app.models import WorkflowRun  # noqa: E402
from app.seed import seed_database  # noqa: E402
from app.services.evaluator import _percentile, run_evaluation_suite  # noqa: E402


@pytest.fixture(scope="module")
def db_session():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_database(db)
        yield db
    finally:
        db.close()
        engine.dispose()
        if os.path.exists(_TEMP_DB):
            os.remove(_TEMP_DB)


def test_percentile_calculations():
    assert _percentile([], 0.95) == 0.0
    assert _percentile([12.345], 0.50) == 12.35
    assert _percentile([12.345], 0.95) == 12.35
    assert _percentile([50.0, 10.0, 30.0, 20.0, 40.0], 0.50) == 30.0
    assert _percentile([50.0, 10.0, 30.0, 20.0, 40.0], 0.95) == 50.0
    assert _percentile([50.0, 10.0, 30.0, 20.0, 40.0], 1.00) == 50.0


def test_run_evaluation_suite_does_not_persist_workflows(db_session):
    before_count = db_session.query(WorkflowRun).count()
    eval_run = run_evaluation_suite(db_session)
    after_count = db_session.query(WorkflowRun).count()

    assert after_count == before_count
    assert eval_run.total_cases == 36
    assert eval_run.pass_rate >= 90.0
    assert len(eval_run.results_json) == 36
