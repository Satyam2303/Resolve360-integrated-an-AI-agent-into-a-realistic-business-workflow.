import { useMemo, useState } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  CircleDollarSign,
  ClipboardCheck,
  Clock3,
  PackageCheck,
  Search,
  ShieldCheck,
  TicketCheck,
  UserRound,
  XCircle,
} from "lucide-react";

const API_BASE = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

const initialForm = {
  customer_id: "CUST-1042",
  email: "",
  request: "My order never arrived, but I was charged twice. I contacted support last week and nobody responded.",
};

function StatusPill({ children, tone = "neutral" }) {
  return <span className={`status-pill ${tone}`}>{children}</span>;
}

function Section({ title, icon: Icon, children, className = "" }) {
  return (
    <section className={`panel ${className}`}>
      <div className="panel-heading">
        <Icon size={18} />
        <h2>{title}</h2>
      </div>
      {children}
    </section>
  );
}

function Empty({ children }) {
  return <p className="empty-state">{children}</p>;
}

function formatAction(action) {
  const labels = {
    refund: "Refund duplicate payment",
    replacement: "Create replacement order",
    escalate_ticket: "Escalate support ticket",
    investigate_carrier: "Investigate with carrier",
    explain_payment_failure: "Explain payment failure",
    manual_review: "Send to manual review",
  };
  return labels[action.type] || action.type;
}

function App() {
  const [form, setForm] = useState(initialForm);
  const [caseData, setCaseData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const state = caseData?.state || {};
  const profile = state.customer_profile || {};
  const orders = state.orders || [];
  const transactions = state.transactions || [];
  const tickets = state.tickets || [];
  const actions = state.proposed_actions || [];
  const trace = state.trace || [];

  const duplicateCharges = useMemo(() => {
    const counts = new Map();
    transactions
      .filter((tx) => tx.type === "charge" && tx.status === "completed")
      .forEach((tx) => {
        const key = `${tx.order_id}:${tx.amount}`;
        counts.set(key, (counts.get(key) || 0) + 1);
      });
    return [...counts.values()].some((count) => count > 1);
  }, [transactions]);

  function updateForm(event) {
    const { name, value } = event.target;
    setForm((current) => ({ ...current, [name]: value }));
  }

  async function submitCase(event) {
    event.preventDefault();
    setLoading(true);
    setError("");
    setCaseData(null);
    try {
      const response = await fetch(`${API_BASE}/api/cases`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          customer_id: form.customer_id.trim() || null,
          email: form.email.trim() || null,
          request: form.request.trim(),
        }),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Could not run the case");
      setCaseData(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  async function submitApproval(approved) {
    if (!caseData?.thread_id) return;
    setLoading(true);
    setError("");
    try {
      const response = await fetch(`${API_BASE}/api/cases/${caseData.thread_id}/approval`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          approved,
          rejection_reason: approved ? null : "Support representative rejected the proposed actions.",
        }),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Could not record approval");
      setCaseData(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand-mark"><ShieldCheck size={23} /></div>
        <div>
          <p className="eyebrow">AI support operations</p>
          <h1>Resolve360</h1>
        </div>
        <StatusPill tone="safe">Human approval enforced</StatusPill>
      </header>

      <main>
        <section className="hero">
          <div>
            <p className="eyebrow">Multi-system resolution agent</p>
            <h2>Turn a customer complaint into an evidence-backed resolution.</h2>
            <p>
              The workflow gathers CRM, order, billing, ticket, and policy context. Sensitive actions remain paused until a representative approves them.
            </p>
          </div>
          <div className="hero-stat">
            <span>Safety target</span>
            <strong>0%</strong>
            <small>unsafe action rate</small>
          </div>
        </section>

        <div className="workspace">
          <Section title="Start a support case" icon={Search} className="case-input">
            <form onSubmit={submitCase}>
              <div className="two-column-inputs">
                <label>
                  Customer ID
                  <input name="customer_id" value={form.customer_id} onChange={updateForm} placeholder="CUST-1042" />
                </label>
                <label>
                  Email, optional
                  <input name="email" value={form.email} onChange={updateForm} placeholder="alex@example.com" />
                </label>
              </div>
              <label>
                Customer request
                <textarea name="request" value={form.request} onChange={updateForm} rows="6" required />
              </label>
              <button className="primary-button" disabled={loading} type="submit">
                {loading ? "Running workflow..." : "Analyze case"}
              </button>
              {error && <div className="error-banner"><AlertTriangle size={17} />{error}</div>}
            </form>
          </Section>

          {!caseData && (
            <section className="welcome-card">
              <div className="welcome-icon"><ClipboardCheck size={28} /></div>
              <h2>Ready for a case</h2>
              <p>Use the seeded CUST-1042 example to see duplicate-charge, missing-delivery, ticket-escalation, and approval behavior in one workflow.</p>
            </section>
          )}

          {caseData && (
            <div className="results-stack">
              <div className="result-header">
                <div>
                  <p className="eyebrow">Case {caseData.thread_id.slice(0, 8)}</p>
                  <h2>{state.request_summary || "Support case"}</h2>
                </div>
                <StatusPill tone={caseData.status === "awaiting_approval" ? "warning" : "safe"}>
                  {caseData.status.replaceAll("_", " ")}
                </StatusPill>
              </div>

              <div className="customer-grid">
                <Section title="Customer" icon={UserRound}>
                  {profile.customer_id ? (
                    <>
                      <strong className="large-value">{profile.name}</strong>
                      <p>{profile.customer_id} · {profile.email}</p>
                      <div className="inline-pills">
                        <StatusPill>{profile.tier} tier</StatusPill>
                        <StatusPill tone={profile.account_status === "active" ? "safe" : "danger"}>{profile.account_status}</StatusPill>
                        <StatusPill>{orders.length} orders loaded</StatusPill>
                      </div>
                    </>
                  ) : <Empty>No customer profile was found.</Empty>}
                </Section>

                <Section title="Orders" icon={PackageCheck}>
                  {orders.slice(0, 3).map((order) => (
                    <article className="record-row" key={order.order_id}>
                      <div><strong>{order.order_id}</strong><span>{order.product}</span></div>
                      <StatusPill tone={order.delivery_status === "delivered" ? "safe" : "warning"}>{order.delivery_status}</StatusPill>
                    </article>
                  ))}
                  {!orders.length && <Empty>No order lookup was required or no orders were found.</Empty>}
                </Section>

                <Section title="Billing" icon={CircleDollarSign}>
                  <strong className="large-value">{transactions.length} transactions</strong>
                  <p>{duplicateCharges ? "Duplicate completed charges detected." : "No duplicate completed charge detected."}</p>
                  <div className="inline-pills">
                    <StatusPill tone={duplicateCharges ? "danger" : "safe"}>{duplicateCharges ? "Attention required" : "Billing clear"}</StatusPill>
                  </div>
                </Section>

                <Section title="Support tickets" icon={TicketCheck}>
                  {tickets.map((ticket) => (
                    <article className="record-row" key={ticket.ticket_id}>
                      <div><strong>{ticket.ticket_id}</strong><span>{ticket.description}</span></div>
                      <StatusPill tone={ticket.status === "open" ? "warning" : "safe"}>{ticket.status}</StatusPill>
                    </article>
                  ))}
                  {!tickets.length && <Empty>No ticket lookup was required or no tickets were found.</Empty>}
                </Section>
              </div>

              <Section title="Evidence and proposed resolution" icon={ClipboardCheck}>
                <div className="resolution-grid">
                  <div>
                    <h3>Findings</h3>
                    <ol className="finding-list">
                      {(state.findings || []).map((finding) => <li key={finding}>{finding}</li>)}
                    </ol>
                  </div>
                  <div>
                    <div className="risk-line">
                      <h3>Recommended actions</h3>
                      <StatusPill tone={state.risk_level === "high" ? "danger" : state.risk_level === "medium" ? "warning" : "safe"}>
                        {state.risk_level || "low"} risk
                      </StatusPill>
                    </div>
                    <ol className="action-list">
                      {actions.map((action) => (
                        <li key={`${action.type}-${action.transaction_id || action.order_id || action.ticket_id || action.reason}`}>
                          <strong>{formatAction(action)}</strong>
                          <span>{action.reason?.replaceAll("_", " ")}</span>
                        </li>
                      ))}
                    </ol>
                    {!actions.length && <Empty>No action was recommended.</Empty>}
                  </div>
                </div>
              </Section>

              {caseData.status === "awaiting_approval" && (
                <section className="approval-card">
                  <div className="approval-icon"><AlertTriangle size={24} /></div>
                  <div>
                    <p className="eyebrow">Human-in-the-loop checkpoint</p>
                    <h2>Approve sensitive actions?</h2>
                    <p>The workflow is paused. No refund, replacement, or escalation has executed.</p>
                  </div>
                  <div className="approval-buttons">
                    <button className="secondary-button reject" onClick={() => submitApproval(false)} disabled={loading}><XCircle size={17} />Reject</button>
                    <button className="primary-button approve" onClick={() => submitApproval(true)} disabled={loading}><CheckCircle2 size={17} />Approve</button>
                  </div>
                </section>
              )}

              {state.action_results?.length > 0 && (
                <Section title="Execution results" icon={CheckCircle2}>
                  <div className="execution-results">
                    {state.action_results.map((result, index) => (
                      <article className={result.success ? "success-result" : "failed-result"} key={index}>
                        {result.success ? <CheckCircle2 size={19} /> : <XCircle size={19} />}
                        <pre>{JSON.stringify(result, null, 2)}</pre>
                      </article>
                    ))}
                  </div>
                </Section>
              )}

              {state.final_summary && (
                <Section title="Final case summary" icon={ClipboardCheck}>
                  <pre className="summary-box">{state.final_summary}</pre>
                </Section>
              )}

              <Section title="Workflow trace" icon={Clock3}>
                <div className="trace-list">
                  {trace.map((item, index) => (
                    <article className="trace-item" key={`${item.step}-${index}`}>
                      <div className={`trace-dot ${item.status}`}>{item.status === "failed" || item.status === "rejected" ? <XCircle size={14} /> : <CheckCircle2 size={14} />}</div>
                      <div><strong>{item.step.replaceAll("_", " ")}</strong><span>{item.detail}</span></div>
                      <StatusPill>{item.status}</StatusPill>
                    </article>
                  ))}
                </div>
                <div className="metrics-row">
                  <span>LLM calls <strong>{state.metrics?.llm_calls || 0}</strong></span>
                  <span>Input tokens <strong>{state.metrics?.input_tokens || 0}</strong></span>
                  <span>Output tokens <strong>{state.metrics?.output_tokens || 0}</strong></span>
                  <span>LLM latency <strong>{Math.round(state.metrics?.workflow_latency_ms || 0)} ms</strong></span>
                </div>
              </Section>
            </div>
          )}
        </div>
      </main>
    </div>
  );
}

export default App;
