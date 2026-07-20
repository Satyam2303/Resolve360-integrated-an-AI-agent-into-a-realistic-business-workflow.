# Architecture and Design Decisions

## Main design principle

The LLM interprets and communicates. Deterministic code validates and acts.

## Component view

```mermaid
flowchart LR
    subgraph Browser
        UI[React Operations UI]
    end

    subgraph API
        FAST[FastAPI]
        GRAPH[LangGraph Workflow]
        LLM[ChatOpenAI Adapter]
        RULES[Deterministic Rules]
        TOOLS[LangChain Tools]
    end

    subgraph Local Systems
        CRM[(customers.csv)]
        ORD[(orders.csv)]
        BILL[(billing.csv)]
        TIX[(tickets.csv)]
        POL[(policies.json)]
    end

    UI <--> FAST
    FAST --> GRAPH
    GRAPH --> LLM
    GRAPH --> RULES
    GRAPH --> TOOLS
    TOOLS --> CRM
    TOOLS --> ORD
    TOOLS --> BILL
    TOOLS --> TIX
    TOOLS --> POL
```

## State ownership

LangGraph state contains raw records, findings, actions, approval status, results, trace, and metrics.

The frontend does not own workflow state. It receives a state snapshot from the backend.

## Why use a workflow instead of a general autonomous agent

A fixed graph provides:

- Predictable tool order
- Explicit skip conditions
- A guaranteed permission check
- A guaranteed approval interrupt
- Easier testing
- Easier explanation to non-technical stakeholders
- Lower token use

The small agentic component is limited to request understanding and language generation.

## Tool-selection strategy

CRM is always queried after a customer identifier is available.

Orders are queried for delivery, billing, cancellation, payment, refund, and unknown issues.

Billing is queried for duplicate-charge, cancellation, payment, refund, and unknown issues.

Tickets are queried for unresolved-ticket, missing-delivery, delayed-delivery, and unknown issues.

Policy retrieval runs for all identified customers.

## Human-in-the-loop contract

Sensitive actions are:

- Refund
- Replacement order
- Ticket escalation

The permission node checks proposed actions. If any action is sensitive, the graph calls `interrupt()` with a JSON-serializable approval payload.

The API returns the paused case. The frontend sends an approval or rejection. The backend resumes the same thread with `Command(resume=...)`.

## Safety controls

### Evidence-derived arguments

Refund transaction IDs and amounts come from billing records, not model output.

Replacement order IDs come from order records, not model output.

Ticket IDs come from support records, not model output.

### Idempotency

Before writing, the repository checks:

- Whether the source charge already has a completed refund
- Whether a replacement already exists for the original order
- Whether a ticket is already escalated

### Account status control

A suspended account converts proposed financial and fulfillment actions into manual review.

### Approval control

Write tools are reachable only after `approved=True` is returned from the interrupt.

## Current limitations

- In-memory graph checkpoints
- No user authentication
- No approval role validation
- CSV writes are local and single-process
- Keyword policy retrieval
- No distributed lock
- No real payment, carrier, or CRM APIs

## Production evolution

```mermaid
flowchart TD
    A[CSV MVP] --> B[SQLite source systems]
    B --> C[PostgreSQL and durable LangGraph checkpointing]
    C --> D[Enterprise APIs and secrets manager]
    D --> E[RBAC and audit log]
    E --> F[Policy vector retrieval]
    F --> G[MCP integration layer]
    G --> H[Monitoring and production deployment]
```
