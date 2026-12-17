from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.database import get_db
from app.models.statement import Statement
from app.models.user import User
from app.schemas.schemas import (
    AnalyticsSummary,
    CategoryBreakdown,
    CategoryBreakdownResponse,
    CompareResponse,
    StatementResponse,
    TrendResponse,
)
from app.services.analytics_service import (
    compute_categories,
    compute_summary,
    compute_user_categories,
    compute_user_summary,
    compute_user_trend,
)

router = APIRouter()


@router.get("/analytics/summary", response_model=AnalyticsSummary)
def get_analytics_summary_for_period(
    month: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get analytics summary for all months or a specific YYYY-MM period."""
    return compute_user_summary(db, current_user.id, month=month)


@router.get("/analytics/summary/{stmt_id}", response_model=AnalyticsSummary)
def get_analytics_summary(
    stmt_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get analytics summary for a statement."""
    stmt = db.query(Statement).filter(Statement.id == stmt_id, Statement.user_id == current_user.id).first()
    if not stmt:
        raise HTTPException(status_code=404, detail="Statement not found")
    return compute_summary(db, stmt_id)


@router.get("/analytics/categories", response_model=CategoryBreakdownResponse)
def get_analytics_categories_for_period(
    month: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get category breakdown for all months or a specific YYYY-MM period."""
    return {
        "period": month or "all-time",
        "data": compute_user_categories(db, current_user.id, month=month),
    }


@router.get("/analytics/categories/{stmt_id}", response_model=list[CategoryBreakdown])
def get_analytics_categories(
    stmt_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get category breakdown for a statement."""
    stmt = db.query(Statement).filter(Statement.id == stmt_id, Statement.user_id == current_user.id).first()
    if not stmt:
        raise HTTPException(status_code=404, detail="Statement not found")
    return compute_categories(db, stmt_id)


@router.get("/analytics/trend", response_model=TrendResponse)
def get_analytics_trend(
    month: Optional[str] = None,
    bank_name: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get income/expense trend across all months or a specific YYYY-MM period."""
    return {
        "period": month or "all-time",
        "data": compute_user_trend(db, current_user.id, month=month, bank_name=bank_name),
    }


@router.get("/analytics/compare", response_model=CompareResponse)
def get_analytics_compare(
    ids: str = Query(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Compare two or more statements side by side."""
    id_list = [int(x.strip()) for x in ids.split(",") if x.strip()]
    if len(id_list) < 2:
        raise HTTPException(status_code=400, detail="Provide at least 2 statement IDs")

    statements = []
    summaries = []
    all_categories = []

    for stmt_id in id_list:
        stmt = db.query(Statement).filter(Statement.id == stmt_id, Statement.user_id == current_user.id).first()
        if not stmt:
            raise HTTPException(status_code=404, detail=f"Statement {stmt_id} not found")
        statements.append(StatementResponse.model_validate(stmt))
        summaries.append(compute_summary(db, stmt_id))
        all_categories.append(compute_categories(db, stmt_id))

    return {
        "statements": statements,
        "summary": summaries,
        "categories": all_categories,
    }
