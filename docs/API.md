# API Reference

Base URL:

```text
http://localhost:8000
```

## Health

```http
GET /api/health
```

Example response:

```json
{
  "status": "ok",
  "llm_enabled": true,
  "model": "gpt-5-mini"
}
```

## Start case

```http
POST /api/cases
Content-Type: application/json
```

Request:

```json
{
  "customer_id": "CUST-1042",
  "email": null,
  "request": "My order never arrived, but I was charged twice."
}
```

Possible statuses:

- `awaiting_approval`
- `completed`
- `not_found`
- `error`

Example paused response:

```json
{
  "thread_id": "uuid",
  "status": "awaiting_approval",
  "state": {
    "customer_id": "CUST-1042",
    "risk_level": "medium",
    "approval_required": true,
    "proposed_actions": [
      {
        "type": "refund",
        "transaction_id": "TX-702",
        "amount": 89.99,
        "reason": "duplicate_charge"
      }
    ]
  },
  "approval_request": {
    "message": "Approve the proposed sensitive actions?",
    "risk_level": "medium",
    "actions": []
  }
}
```

## Approve or reject

```http
POST /api/cases/{thread_id}/approval
Content-Type: application/json
```

Approve:

```json
{
  "approved": true,
  "rejection_reason": null
}
```

Reject:

```json
{
  "approved": false,
  "rejection_reason": "Refund requires supervisor review."
}
```

## Read case state

```http
GET /api/cases/{thread_id}
```

This endpoint works while the backend process remains active. The MVP uses in-memory checkpoints.

## PowerShell example

```powershell
$body = @{
  customer_id = "CUST-1042"
  email = $null
  request = "My order never arrived and I was charged twice."
} | ConvertTo-Json

$result = Invoke-RestMethod `
  -Method Post `
  -Uri "http://localhost:8000/api/cases" `
  -ContentType "application/json" `
  -Body $body

$result
```
