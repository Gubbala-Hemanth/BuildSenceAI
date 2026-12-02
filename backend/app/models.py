from datetime import datetime, timezone
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator


class ProjectCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    location: str = Field(default="Site A", min_length=2, max_length=120)
    budget_usd: float = Field(gt=0)
    owner_id: str = Field(default="demo-user", min_length=2)


class ProjectUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    location: str | None = Field(default=None, min_length=2, max_length=120)
    budget_usd: float | None = Field(default=None, gt=0)
    status: Literal["active", "on_hold", "completed"] | None = None


class ProjectRecord(BaseModel):
    id: str
    name: str
    location: str
    budget_usd: float
    owner_id: str
    status: Literal["active", "on_hold", "completed"] = "active"
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class MaterialLine(BaseModel):
    name: str = Field(min_length=2)
    quantity: float = Field(gt=0)
    unit: str = Field(default="units", min_length=1)

    @field_validator("unit", mode="before")
    @classmethod
    def default_unit(cls, v: object) -> str:
        return str(v).strip() if v else "units"
    estimated_unit_cost: float | None = Field(default=None, ge=0)


class ProcurementRequest(BaseModel):
    project_name: str = Field(min_length=2)
    project_id: str | None = None
    requested_by: str = Field(min_length=2)
    required_by: str | None = None
    budget: float | None = Field(default=None, ge=0)
    currency: str = "USD"
    materials: list[MaterialLine] = Field(min_length=1)
    source_text: str = Field(min_length=10)
    confidence: float = Field(default=0.0, ge=0, le=1)

    @field_validator("currency")
    @classmethod
    def upper_currency(cls, value: str) -> str:
        return value.upper()


class AnalyzeRequest(BaseModel):
    text: str = Field(min_length=1, max_length=100_000)
    user_id: str = Field(default="demo-user", min_length=2)
    project_id: str | None = None
    requested_model: str | None = None
    confirm_action: bool = False
    idempotency_key: str | None = None


class WorkflowRun(BaseModel):
    id: str
    status: Literal["completed", "needs_clarification", "needs_review", "rejected", "failed"]
    request: AnalyzeRequest
    extracted: dict[str, Any] | None = None
    verification: dict[str, Any] | None = None
    business_decision: dict[str, Any] | None = None
    selected_model: dict[str, Any] | None = None
    usage: dict[str, Any] = {}
    audit_events: list[dict[str, Any]] = []
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
