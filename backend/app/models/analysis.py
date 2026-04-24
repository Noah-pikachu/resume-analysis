import enum
from datetime import datetime
from typing import Any, Optional

from sqlalchemy import DateTime, Enum, ForeignKey, Integer, Numeric
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import JSON

from app.database import Base


class SalaryRisk(str, enum.Enum):
    OVERPAID = "overpaid"
    UNDERPAID = "underpaid"
    FAIR = "fair"


class Analysis(Base):
    __tablename__ = "analyses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    candidate_id: Mapped[int] = mapped_column(
        ForeignKey("candidates.id", ondelete="CASCADE"), index=True, nullable=False
    )
    job_position_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("job_positions.id", ondelete="CASCADE"), nullable=True, index=True
    )

    job_fit_percentage: Mapped[Optional[float]] = mapped_column(Numeric(5, 2), nullable=True)
    job_fit_detail: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)

    salary_estimated_min: Mapped[Optional[float]] = mapped_column(Numeric(12, 2), nullable=True)
    salary_estimated_max: Mapped[Optional[float]] = mapped_column(Numeric(12, 2), nullable=True)
    salary_risk: Mapped[Optional[SalaryRisk]] = mapped_column(
        Enum(SalaryRisk, values_callable=lambda x: [e.value for e in x]),
        nullable=True,
    )
    salary_detail: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)

    job_count: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    avg_tenure_months: Mapped[Optional[float]] = mapped_column(Numeric(10, 2), nullable=True)
    max_tenure_months: Mapped[Optional[float]] = mapped_column(Numeric(10, 2), nullable=True)
    min_tenure_months: Mapped[Optional[float]] = mapped_column(Numeric(10, 2), nullable=True)
    gap_months: Mapped[Optional[float]] = mapped_column(Numeric(10, 2), nullable=True)
    stability_score: Mapped[Optional[float]] = mapped_column(Numeric(5, 2), nullable=True)
    stability_detail: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)

    candidate_credit_score: Mapped[Optional[float]] = mapped_column(Numeric(5, 2), nullable=True)
    credit_score_detail: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)

    loan_history: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    gambling_risk: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    kwsp_epf: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    candidate = relationship("Candidate", back_populates="analyses")
    job_position = relationship("JobPosition", back_populates="analyses")
