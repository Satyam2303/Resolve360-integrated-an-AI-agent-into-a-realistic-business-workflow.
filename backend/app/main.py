from __future__ import annotations

import uuid
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from langgraph.types import Command

from .config import ALLOWED_ORIGINS, OPENAI_MODEL, USE_LLM, OPENAI_API_KEY
from .graph import graph
from .schemas import ApprovalRequest, CaseResponse, HealthResponse, StartCaseRequest

app = FastAPI(title="Resolve360 API", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _serialize_state(values: dict[str, Any]) -> dict[str, Any]:
    return values


def _approval_payload(result: dict[str, Any]) -> dict[str, Any] | None:
    interrupts = result.get("__interrupt__", ())
    if not interrupts:
        return None
    first = interrupts[0]
    return getattr(first, "value", first)


@app.get("/api/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(
        status="ok",
        llm_enabled=bool(USE_LLM and OPENAI_API_KEY),
        model=OPENAI_MODEL,
    )


@app.post("/api/cases", response_model=CaseResponse)
def start_case(payload: StartCaseRequest) -> CaseResponse:
    thread_id = str(uuid.uuid4())
    config = {"configurable": {"thread_id": thread_id}}
    initial_state = {
        "user_request": payload.request,
        "supplied_customer_id": payload.customer_id,
        "supplied_email": payload.email,
        "trace": [],
        "metrics": {
            "llm_calls": 0,
            "input_tokens": 0,
            "output_tokens": 0,
            "workflow_latency_ms": 0,
            "estimated_cost_usd": 0,
        },
        "approved": None,
        "action_results": [],
    }
    try:
        result = graph.invoke(initial_state, config=config)
        state = _serialize_state(graph.get_state(config).values)
        approval = _approval_payload(result)
        if approval:
            status = "awaiting_approval"
        elif state.get("error") in {"customer_not_found", "customer_identifier_required"}:
            status = "not_found"
        else:
            status = "completed"
        return CaseResponse(thread_id=thread_id, status=status, state=state, approval_request=approval)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Workflow failed: {exc}") from exc


@app.post("/api/cases/{thread_id}/approval", response_model=CaseResponse)
def approve_case(thread_id: str, payload: ApprovalRequest) -> CaseResponse:
    config = {"configurable": {"thread_id": thread_id}}
    snapshot = graph.get_state(config)
    if not snapshot.values:
        raise HTTPException(status_code=404, detail="Case thread not found or server was restarted")
    try:
        result = graph.invoke(
            Command(
                resume={
                    "approved": payload.approved,
                    "rejection_reason": payload.rejection_reason,
                }
            ),
            config=config,
        )
        state = _serialize_state(graph.get_state(config).values)
        approval = _approval_payload(result)
        return CaseResponse(
            thread_id=thread_id,
            status="awaiting_approval" if approval else "completed",
            state=state,
            approval_request=approval,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Could not resume workflow: {exc}") from exc


@app.get("/api/cases/{thread_id}", response_model=CaseResponse)
def get_case(thread_id: str) -> CaseResponse:
    config = {"configurable": {"thread_id": thread_id}}
    snapshot = graph.get_state(config)
    if not snapshot.values:
        raise HTTPException(status_code=404, detail="Case not found")
    state = _serialize_state(snapshot.values)
    status = "awaiting_approval" if snapshot.next else "completed"
    return CaseResponse(thread_id=thread_id, status=status, state=state)
