from __future__ import annotations

import csv
import json
import threading
import uuid
from datetime import date
from pathlib import Path
from typing import Any

from .config import DATA_DIR

_LOCK = threading.RLock()


class CsvRepository:
    def __init__(self, data_dir: Path = DATA_DIR):
        self.data_dir = data_dir
        self.customers_path = data_dir / "customers.csv"
        self.orders_path = data_dir / "orders.csv"
        self.billing_path = data_dir / "billing.csv"
        self.tickets_path = data_dir / "tickets.csv"
        self.policies_path = data_dir / "policies.json"

    @staticmethod
    def _read_csv(path: Path) -> list[dict[str, str]]:
        with path.open("r", newline="", encoding="utf-8") as handle:
            return list(csv.DictReader(handle))

    @staticmethod
    def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
        if not rows:
            raise ValueError(f"Cannot write empty table: {path.name}")
        with path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)

    def get_customer(self, customer_id: str) -> dict[str, Any] | None:
        target = customer_id.strip().upper()
        for row in self._read_csv(self.customers_path):
            if row["customer_id"].upper() == target:
                return row
        return None

    def find_customer_by_email(self, email: str) -> dict[str, Any] | None:
        target = email.strip().lower()
        for row in self._read_csv(self.customers_path):
            if row["email"].lower() == target:
                return row
        return None

    def get_orders(self, customer_id: str) -> list[dict[str, Any]]:
        rows = [r for r in self._read_csv(self.orders_path) if r["customer_id"] == customer_id]
        for row in rows:
            row["amount"] = float(row["amount"])
        return sorted(rows, key=lambda r: r.get("order_date", ""), reverse=True)

    def get_transactions(self, customer_id: str) -> list[dict[str, Any]]:
        rows = [r for r in self._read_csv(self.billing_path) if r["customer_id"] == customer_id]
        for row in rows:
            row["amount"] = float(row["amount"])
        return sorted(rows, key=lambda r: r.get("created_at", ""), reverse=True)

    def get_tickets(self, customer_id: str) -> list[dict[str, Any]]:
        rows = [r for r in self._read_csv(self.tickets_path) if r["customer_id"] == customer_id]
        return sorted(rows, key=lambda r: r.get("created_at", ""), reverse=True)

    def get_policies(self) -> list[dict[str, Any]]:
        return json.loads(self.policies_path.read_text(encoding="utf-8"))

    def issue_refund(self, transaction_id: str, amount: float) -> dict[str, Any]:
        with _LOCK:
            rows = self._read_csv(self.billing_path)
            source = next((r for r in rows if r["transaction_id"] == transaction_id), None)
            if not source:
                return {"success": False, "error": "transaction_not_found", "transaction_id": transaction_id}
            if source["type"] != "charge" or source["status"] != "completed":
                return {"success": False, "error": "transaction_not_refundable", "transaction_id": transaction_id}
            if round(float(source["amount"]), 2) != round(float(amount), 2):
                return {"success": False, "error": "amount_mismatch", "transaction_id": transaction_id}
            existing = next(
                (
                    r
                    for r in rows
                    if r["type"] == "refund"
                    and r["status"] == "completed"
                    and r.get("reference_transaction_id") == transaction_id
                ),
                None,
            )
            if existing:
                return {
                    "success": False,
                    "error": "duplicate_refund_blocked",
                    "refund_transaction_id": existing["transaction_id"],
                }
            refund_id = f"RF-{uuid.uuid4().hex[:8].upper()}"
            rows.append(
                {
                    "transaction_id": refund_id,
                    "customer_id": source["customer_id"],
                    "order_id": source["order_id"],
                    "amount": f"{amount:.2f}",
                    "type": "refund",
                    "status": "completed",
                    "created_at": date.today().isoformat(),
                    "reference_transaction_id": transaction_id,
                }
            )
            self._write_csv(self.billing_path, rows)
            return {
                "success": True,
                "action": "refund",
                "refund_transaction_id": refund_id,
                "source_transaction_id": transaction_id,
                "amount": round(amount, 2),
            }

    def create_replacement(self, order_id: str) -> dict[str, Any]:
        with _LOCK:
            rows = self._read_csv(self.orders_path)
            source = next((r for r in rows if r["order_id"] == order_id), None)
            if not source:
                return {"success": False, "error": "order_not_found", "order_id": order_id}
            existing = next((r for r in rows if r.get("replacement_for") == order_id), None)
            if existing:
                return {
                    "success": False,
                    "error": "duplicate_replacement_blocked",
                    "replacement_order_id": existing["order_id"],
                }
            replacement_id = f"RPL-{uuid.uuid4().hex[:8].upper()}"
            rows.append(
                {
                    "order_id": replacement_id,
                    "customer_id": source["customer_id"],
                    "product": source["product"],
                    "amount": "0.00",
                    "status": "replacement_created",
                    "delivery_status": "not_shipped",
                    "order_date": date.today().isoformat(),
                    "shipped_at": "",
                    "delivered_at": "",
                    "replacement_for": order_id,
                }
            )
            self._write_csv(self.orders_path, rows)
            return {
                "success": True,
                "action": "replacement",
                "replacement_order_id": replacement_id,
                "original_order_id": order_id,
            }

    def escalate_ticket(self, ticket_id: str) -> dict[str, Any]:
        with _LOCK:
            rows = self._read_csv(self.tickets_path)
            ticket = next((r for r in rows if r["ticket_id"] == ticket_id), None)
            if not ticket:
                return {"success": False, "error": "ticket_not_found", "ticket_id": ticket_id}
            if ticket["status"] == "escalated":
                return {"success": False, "error": "already_escalated", "ticket_id": ticket_id}
            ticket["status"] = "escalated"
            ticket["priority"] = "high"
            self._write_csv(self.tickets_path, rows)
            return {"success": True, "action": "escalate_ticket", "ticket_id": ticket_id}


repository = CsvRepository()
