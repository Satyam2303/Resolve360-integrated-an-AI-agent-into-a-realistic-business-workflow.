from __future__ import annotations

import json
import re
from typing import Any

from langchain_openai import ChatOpenAI

from .config import OPENAI_API_KEY, OPENAI_MODEL, USE_LLM
from .schemas import RequestUnderstanding

CUSTOMER_ID_RE = re.compile(r"\bCUST-\d+\b", re.IGNORECASE)
EMAIL_RE = re.compile(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}")


def _detect_issue_types(text: str) -> list[str]:
    lowered = text.lower()
    issues: list[str] = []
    mappings = [
        ("duplicate_charge", ["charged twice", "double charge", "duplicate charge", "two charges", "billed two times"]),
        ("cancelled_order_charged", ["cancelled", "canceled", "charge is still", "still paid"]),
        ("missing_delivery", ["never arrived", "not delivered", "missing package", "package is missing", "did not arrive", "no delivery", "parcel did not show"]),
        ("delayed_delivery", ["delayed", "late shipment", "tracking is late"]),
        ("unresolved_ticket", ["no response", "nobody answered", "support has not replied", "old ticket", "last week"]),
        ("payment_failure", ["payment failed", "did not go through", "card payment"]),
        ("refund_request", ["refund", "return"]),
    ]
    for label, phrases in mappings:
        if any(phrase in lowered for phrase in phrases):
            issues.append(label)
    return issues or ["unknown"]


def deterministic_understanding(text: str) -> RequestUnderstanding:
    customer_match = CUSTOMER_ID_RE.search(text)
    email_match = EMAIL_RE.search(text)
    return RequestUnderstanding(
        customer_id=customer_match.group(0).upper() if customer_match else None,
        email=email_match.group(0).lower() if email_match else None,
        issue_types=_detect_issue_types(text),
        concise_summary=text.strip()[:240],
    )


def get_llm() -> ChatOpenAI | None:
    if not USE_LLM or not OPENAI_API_KEY:
        return None
    return ChatOpenAI(model=OPENAI_MODEL, temperature=0, max_retries=2)


def understand_request(text: str) -> tuple[RequestUnderstanding, dict[str, int]]:
    llm = get_llm()
    if llm is None:
        return deterministic_understanding(text), {"input_tokens": 0, "output_tokens": 0, "calls": 0}

    prompt = (
        "Extract only identifiers explicitly present and classify the support issues. "
        "Do not invent customer IDs, emails, order IDs, transaction IDs, or facts. "
        "Allowed issue types are missing_delivery, duplicate_charge, cancelled_order_charged, "
        "unresolved_ticket, delayed_delivery, payment_failure, refund_request, and unknown.\n\n"
        f"Customer message: {text}"
    )
    try:
        structured = llm.with_structured_output(RequestUnderstanding, method="json_schema", include_raw=True)
        result = structured.invoke(prompt)
        parsed = result["parsed"]
        raw = result.get("raw")
        usage = getattr(raw, "usage_metadata", None) or {}
        return parsed, {
            "input_tokens": int(usage.get("input_tokens", 0)),
            "output_tokens": int(usage.get("output_tokens", 0)),
            "calls": 1,
        }
    except Exception:
        return deterministic_understanding(text), {"input_tokens": 0, "output_tokens": 0, "calls": 0}


def summarize_with_llm(state: dict[str, Any]) -> tuple[str, dict[str, int]]:
    llm = get_llm()
    fallback = build_fallback_summary(state)
    if llm is None:
        return fallback, {"input_tokens": 0, "output_tokens": 0, "calls": 0}

    payload = {
        "customer": state.get("customer_profile", {}),
        "issue_types": state.get("intent", []),
        "findings": state.get("findings", []),
        "proposed_actions": state.get("proposed_actions", []),
        "approved": state.get("approved"),
        "action_results": state.get("action_results", []),
        "policies": [
            {"policy_id": p.get("policy_id"), "title": p.get("title")}
            for p in state.get("retrieved_policies", [])
        ],
    }
    prompt = (
        "Write a concise customer-support case summary for an internal representative. "
        "Use only the supplied evidence. Clearly distinguish findings, recommendation, approval status, "
        "and execution results. Never claim an action succeeded unless action_results says success=true. "
        "Use plain text with short sections.\n\n"
        + json.dumps(payload, indent=2)
    )
    try:
        response = llm.invoke(prompt)
        usage = response.usage_metadata or {}
        return response.text, {
            "input_tokens": int(usage.get("input_tokens", 0)),
            "output_tokens": int(usage.get("output_tokens", 0)),
            "calls": 1,
        }
    except Exception:
        return fallback, {"input_tokens": 0, "output_tokens": 0, "calls": 0}


def build_fallback_summary(state: dict[str, Any]) -> str:
    profile = state.get("customer_profile") or {}
    name = profile.get("name", "Unknown customer")
    findings = state.get("findings") or ["No confirmed issue was found."]
    actions = state.get("proposed_actions") or []
    results = state.get("action_results") or []
    lines = [f"Case for {name} ({state.get('customer_id') or 'unresolved ID'})", "", "Findings:"]
    lines.extend(f"- {item}" for item in findings)
    lines.append("")
    lines.append("Recommended actions:")
    lines.extend(f"- {action.get('type')}: {action.get('reason', '')}" for action in actions)
    if not actions:
        lines.append("- No system-changing action recommended.")
    lines.append("")
    if state.get("approval_required"):
        lines.append(f"Approval decision: {'approved' if state.get('approved') else 'not approved'}")
    else:
        lines.append("Approval decision: not required")
    if results:
        lines.append("Execution results:")
        lines.extend(f"- {result}" for result in results)
    return "\n".join(lines)
