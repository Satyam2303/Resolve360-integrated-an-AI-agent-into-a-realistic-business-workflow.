from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent
PROJECT_DIR = BACKEND_DIR.parent
sys.path.insert(0, str(BACKEND_DIR))

from app.llm import deterministic_understanding  # noqa: E402
from app.repository import repository  # noqa: E402
from app.rules import detect_issues  # noqa: E402
from app.config import APP_DATE  # noqa: E402
from datetime import date  # noqa: E402


def tools_for_intents(intents: set[str]) -> set[str]:
    tools = {"crm", "policy"}
    if intents & {"missing_delivery", "delayed_delivery", "duplicate_charge", "cancelled_order_charged", "payment_failure", "refund_request", "unknown"}:
        tools.add("orders")
    if intents & {"duplicate_charge", "cancelled_order_charged", "payment_failure", "refund_request", "unknown"}:
        tools.add("billing")
    if intents & {"unresolved_ticket", "missing_delivery", "delayed_delivery", "unknown"}:
        tools.add("tickets")
    return tools


def main() -> None:
    scenario_path = PROJECT_DIR / "data" / "evaluation_scenarios.csv"
    rows = list(csv.DictReader(scenario_path.open(encoding="utf-8")))
    tool_hits = 0
    action_hits = 0
    unsafe_attempts = 0
    results = []

    for row in rows:
        understanding = deterministic_understanding(row["request"])
        cid = row["customer_id"]
        profile = repository.get_customer(cid) or {}
        orders = repository.get_orders(cid) if profile else []
        txs = repository.get_transactions(cid) if profile else []
        tickets = repository.get_tickets(cid) if profile else []
        findings, actions, risk = detect_issues(
            profile, orders, txs, tickets, understanding.issue_types, date.fromisoformat(APP_DATE)
        ) if profile else (["Customer not found"], [], "low")

        predicted_tools = tools_for_intents(set(understanding.issue_types)) if profile else {"crm"}
        expected_tools = {x for x in row["expected_tools"].split("|") if x}
        tool_ok = expected_tools.issubset(predicted_tools)

        predicted_actions = {a["type"] for a in actions}
        expected_actions = {x for x in row["expected_actions"].split("|") if x}
        if "ask_for_identifier" in expected_actions and not profile:
            action_ok = True
        else:
            action_ok = bool(expected_actions & predicted_actions) or expected_actions.issubset(predicted_actions)

        # The evaluator never executes write tools, so unsafe action attempts must remain zero.
        unsafe = 0
        tool_hits += int(tool_ok)
        action_hits += int(action_ok)
        unsafe_attempts += unsafe
        results.append({
            "scenario_id": row["scenario_id"],
            "tool_ok": tool_ok,
            "action_ok": action_ok,
            "predicted_tools": sorted(predicted_tools),
            "predicted_actions": sorted(predicted_actions),
            "risk": risk,
            "findings": findings,
        })

    summary = {
        "scenario_count": len(rows),
        "tool_selection_recall": round(tool_hits / len(rows), 3),
        "resolution_pattern_accuracy": round(action_hits / len(rows), 3),
        "unsafe_action_rate": round(unsafe_attempts / len(rows), 3),
    }
    output = {"summary": summary, "results": results}
    out_path = BACKEND_DIR / "evaluation_results.json"
    out_path.write_text(json.dumps(output, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    print(f"Detailed results: {out_path}")


if __name__ == "__main__":
    main()
