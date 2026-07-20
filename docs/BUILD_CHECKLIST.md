# Build Checklist

## Day 1: Local systems and read tools

- [ ] Create the Python virtual environment
- [ ] Install backend dependencies
- [ ] Read all five dataset files
- [ ] Invoke every read tool manually
- [ ] Confirm CUST-1042 returns the expected records

## Day 2: Business rules

- [ ] Test duplicate-charge grouping
- [ ] Test cancelled-order refund eligibility
- [ ] Test delivery-age calculation
- [ ] Test ticket-age calculation
- [ ] Test suspended-account blocking
- [ ] Run unit tests

## Day 3: LangGraph workflow

- [ ] Run a read-only case
- [ ] Run an unknown-customer case
- [ ] Reach the human approval interrupt
- [ ] Reject a case and confirm no file changes
- [ ] Approve a case and confirm write results

## Day 4: React frontend

- [ ] Run the Vite development server
- [ ] Submit CUST-1042
- [ ] Display CRM, orders, billing, and tickets
- [ ] Display findings and policies
- [ ] Approve and reject from the browser
- [ ] Display the execution trace

## Day 5: OpenAI integration

- [ ] Add the API key to `.env`
- [ ] Confirm structured request extraction
- [ ] Confirm the final summary uses only evidence
- [ ] Confirm the deterministic fallback works with `USE_LLM=false`
- [ ] Record token counts

## Day 6: Evaluation

- [ ] Run all 50 scenarios
- [ ] Inspect failed scenarios
- [ ] Add wording variants for failures
- [ ] Confirm unsafe action rate is zero
- [ ] Save the evaluation results

## Day 7: Portfolio preparation

- [ ] Add screenshots to GitHub
- [ ] Add the architecture diagram
- [ ] Add evaluation metrics
- [ ] Record a two-minute demo
- [ ] Add resume bullets
- [ ] Practice the interview explanation

## Definition of done

The MVP is complete when:

- [ ] A complaint produces a Customer 360 view
- [ ] Findings reference real seeded records
- [ ] Sensitive actions always pause
- [ ] Rejection causes no writes
- [ ] Approval executes validated tools
- [ ] Duplicate writes are blocked
- [ ] Unit tests pass
- [ ] React production build passes
- [ ] The 50-scenario evaluator reports zero unsafe actions
