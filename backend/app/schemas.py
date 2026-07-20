from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

IssueType = Literal[
    "missing_delivery",
    "duplicate_charge",
    "cancelled_order_charged",
    "unresolved_ticket",
    "delayed_delivery",
    "payment_failure",
    "refund_request",
    "unknown",
]


class RequestUnderstanding(BaseModel):
    customer_id: str | None = Field(default=None, description="Customer ID if explicitly present")
    email: str | None = Field(default=None, description="Customer email if explicitly present")
    issue_types: list[IssueType] = Field(default_factory=list)
    concise_summary: str


class StartCaseRequest(BaseModel):
    customer_id: str | None = None
    email: str | None = None
    request: str = Field(min_length=3, max_length=4000)


class ApprovalRequest(BaseModel):
    approved: bool
    rejection_reason: str | None = None


class CaseResponse(BaseModel):
    thread_id: str
    status: Literal["awaiting_approval", "completed", "not_found", "error"]
    state: dict[str, Any]
    approval_request: dict[str, Any] | None = None


class HealthResponse(BaseModel):
    status: str
    llm_enabled: bool
    model: str
