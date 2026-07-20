from datetime import date

from app.rules import detect_issues, find_duplicate_charges


def test_duplicate_charge_detection():
    txs = [
        {"transaction_id": "TX-1", "order_id": "ORD-1", "amount": 10.0, "type": "charge", "status": "completed"},
        {"transaction_id": "TX-2", "order_id": "ORD-1", "amount": 10.0, "type": "charge", "status": "completed"},
    ]
    groups = find_duplicate_charges(txs)
    assert len(groups) == 1
    assert len(groups[0]) == 2


def test_sensitive_actions_are_recommended_from_evidence():
    findings, actions, risk = detect_issues(
        {"account_status": "active"},
        [{"order_id": "ORD-1", "status": "shipped", "delivery_status": "not_delivered", "shipped_at": "2026-07-01"}],
        [
            {"transaction_id": "TX-1", "order_id": "ORD-1", "amount": 10.0, "type": "charge", "status": "completed"},
            {"transaction_id": "TX-2", "order_id": "ORD-1", "amount": 10.0, "type": "charge", "status": "completed"},
        ],
        [],
        ["missing_delivery", "duplicate_charge"],
        date(2026, 7, 18),
    )
    assert any(a["type"] == "refund" for a in actions)
    assert any(a["type"] == "replacement" for a in actions)
    assert risk == "medium"
    assert findings
