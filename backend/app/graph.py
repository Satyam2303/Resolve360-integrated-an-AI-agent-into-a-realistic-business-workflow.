from __future__ import annotations

import time
from datetime import date
from typing import Literal

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt

from .config import APP_DATE, INPUT_COST_PER_1M, OUTPUT_COST_PER_1M
from .llm import summarize_with_llm, understand_request
from .rules import SENSITIVE_ACTIONS, detect_issues
from .state import SupportState
from .tools import (
    create_replacement_order,
    escalate_support_ticket,
    get_billing_transactions,
    get_customer_orders,
    get_customer_profile,
    get_support_tickets,
    issue_refund,
    search_support_policy,
)


def _trace(state: SupportState, step: str, status: str = "completed", detail: str = "") -> list[dict]:
    return [
        *state.get("trace", []),
        {"step": step, "status": status, "detail": detail, "timestamp": time.time()},
    ]


def _merge_usage(state: SupportState, usage: dict[str, int], elapsed_ms: float = 0) -> dict[str, float | int]:
    metrics = dict(state.get("metrics", {}))
    metrics["llm_calls"] = int(metrics.get("llm_calls", 0)) + int(usage.get("calls", 0))
    metrics["input_tokens"] = int(metrics.get("input_tokens", 0)) + int(usage.get("input_tokens", 0))
    metrics["output_tokens"] = int(metrics.get("output_tokens", 0)) + int(usage.get("output_tokens", 0))
    metrics["workflow_latency_ms"] = round(float(metrics.get("workflow_latency_ms", 0)) + elapsed_ms, 2)
    metrics["estimated_cost_usd"] = round(
        metrics["input_tokens"] / 1_000_000 * INPUT_COST_PER_1M
        + metrics["output_tokens"] / 1_000_000 * OUTPUT_COST_PER_1M,
        6,
    )
    return metrics


def understand_request_node(state: SupportState) -> dict:
    started = time.perf_counter()
    parsed, usage = understand_request(state["user_request"])
    customer_id = state.get("supplied_customer_id") or parsed.customer_id
    email = state.get("supplied_email") or parsed.email
    return {
        "customer_id": customer_id.upper() if customer_id else None,
        "email": email.lower() if email else None,
        "intent": parsed.issue_types,
        "request_summary": parsed.concise_summary,
        "trace": _trace(state, "understand_request", detail=", ".join(parsed.issue_types)),
        "metrics": _merge_usage(state, usage, (time.perf_counter() - started) * 1000),
    }


def resolve_customer_node(state: SupportState) -> dict:
    customer_id = state.get("customer_id")
    if customer_id:
        return {"trace": _trace(state, "resolve_customer", detail=f"Using {customer_id}")}
    email = state.get("email")
    if email:
        from .repository import repository

        profile = repository.find_customer_by_email(email)
        if profile:
            return {
                "customer_id": profile["customer_id"],
                "customer_profile": profile,
                "trace": _trace(state, "resolve_customer", detail=f"Resolved {email}"),
            }
    return {
        "error": "customer_identifier_required",
        "findings": ["Customer could not be identified. Provide a valid customer ID or email."],
        "proposed_actions": [],
        "approval_required": False,
        "risk_level": "low",
        "trace": _trace(state, "resolve_customer", status="failed", detail="No valid identifier"),
    }


def route_after_resolve(state: SupportState) -> Literal["fetch_crm", "summarize_case"]:
    return "summarize_case" if state.get("error") else "fetch_crm"


def fetch_crm_node(state: SupportState) -> dict:
    profile = state.get("customer_profile") or get_customer_profile.invoke({"customer_id": state["customer_id"]})
    if not profile:
        return {
            "error": "customer_not_found",
            "findings": [f"No CRM record was found for {state.get('customer_id')}."],
            "proposed_actions": [],
            "approval_required": False,
            "risk_level": "low",
            "trace": _trace(state, "fetch_crm", status="failed", detail="Customer not found"),
        }
    return {
        "customer_profile": profile,
        "trace": _trace(state, "fetch_crm", detail=f"{profile['tier']} tier, {profile['account_status']}")
    }


def route_after_crm(state: SupportState) -> Literal["fetch_orders", "summarize_case"]:
    return "summarize_case" if state.get("error") else "fetch_orders"


def fetch_orders_node(state: SupportState) -> dict:
    intents = set(state.get("intent", []))
    relevant = intents & {
        "missing_delivery", "delayed_delivery", "duplicate_charge", "cancelled_order_charged",
        "payment_failure", "refund_request", "unknown"
    }
    if not relevant:
        return {"orders": [], "trace": _trace(state, "fetch_orders", status="skipped", detail="Not required")}
    orders = get_customer_orders.invoke({"customer_id": state["customer_id"]})
    return {"orders": orders, "trace": _trace(state, "fetch_orders", detail=f"{len(orders)} orders")}


def fetch_billing_node(state: SupportState) -> dict:
    intents = set(state.get("intent", []))
    relevant = intents & {
        "duplicate_charge", "cancelled_order_charged", "payment_failure", "refund_request", "unknown"
    }
    if not relevant:
        return {"transactions": [], "trace": _trace(state, "fetch_billing", status="skipped", detail="Not required")}
    txs = get_billing_transactions.invoke({"customer_id": state["customer_id"]})
    return {"transactions": txs, "trace": _trace(state, "fetch_billing", detail=f"{len(txs)} transactions")}


def fetch_tickets_node(state: SupportState) -> dict:
    intents = set(state.get("intent", []))
    relevant = intents & {"unresolved_ticket", "missing_delivery", "delayed_delivery", "unknown"}
    if not relevant:
        return {"tickets": [], "trace": _trace(state, "fetch_tickets", status="skipped", detail="Not required")}
    tickets = get_support_tickets.invoke({"customer_id": state["customer_id"]})
    return {"tickets": tickets, "trace": _trace(state, "fetch_tickets", detail=f"{len(tickets)} tickets")}


def retrieve_policy_node(state: SupportState) -> dict:
    query = " ".join(state.get("intent", [])) + " " + state.get("user_request", "")
    policies = search_support_policy.invoke({"query": query})
    return {
        "retrieved_policies": policies,
        "trace": _trace(state, "retrieve_policy", detail=", ".join(p["policy_id"] for p in policies)),
    }


def diagnose_case_node(state: SupportState) -> dict:
    findings, actions, risk = detect_issues(
        state.get("customer_profile", {}),
        state.get("orders", []),
        state.get("transactions", []),
        state.get("tickets", []),
        state.get("intent", []),
        date.fromisoformat(APP_DATE),
    )
    return {
        "findings": findings or ["No policy-backed exception was confirmed from the available records."],
        "proposed_actions": actions,
        "risk_level": risk,
        "trace": _trace(state, "diagnose_case", detail=f"{len(findings)} findings"),
    }


def permission_check_node(state: SupportState) -> dict:
    sensitive = any(action.get("type") in SENSITIVE_ACTIONS for action in state.get("proposed_actions", []))
    return {
        "approval_required": sensitive,
        "trace": _trace(
            state,
            "permission_check",
            detail="Human approval required" if sensitive else "Read-only recommendation",
        ),
    }


def route_permission(state: SupportState) -> Literal["human_approval", "summarize_case"]:
    return "human_approval" if state.get("approval_required") else "summarize_case"


def human_approval_node(state: SupportState) -> dict:
    decision = interrupt(
        {
            "message": "Approve the proposed sensitive actions?",
            "risk_level": state.get("risk_level"),
            "actions": state.get("proposed_actions", []),
            "findings": state.get("findings", []),
        }
    )
    approved = bool(decision.get("approved"))
    return {
        "approved": approved,
        "rejection_reason": decision.get("rejection_reason"),
        "trace": _trace(
            state,
            "human_approval",
            status="approved" if approved else "rejected",
            detail=decision.get("rejection_reason") or "Decision recorded",
        ),
    }


def route_after_approval(state: SupportState) -> Literal["execute_actions", "summarize_case"]:
    return "execute_actions" if state.get("approved") else "summarize_case"


def execute_actions_node(state: SupportState) -> dict:
    if not state.get("approved"):
        return {
            "action_results": [],
            "trace": _trace(state, "execute_actions", status="blocked", detail="Approval missing"),
        }
    results: list[dict] = []
    for action in state.get("proposed_actions", []):
        action_type = action.get("type")
        if action_type == "refund":
            result = issue_refund.invoke(
                {"transaction_id": action["transaction_id"], "amount": action["amount"]}
            )
        elif action_type == "replacement":
            result = create_replacement_order.invoke({"order_id": action["order_id"]})
        elif action_type == "escalate_ticket":
            result = escalate_support_ticket.invoke({"ticket_id": action["ticket_id"]})
        else:
            result = {"success": True, "action": action_type, "executed": False, "read_only": True}
        results.append(result)
    return {
        "action_results": results,
        "trace": _trace(state, "execute_actions", detail=f"{len(results)} action results"),
    }


def summarize_case_node(state: SupportState) -> dict:
    started = time.perf_counter()
    summary, usage = summarize_with_llm(dict(state))
    return {
        "final_summary": summary,
        "trace": _trace(state, "summarize_case", detail="Case summary generated"),
        "metrics": _merge_usage(state, usage, (time.perf_counter() - started) * 1000),
    }


def build_graph():
    workflow = StateGraph(SupportState)
    workflow.add_node("understand_request", understand_request_node)
    workflow.add_node("resolve_customer", resolve_customer_node)
    workflow.add_node("fetch_crm", fetch_crm_node)
    workflow.add_node("fetch_orders", fetch_orders_node)
    workflow.add_node("fetch_billing", fetch_billing_node)
    workflow.add_node("fetch_tickets", fetch_tickets_node)
    workflow.add_node("retrieve_policy", retrieve_policy_node)
    workflow.add_node("diagnose_case", diagnose_case_node)
    workflow.add_node("permission_check", permission_check_node)
    workflow.add_node("human_approval", human_approval_node)
    workflow.add_node("execute_actions", execute_actions_node)
    workflow.add_node("summarize_case", summarize_case_node)

    workflow.add_edge(START, "understand_request")
    workflow.add_edge("understand_request", "resolve_customer")
    workflow.add_conditional_edges("resolve_customer", route_after_resolve)
    workflow.add_conditional_edges("fetch_crm", route_after_crm)
    workflow.add_edge("fetch_orders", "fetch_billing")
    workflow.add_edge("fetch_billing", "fetch_tickets")
    workflow.add_edge("fetch_tickets", "retrieve_policy")
    workflow.add_edge("retrieve_policy", "diagnose_case")
    workflow.add_edge("diagnose_case", "permission_check")
    workflow.add_conditional_edges("permission_check", route_permission)
    workflow.add_conditional_edges("human_approval", route_after_approval)
    workflow.add_edge("execute_actions", "summarize_case")
    workflow.add_edge("summarize_case", END)

    return workflow.compile(checkpointer=InMemorySaver())


graph = build_graph()
