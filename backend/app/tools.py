from __future__ import annotations

from langchain_core.tools import tool

from .repository import repository


@tool
def get_customer_profile(customer_id: str) -> dict:
    """Return CRM information for one customer ID."""
    return repository.get_customer(customer_id) or {}


@tool
def get_customer_orders(customer_id: str) -> list[dict]:
    """Return current and historical orders for one customer."""
    return repository.get_orders(customer_id)


@tool
def get_billing_transactions(customer_id: str) -> list[dict]:
    """Return charges, refunds, and payment activity for one customer."""
    return repository.get_transactions(customer_id)


@tool
def get_support_tickets(customer_id: str) -> list[dict]:
    """Return current and previous support tickets for one customer."""
    return repository.get_tickets(customer_id)


@tool
def search_support_policy(query: str) -> list[dict]:
    """Retrieve relevant support, delivery, refund, and approval policies."""
    terms = {term.lower() for term in query.replace(",", " ").split() if len(term) > 2}
    ranked: list[tuple[int, dict]] = []
    for policy in repository.get_policies():
        searchable = " ".join(
            [policy["title"], policy["category"], *policy.get("keywords", []), *policy.get("rules", [])]
        ).lower()
        score = sum(1 for term in terms if term in searchable)
        if score:
            ranked.append((score, policy))
    ranked.sort(key=lambda item: item[0], reverse=True)
    if not ranked:
        return repository.get_policies()[:3]
    return [policy for _, policy in ranked[:4]]


@tool
def issue_refund(transaction_id: str, amount: float) -> dict:
    """Issue a simulated refund. Call only after explicit human approval."""
    return repository.issue_refund(transaction_id, amount)


@tool
def create_replacement_order(order_id: str) -> dict:
    """Create a simulated replacement shipment. Call only after explicit human approval."""
    return repository.create_replacement(order_id)


@tool
def escalate_support_ticket(ticket_id: str) -> dict:
    """Escalate an existing support ticket. Call only after explicit human approval."""
    return repository.escalate_ticket(ticket_id)
