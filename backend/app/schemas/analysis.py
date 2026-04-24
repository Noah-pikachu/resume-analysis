from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field


class AnalysisOut(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)
    id: int
    candidate_id: int
    job_position_id: Optional[int] = None
    job_fit_percentage: Optional[float] = None
    job_fit_detail: dict[str, Any] = Field(default_factory=dict)
    salary_estimated_min: Optional[float] = None
    salary_estimated_max: Optional[float] = None
    salary_risk: Optional[str] = None
    salary_detail: dict[str, Any] = Field(default_factory=dict)
    job_count: Optional[int] = None
    avg_tenure_months: Optional[float] = None
    max_tenure_months: Optional[float] = None
    min_tenure_months: Optional[float] = None
    gap_months: Optional[float] = None
    stability_score: Optional[float] = None
    stability_detail: dict[str, Any] = Field(default_factory=dict)
    candidate_credit_score: Optional[float] = None
    credit_score_detail: dict[str, Any] = Field(default_factory=dict)
    loan_history: dict[str, Any] = Field(default_factory=dict)
    gambling_risk: dict[str, Any] = Field(default_factory=dict)
    kwsp_epf: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime


class AnalysisCompareRow(BaseModel):
    candidate_id: int
    full_name: str
    analysis: Optional[AnalysisOut] = None
