# Resolve360 Interview Guide

## 30-second explanation

Resolve360 is a controlled AI support-operations workflow. It aggregates CRM, order, billing, ticket, and policy context for a customer complaint. I used LangGraph to guarantee the lookup sequence and create a human-approval interrupt before refunds, replacements, or escalations. The LLM handles request understanding and final explanation, while Python validates exact transaction IDs, amounts, eligibility, permissions, and execution.

## Why this is relevant to a Forward Deployed Engineer role

The project converts a manual business process into an integrated workflow. It demonstrates requirement analysis, system integration, safe AI orchestration, data contracts, backend APIs, frontend usability, evaluation, and stakeholder-focused explanations.

## Why LangGraph instead of one agent loop

A generic agent could skip information, call unnecessary tools, or attempt a write too early. LangGraph makes the sequence, routing, state, and approval boundary explicit and testable.

## Why CSV instead of a real database

The goal was to validate the workflow before adding infrastructure. I placed all file access behind a repository interface, so the same tools can later connect to SQLite, PostgreSQL, or real internal APIs without redesigning the graph.

## Why not use the LLM for duplicate-charge detection

Duplicate detection is a grouping and equality problem. Python is more reliable, cheaper, faster, and testable. The LLM should not calculate the amount or choose a transaction ID.

## How human approval works

The permission node detects sensitive actions. The graph calls LangGraph `interrupt()` and saves state under a thread ID. The React frontend presents the actions. When the user approves or rejects them, FastAPI resumes the same thread using `Command(resume=...)`.

## How unsafe actions are prevented

There are multiple controls:

1. The graph cannot route to execution without approval.
2. Write arguments come from retrieved records.
3. The repository validates the source record and amount.
4. The repository blocks duplicate refunds and replacements.
5. Suspended accounts are converted to manual review.

## How policy retrieval works

The MVP ranks small policy documents using keyword overlap. This is sufficient for seven short policies and avoids unnecessary vector infrastructure. For a larger policy corpus, I would chunk documents, add embeddings, store policy IDs and effective dates as metadata, and retrieve only active policies.

## What happens if OpenAI is unavailable

The application has deterministic fallbacks for issue classification and summary generation. Source-system lookup, diagnosis, approval, and execution continue to work.

## What would you change for production

I would add durable PostgreSQL or SQLite checkpointing, authenticated users, role-based approvals, immutable audit logging, encrypted secrets, API retries and timeouts, real source-system adapters, policy versioning, observability, and deployment monitoring.

## Main tradeoff

The fixed graph is less flexible than a fully autonomous agent, but it is safer and easier to evaluate. For customer-support operations involving money and fulfillment, predictability is more valuable than unconstrained autonomy.

## Resume bullet examples

- Built a React and FastAPI customer-support resolution agent using LangGraph to aggregate CRM, order, billing, ticket, and policy context, producing evidence-backed resolution plans with human approval before sensitive actions.
- Implemented deterministic duplicate-charge and refund-eligibility checks with idempotent write tools, preventing unapproved or duplicate refunds and replacement orders across 50 synthetic evaluation scenarios.
- Designed typed LangChain tool contracts and a Customer 360 interface with execution traces, token metrics, and graceful non-LLM fallbacks for reliable local operation.

## Demo questions to expect

### What part is actually AI?

Natural-language understanding and evidence-grounded summary generation use the model. The important system value comes from combining AI with controlled tools and deterministic business logic.

### Could a user manipulate the model into refunding another order?

No. The model does not supply executable identifiers. The backend constructs actions only from records retrieved for the resolved customer and validates them again in the write tool.

### How do you measure success?

I measure tool selection, identifier accuracy, resolution accuracy, unnecessary calls, end-to-end completion, latency, token usage, and unsafe action rate. The most important safety target is zero unapproved writes.
