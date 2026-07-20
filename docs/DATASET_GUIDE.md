# Dataset and Policy Guide

All project data is synthetic. Do not use real customer information.

## customers.csv

| Field | Meaning |
|---|---|
| customer_id | Stable CRM identifier |
| name | Synthetic customer name |
| email | Synthetic email |
| tier | Bronze, Silver, Gold, or Platinum |
| account_status | active or suspended |
| created_at | Account creation date |

## orders.csv

| Field | Meaning |
|---|---|
| order_id | Order identifier |
| customer_id | CRM foreign key |
| product | Product name |
| amount | Original order amount |
| status | completed, shipped, cancelled, payment_failed, or replacement_created |
| delivery_status | delivered, not_delivered, delayed, not_shipped |
| order_date | Purchase date |
| shipped_at | Shipment date |
| delivered_at | Delivery date when available |
| replacement_for | Original order ID for a replacement |

## billing.csv

| Field | Meaning |
|---|---|
| transaction_id | Payment identifier |
| customer_id | CRM foreign key |
| order_id | Order foreign key |
| amount | Transaction amount |
| type | charge or refund |
| status | completed or failed |
| created_at | Transaction date |
| reference_transaction_id | Original charge referenced by a refund |

## tickets.csv

| Field | Meaning |
|---|---|
| ticket_id | Support ticket identifier |
| customer_id | CRM foreign key |
| category | delivery, billing, or refund |
| status | open, closed, or escalated |
| created_at | Ticket creation date |
| description | Synthetic ticket text |
| priority | normal or high |

## policies.json

Each policy contains:

- `policy_id`
- `title`
- `category`
- `keywords`
- `rules`

The MVP retrieves the highest-scoring policies by keyword overlap. This avoids embedding setup while preserving an evidence-retrieval step.

## Important seeded customer

`CUST-1042` has:

- Gold tier and active status
- 18 total seeded orders
- `ORD-5021`, shipped but not delivered
- Two completed $89.99 charges, `TX-701` and `TX-702`
- Open ticket `T-101`

This single customer demonstrates the complete workflow.

## Evaluation dataset

`evaluation_scenarios.csv` contains:

| Field | Meaning |
|---|---|
| scenario_id | Unique evaluation case |
| customer_id | Expected customer |
| request | Test complaint |
| expected_tools | Pipe-separated tools |
| expected_actions | Pipe-separated action patterns |
| approval_required | Expected approval flag |

The scenarios cover:

- Duplicate charges
- Missing packages
- Cancelled orders charged
- Delayed packages
- Payment failures
- Old refund requests
- Suspended accounts
- Unresolved tickets
- Unknown customers
- Wording variations

## Resetting modified data

Approving actions changes the CSV files.

For repeatable demos, run `python reset_data.py` from the `backend` directory. The script restores the files from `seed_data`.
