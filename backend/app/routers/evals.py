"""Automated evaluation suite endpoints."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import EvalRun
from app.schemas import EvalRunOut
from app.services.evaluator import run_evaluation_suite

router = APIRouter(prefix="/api/evals", tags=["evals"])


@router.get("", response_model=list[EvalRunOut])
def list_eval_runs(db: Session = Depends(get_db)) -> list[EvalRun]:
    return db.query(EvalRun).order_by(EvalRun.id.desc()).limit(15).all()


@router.post("/run", response_model=EvalRunOut)
def trigger_eval_run(db: Session = Depends(get_db)) -> EvalRun:
    return run_evaluation_suite(db)
