from __future__ import annotations

from typing import Any
from typing_extensions import TypedDict


class SupportState(TypedDict, total=False):
    user_request: str
    supplied_customer_id: str | None
    supplied_email: str | None
    customer_id: str | None
    email: str | None
    intent: list[str]
    request_summary: str

    customer_profile: dict[str, Any]
    orders: list[dict[str, Any]]
    transactions: list[dict[str, Any]]
    tickets: list[dict[str, Any]]
    retrieved_policies: list[dict[str, Any]]

    findings: list[str]
    proposed_actions: list[dict[str, Any]]
    risk_level: str
    approval_required: bool
    approved: bool | None
    rejection_reason: str | None

    action_results: list[dict[str, Any]]
    final_summary: str
    trace: list[dict[str, Any]]
    metrics: dict[str, float | int]
    error: str | None
