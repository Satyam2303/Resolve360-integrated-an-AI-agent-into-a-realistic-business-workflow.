# Resolve360

Resolve360 is a laptop-friendly customer-support resolution agent built with React, FastAPI, LangChain tools, and a controlled LangGraph workflow.

It reads simulated CRM, orders, billing, support-ticket, and policy data. It detects the customer problem, produces evidence-backed actions, pauses before sensitive operations, and resumes only after human approval.

## What is included

- React + Vite support operations dashboard
- FastAPI backend
- LangGraph state machine with human approval using `interrupt()`
- Typed LangChain read and write tools
- CSV-based simulated internal systems
- Policy retrieval without a vector database
- Deterministic duplicate-charge, refund, delivery, and escalation rules
- Optional OpenAI request understanding and final summarization
- Idempotency controls that block duplicate refunds and replacements
- 50 evaluation scenarios
- Unit tests, evaluation script, architecture notes, API documentation, and interview preparation

## Simplified MVP scope

The first version intentionally excludes MCP, Airflow, BigQuery, PostgreSQL, authentication, streaming, a vector database, and cloud deployment. These are not required to demonstrate the core Forward Deployed Engineer skills.

Policy retrieval uses keyword ranking over a small JSON policy file. LangGraph checkpoints are stored in memory, so a pending approval is lost if the backend is restarted. This is acceptable for the laptop MVP.

## Architecture

```mermaid
flowchart TD
    A[React case form] --> B[FastAPI start-case endpoint]
    B --> C[Understand request]
    C --> D[Resolve customer]
    D --> E[CRM tool]
    E --> F[Orders tool]
    F --> G[Billing tool]
    G --> H[Tickets tool]
    H --> I[Policy retrieval tool]
    I --> J[Deterministic diagnosis and action plan]
    J --> K[Permission check]
    K -->|No sensitive action| L[Generate case summary]
    K -->|Refund, replacement, escalation| M[LangGraph interrupt]
    M -->|Rejected| L
    M -->|Approved| N[Execute validated write tools]
    N --> L
    L --> O[React Customer 360 and trace]
```

## Project structure

```text
resolve360/
├── backend/
│   ├── app/
│   │   ├── config.py
│   │   ├── graph.py
│   │   ├── llm.py
│   │   ├── main.py
│   │   ├── repository.py
│   │   ├── rules.py
│   │   ├── schemas.py
│   │   ├── state.py
│   │   └── tools.py
│   ├── tests/
│   ├── .env.example
│   ├── evaluate.py
│   └── requirements.txt
├── data/
│   ├── customers.csv
│   ├── orders.csv
│   ├── billing.csv
│   ├── tickets.csv
│   ├── policies.json
│   └── evaluation_scenarios.csv
├── docs/
├── frontend/
│   ├── src/
│   ├── .env.example
│   └── package.json
├── start_backend.bat
└── start_frontend.bat
```

# Windows setup

## Prerequisites

Install:

1. Python 3.11 or 3.12
2. Node.js 20.19 or Node.js 22 or newer
3. Git, optional
4. VS Code, recommended

Check installations in PowerShell:

```powershell
py --version
node --version
npm --version
```

## 1. Start the backend

Open PowerShell in the `resolve360` directory:

```powershell
cd backend
py -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

Open `backend/.env` and set your API key:

```env
OPENAI_API_KEY=your_real_key
OPENAI_MODEL=gpt-5-mini
USE_LLM=true
```

Run the API:

```powershell
uvicorn app.main:app --reload --port 8000
```

Open API documentation:

```text
http://localhost:8000/docs
```

The project also runs without an API key. Set this in `.env`:

```env
USE_LLM=false
```

In that mode, request understanding and summaries use deterministic fallbacks.

## 2. Start the React frontend

Open a second PowerShell window in the project directory:

```powershell
cd frontend
npm install
Copy-Item .env.example .env
npm run dev
```

Open:

```text
http://localhost:5173
```

## 3. Test the seeded case

Use:

```text
Customer ID: CUST-1042
```

```text
My order never arrived, but I was charged twice. I contacted support last week and nobody responded.
```

Expected result:

1. Duplicate charge `TX-702` is detected.
2. Missing delivery for `ORD-5021` is detected.
3. Ticket `T-101` is older than five days.
4. The system proposes a refund, replacement, and escalation.
5. LangGraph pauses before execution.
6. After approval, the simulated CSV data is updated.

Important: approving the sample changes the CSV files. A second attempt will demonstrate duplicate-action protection rather than executing the same refund or replacement again. Reset the data from a backend PowerShell window with `python reset_data.py`.

# How the workflow is divided

## LLM responsibilities

- Understand natural-language complaints
- Extract only identifiers explicitly present
- Classify issue types
- Write a concise final case summary

## Python responsibilities

- Load source-system records
- Match the customer
- Calculate dates and amounts
- Detect duplicate charges
- Determine refund and replacement eligibility
- Build validated action arguments
- Enforce permission checks
- Execute approved actions
- Block duplicate writes

This separation prevents the model from directly inventing a transaction ID, amount, or order ID.

# Run tests and evaluation

From `backend` with the virtual environment active:

```powershell
python -m pytest -q
python evaluate.py
```

Reset mutated CSV files after approval demos:

```powershell
python reset_data.py
```

The evaluator reads all 50 scenarios and writes:

```text
backend/evaluation_results.json
```

The deterministic evaluator does not call OpenAI and never executes write tools.

# Recommended implementation order

1. Run the backend with `USE_LLM=false`.
2. Test `/api/health` and `/api/cases` from Swagger.
3. Run the React frontend.
4. Confirm the approval pause works.
5. Enable OpenAI.
6. Run unit tests.
7. Run the 50-scenario evaluation.
8. Add screenshots and metrics to your GitHub README.
9. Add SQLite checkpointing only after the MVP works.
10. Add MCP as an optional integration extension.

# Documents

- [Implementation Guide](docs/IMPLEMENTATION_GUIDE.md)
- [Architecture and Design Decisions](docs/ARCHITECTURE.md)
- [Dataset and Policy Guide](docs/DATASET_GUIDE.md)
- [API Reference](docs/API.md)
- [Evaluation Plan](docs/EVALUATION.md)
- [Interview Guide](docs/INTERVIEW_GUIDE.md)
- [Seven-Day Build Checklist](docs/BUILD_CHECKLIST.md)

# Current library references

- LangGraph interrupts: https://docs.langchain.com/oss/python/langgraph/interrupts
- LangGraph persistence: https://docs.langchain.com/oss/python/langgraph/persistence
- LangChain tools: https://docs.langchain.com/oss/python/langchain/tools
- ChatOpenAI structured output: https://docs.langchain.com/oss/python/integrations/chat/openai
