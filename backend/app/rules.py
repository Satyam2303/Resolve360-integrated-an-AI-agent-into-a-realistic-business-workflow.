from __future__ import annotations

from collections import defaultdict
from datetime import date, datetime
from typing import Any

SENSITIVE_ACTIONS = {"refund", "replacement", "escalate_ticket"}


def parse_date(value: str | None) -> date | None:
    if not value:
        return None
    return datetime.strptime(value, "%Y-%m-%d").date()


def days_since(value: str | None, today: date) -> int | None:
    parsed = parse_date(value)
    return (today - parsed).days if parsed else None


def find_duplicate_charges(transactions: list[dict[str, Any]]) -> list[list[dict[str, Any]]]:
    grouped: dict[tuple[str, float], list[dict[str, Any]]] = defaultdict(list)
    for tx in transactions:
        if tx.get("type") == "charge" and tx.get("status") == "completed":
            key = (str(tx.get("order_id")), round(float(tx.get("amount", 0)), 2))
            grouped[key].append(tx)
    return [group for group in grouped.values() if len(group) > 1]


def has_completed_refund(transactions: list[dict[str, Any]], transaction_id: str) -> bool:
    return any(
        tx.get("type") == "refund"
        and tx.get("status") == "completed"
        and tx.get("reference_transaction_id") == transaction_id
        for tx in transactions
    )


def detect_issues(
    profile: dict[str, Any],
    orders: list[dict[str, Any]],
    transactions: list[dict[str, Any]],
    tickets: list[dict[str, Any]],
    requested_issues: list[str],
    today: date,
) -> tuple[list[str], list[dict[str, Any]], str]:
    findings: list[str] = []
    actions: list[dict[str, Any]] = []

    duplicates = find_duplicate_charges(transactions)
    for group in duplicates:
        # Keep the first charge as valid and refund each later duplicate.
        sorted_group = sorted(group, key=lambda tx: (tx.get("created_at", ""), tx.get("transaction_id", "")))
        for duplicate in sorted_group[1:]:
            if not has_completed_refund(transactions, duplicate["transaction_id"]):
                findings.append(
                    f"Duplicate completed charge {duplicate['transaction_id']} for order "
                    f"{duplicate['order_id']} in the amount of ${float(duplicate['amount']):.2f}."
                )
                actions.append(
                    {
                        "type": "refund",
                        "transaction_id": duplicate["transaction_id"],
                        "amount": round(float(duplicate["amount"]), 2),
                        "reason": "duplicate_charge",
                    }
                )

    completed_charges = {
        tx["order_id"]: tx
        for tx in transactions
        if tx.get("type") == "charge" and tx.get("status") == "completed"
    }
    for order in orders:
        if order.get("status") == "cancelled" and order.get("order_id") in completed_charges:
            charge = completed_charges[order["order_id"]]
            if not has_completed_refund(transactions, charge["transaction_id"]):
                findings.append(
                    f"Cancelled order {order['order_id']} still has completed charge {charge['transaction_id']}."
                )
                actions.append(
                    {
                        "type": "refund",
                        "transaction_id": charge["transaction_id"],
                        "amount": round(float(charge["amount"]), 2),
                        "reason": "cancelled_order_charged",
                    }
                )

    for order in orders:
        if order.get("delivery_status") == "not_delivered" and order.get("status") == "shipped":
            age = days_since(order.get("shipped_at"), today)
            findings.append(
                f"Order {order['order_id']} was shipped but has no delivery confirmation"
                + (f" after {age} days." if age is not None else ".")
            )
            replacement_exists = any(
                candidate.get("replacement_for") == order["order_id"] for candidate in orders
            )
            if replacement_exists:
                findings.append(f"A replacement already exists for order {order['order_id']}.")
            elif age is not None and age >= 5:
                actions.append(
                    {
                        "type": "replacement",
                        "order_id": order["order_id"],
                        "reason": "missing_delivery_threshold_met",
                    }
                )
            else:
                actions.append(
                    {
                        "type": "investigate_carrier",
                        "order_id": order["order_id"],
                        "reason": "missing_delivery_threshold_not_met",
                    }
                )
        elif order.get("delivery_status") == "delayed":
            findings.append(f"Order {order['order_id']} is delayed and has not reached replacement eligibility.")
            actions.append(
                {
                    "type": "investigate_carrier",
                    "order_id": order["order_id"],
                    "reason": "delivery_delay",
                }
            )
        elif order.get("status") == "payment_failed":
            findings.append(f"Order {order['order_id']} has payment_failed status and was not shipped.")
            actions.append(
                {
                    "type": "explain_payment_failure",
                    "order_id": order["order_id"],
                    "reason": "payment_failed",
                }
            )

    for ticket in tickets:
        if ticket.get("status") == "open":
            age = days_since(ticket.get("created_at"), today)
            if age is not None and age > 5:
                findings.append(f"Support ticket {ticket['ticket_id']} has remained open for {age} days.")
                actions.append(
                    {
                        "type": "escalate_ticket",
                        "ticket_id": ticket["ticket_id"],
                        "reason": "ticket_older_than_five_days",
                    }
                )

    if "refund_request" in requested_issues and not any(a["type"] == "refund" for a in actions):
        delivered = next((o for o in orders if o.get("delivered_at")), None)
        if delivered:
            age = days_since(delivered.get("delivered_at"), today)
            if age is not None and age > 30:
                findings.append(
                    f"Refund request is outside the 30-day window. Order {delivered['order_id']} was delivered {age} days ago."
                )
                actions.append(
                    {
                        "type": "manual_review",
                        "order_id": delivered["order_id"],
                        "reason": "outside_standard_refund_window",
                    }
                )

    if profile.get("account_status") == "suspended":
        findings.append("Customer account is suspended, so automated financial and fulfillment actions are blocked.")
        actions = [
            {
                "type": "manual_review",
                "reason": "suspended_account",
                "blocked_actions": actions,
            }
        ]
        risk = "high"
    elif any(action["type"] in SENSITIVE_ACTIONS for action in actions):
        risk = "medium"
    else:
        risk = "low"

    # Deduplicate actions without losing order.
    unique: list[dict[str, Any]] = []
    seen: set[tuple] = set()
    for action in actions:
        key = (
            action.get("type"),
            action.get("transaction_id"),
            action.get("order_id"),
            action.get("ticket_id"),
        )
        if key not in seen:
            seen.add(key)
            unique.append(action)
    return findings, unique, risk
