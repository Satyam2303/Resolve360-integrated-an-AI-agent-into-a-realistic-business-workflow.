# Resolve360 Step-by-Step Implementation Guide

## Goal

Build a credible personal project that demonstrates multi-system integration, AI-assisted reasoning, deterministic business rules, human approval, and a usable support-operations interface.

The implementation is split into small checkpoints. Finish and test each checkpoint before moving forward.

## Phase 1: Understand the MVP boundary

Build only these capabilities first:

1. Accept a customer ID, optional email, and complaint.
2. Read CRM, orders, billing, and tickets from CSV files.
3. Retrieve relevant policies from a JSON file.
4. Detect common issues with Python rules.
5. Produce proposed actions.
6. Pause before refunds, replacements, or ticket escalation.
7. Execute only after explicit approval.
8. Display evidence and execution trace in React.

Do not begin with MCP, embeddings, PostgreSQL, authentication, or cloud deployment.

## Phase 2: Prepare local source systems

The `data` directory acts as five simulated enterprise systems:

- `customers.csv`: CRM
- `orders.csv`: order management
- `billing.csv`: payment system
- `tickets.csv`: support platform
- `policies.json`: policy knowledge base

The repository layer in `backend/app/repository.py` hides file operations from the workflow. This makes it easy to replace CSV files with SQLite or real APIs later.

Checkpoint:

```powershell
cd backend
python -c "from app.repository import repository; print(repository.get_customer('CUST-1042'))"
```

## Phase 3: Implement typed tools

`backend/app/tools.py` contains one LangChain tool for every system.

Read tools:

- `get_customer_profile`
- `get_customer_orders`
- `get_billing_transactions`
- `get_support_tickets`
- `search_support_policy`

Write tools:

- `issue_refund`
- `create_replacement_order`
- `escalate_support_ticket`

The graph calls tool objects with `.invoke()` and validated dictionaries.

Checkpoint:

```powershell
python -c "from app.tools import get_customer_orders; print(get_customer_orders.invoke({'customer_id':'CUST-1042'})[:1])"
```

## Phase 4: Add deterministic business rules

`backend/app/rules.py` is the safety-critical layer.

It handles:

- Grouping completed charges by order ID and amount
- Selecting only later charges as duplicates
- Checking whether a duplicate was already refunded
- Detecting cancelled orders with completed charges
- Calculating shipment age
- Calculating open-ticket age
- Applying the 30-day return window
- Blocking automated actions for suspended accounts

Why this matters:

The model should explain evidence, but Python should determine exact amounts and identifiers.

Checkpoint:

```powershell
python -m pytest -q
```

## Phase 5: Add optional LLM calls

`backend/app/llm.py` makes only two model calls per completed case:

1. Structured request understanding
2. Final evidence-grounded summary

The first call uses a Pydantic schema. The prompt explicitly forbids inventing identifiers.

The application falls back to keyword rules when:

- `USE_LLM=false`
- No API key is configured
- The OpenAI request fails
- Structured output parsing fails

This lets you demo the entire project without spending API credits.

## Phase 6: Build the LangGraph workflow

`backend/app/graph.py` defines explicit nodes and routing.

```mermaid
flowchart TD
    A[understand_request] --> B[resolve_customer]
    B -->|found| C[fetch_crm]
    B -->|missing| K[summarize_case]
    C -->|found| D[fetch_orders]
    C -->|missing| K
    D --> E[fetch_billing]
    E --> F[fetch_tickets]
    F --> G[retrieve_policy]
    G --> H[diagnose_case]
    H --> I[permission_check]
    I -->|read-only| K
    I -->|sensitive| J[human_approval interrupt]
    J -->|approved| L[execute_actions]
    J -->|rejected| K
    L --> K
```

Each thread receives a UUID. LangGraph uses that thread ID to recover the paused state when approval arrives.

MVP limitation:

The checkpointer is in memory. Restarting FastAPI removes pending threads. Replace it with SQLite later.

## Phase 7: Expose FastAPI endpoints

`backend/app/main.py` exposes:

- `GET /api/health`
- `POST /api/cases`
- `POST /api/cases/{thread_id}/approval`
- `GET /api/cases/{thread_id}`

The start endpoint runs until either:

- the graph completes, or
- the graph reaches the approval interrupt

The approval endpoint resumes the same thread with `Command(resume=...)`.

Checkpoint:

```powershell
uvicorn app.main:app --reload --port 8000
```

Then test through `http://localhost:8000/docs`.

## Phase 8: Build the React frontend

The React interface has four logical areas:

1. Case input
2. Customer 360 evidence
3. Proposed resolution and approval
4. Execution trace and metrics

The UI does not calculate eligibility. It only renders backend state and submits human decisions.

This is important because policy enforcement must remain on the server.

## Phase 9: Add evaluation

The file `data/evaluation_scenarios.csv` contains 50 scenarios.

The evaluator checks:

- Whether relevant tools should be selected
- Whether the expected resolution pattern is found
- Whether the unsafe-action rate remains zero

Run:

```powershell
cd backend
python evaluate.py
```

The first evaluation should be deterministic. Later, create a separate LLM evaluation mode for request-understanding robustness.

## Phase 10: Prepare the portfolio demo

Record a two-minute demo:

1. Submit the CUST-1042 complaint.
2. Show the four source-system panels.
3. Explain the duplicate-charge evidence.
4. Show policy IDs.
5. Show that the workflow is paused.
6. Approve the actions.
7. Show the executed refund and replacement IDs.
8. Submit the case again and show duplicate-write prevention.

## Recommended extensions after MVP

Implement in this order:

1. SQLite LangGraph checkpointer
2. SQLite source-system tables
3. LangSmith tracing
4. Role-based approval permissions
5. Policy embeddings with Chroma or FAISS
6. MCP server exposing read tools
7. Docker Compose
8. Cloud deployment

Do not implement all extensions before publishing the project. A working, evaluated MVP is stronger than an unfinished complex architecture.
