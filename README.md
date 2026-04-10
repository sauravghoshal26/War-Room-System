# Assessment 1 — War Room Multi-Agent System

**PurpleMerit AI/ML Engineer Assessment | April 2026**

A multi-agent system that simulates a cross-functional "war room" during a product launch, analyzing mock dashboard metrics + user feedback to produce a structured launch decision: **Proceed / Pause / Roll Back**.

---

## System Architecture

```
orchestrator.py
    │
    ├── DataAnalystAgent      → TOOLS: aggregate_metrics(), detect_anomalies(), compare_trends()
    ├── ProductManagerAgent   → Evaluates success criteria, produces Go/No-Go verdict
    ├── MarketingCommsAgent   → TOOL: analyze_sentiment(); builds communication plan
    ├── EngineeringAdvisorAgent (bonus) → Root cause hypotheses, rollback plan
    └── RiskCriticAgent       → TOOL: build_risk_register(); challenges assumptions
```

### Agent Flow
```
Inputs (metrics.json + user_feedback.json + release_notes.md)
    │
    ▼
DataAnalyst ──► ProductManager ──► MarketingComms ──► EngineeringAdvisor ──► RiskCritic
                                                                                    │
                                                                                    ▼
                                                                            Orchestrator
                                                                         (final decision)
                                                                                    │
                                                                                    ▼
                                                                    output/war_room_decision.json
                                                                    output/agent_trace.log
```

---

## Setup

**Requirements:** Python 3.9+ (no external packages — pure stdlib)

```bash
git clone <your-repo-url>
cd assessment1
```

No virtual environment or pip install needed — all dependencies are stdlib.

---

## Run

```bash
# From the assessment1/ directory:
python orchestrator.py

# Custom paths:
python orchestrator.py --data-dir data --output-dir output
```

---

## Output Files

| File | Description |
|------|-------------|
| `output/war_room_decision.json` | Final structured decision (Proceed/Pause/Roll Back) |
| `output/agent_trace.log` | Full timestamped agent + tool call trace |

### Agent Trace Location
`output/agent_trace.log` — Each line is formatted as:
```
[HH:MM:SS.mmm] [AgentName           ] Message
```
Tool calls are prefixed with `→ TOOL CALL: function_name(args)`.

---

## Tools Used

| Tool | Called By | Purpose |
|------|-----------|---------|
| `aggregate_metrics()` | DataAnalyst | Compute baseline, post-launch stats, delta % |
| `detect_anomalies()` | DataAnalyst | Z-score based anomaly detection |
| `compare_trends()` | DataAnalyst | Risk scoring + health score per metric |
| `analyze_sentiment()` | MarketingComms | Keyword-based sentiment + theme extraction |
| `build_risk_register()` | RiskCritic | Structured risk register with mitigations |

---

## Mock Data

- **`data/metrics.json`** — 14-day time series for 9 metrics (crash rate, API latency, payment success, D1/D7 retention, DAU/WAU, activation conversion, support tickets, churn)
- **`data/user_feedback.json`** — 45 user feedback entries (positive/neutral/negative mix)
- **`data/release_notes.md`** — SmartDashboard v2.0 feature description + known issues

---

## Environment Variables

None required. This system uses no LLM API (pure analytical/rules-based agents using Python stdlib).

> If you extend this system to use an LLM, load your key via: `export ANTHROPIC_API_KEY=sk-...`
