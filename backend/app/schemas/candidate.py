import enum
from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


class CandidateListItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    full_name: str
    position: Optional[str] = None
    ic: Optional[str] = None
    email: Optional[str]
    status: str
    created_at: datetime

    @field_validator("status", mode="before")
    @classmethod
    def _status_as_str(cls, v: object) -> str:
        if isinstance(v, enum.Enum):
            return str(v.value)
        return str(v) if v is not None else ""


class CandidateDetail(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    user_id: int
    full_name: str
    position: Optional[str] = None
    ic: Optional[str] = None
    email: Optional[str]
    phone: Optional[str]
    raw_file_path: str
    raw_text: str = ""
    structured_data: dict[str, Any] = Field(default_factory=dict)
    status: str
    created_at: datetime
    updated_at: datetime

    @field_validator("status", mode="before")
    @classmethod
    def _status_detail_str(cls, v: object) -> str:
        if isinstance(v, enum.Enum):
            return str(v.value)
        return str(v) if v is not None else ""
