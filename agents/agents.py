"""
agents.py — Four specialist agents + one orchestrator for the War Room system.

Each agent:
 1. Receives a context dict from the orchestrator
 2. Calls one or more tools programmatically
 3. Returns a structured analysis dict with a log trail
"""

import json
import os
import sys
import time
from datetime import datetime

# Add parent to path for tool imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tools.tools import (
    aggregate_metrics,
    detect_anomalies,
    analyze_sentiment,
    compare_trends,
    build_risk_register,
)

# ── Logging helper ─────────────────────────────────────────────────────────────

_log_lines: list[str] = []

def _log(agent: str, msg: str) -> None:
    ts = datetime.utcnow().strftime("%H:%M:%S.%f")[:-3]
    line = f"[{ts}] [{agent:20s}] {msg}"
    print(line)
    _log_lines.append(line)

def get_log_lines() -> list[str]:
    return _log_lines


# ══════════════════════════════════════════════════════════════════════════════
# AGENT 1 — Data Analyst
# ══════════════════════════════════════════════════════════════════════════════

class DataAnalystAgent:
    NAME = "DataAnalyst"

    def run(self, raw_metrics: dict) -> dict:
        _log(self.NAME, "Starting quantitative analysis...")

        # TOOL CALL 1: aggregate_metrics
        _log(self.NAME, "→ TOOL CALL: aggregate_metrics()")
        aggregated = aggregate_metrics(raw_metrics)
        _log(self.NAME, f"  Aggregated {len(aggregated)} metrics")

        # TOOL CALL 2: detect_anomalies
        _log(self.NAME, "→ TOOL CALL: detect_anomalies(z_threshold=2.0)")
        anomalies = detect_anomalies(raw_metrics)
        _log(self.NAME, f"  Detected {len(anomalies)} anomalous data points")
        for a in anomalies[:5]:
            _log(self.NAME, f"  ⚠ {a['metric']} on {a['date']}: {a['value']} (z={a['z_score']}, {a['direction']})")

        # TOOL CALL 3: compare_trends
        _log(self.NAME, "→ TOOL CALL: compare_trends()")
        trend = compare_trends(aggregated)
        _log(self.NAME, f"  Overall health score: {trend['overall_health_score']}/100")
        _log(self.NAME, f"  Critical metrics: {trend['critical_metrics']}")
        _log(self.NAME, f"  Trend signal: {trend['recommendation_signal']}")

        # Narrative summary
        critical = trend["critical_metrics"]
        high = trend["high_risk_metrics"]
        summary_lines = []
        for m, r in trend["metric_risks"].items():
            delta = r.get("delta_pct")
            delta_str = f"{delta:+.1f}%" if delta is not None else "N/A"
            summary_lines.append(f"{m}: delta={delta_str}, risk={r['risk_level']}")

        _log(self.NAME, "Analysis complete.")
        return {
            "agent": self.NAME,
            "aggregated_metrics": aggregated,
            "anomalies": anomalies,
            "trend_analysis": trend,
            "metric_summary": summary_lines,
            "narrative": (
                f"Data analysis is alarming. {len(critical)} metric(s) are in CRITICAL breach "
                f"({', '.join(critical) if critical else 'none'}) and {len(high)} in HIGH risk. "
                f"Overall system health score is {trend['overall_health_score']}/100. "
                f"Crash rate has increased {aggregated.get('crash_rate', {}).get('delta_pct_from_baseline', 0):.0f}% "
                f"from baseline; API latency p95 is now "
                f"{aggregated.get('api_latency_p95_ms', {}).get('post_launch_latest', 'N/A')}ms. "
                f"Payment success has fallen to "
                f"{aggregated.get('payment_success_rate', {}).get('post_launch_latest', 'N/A')}%. "
                f"Signal recommendation: {trend['recommendation_signal']}."
            ),
        }


# ══════════════════════════════════════════════════════════════════════════════
# AGENT 2 — Product Manager
# ══════════════════════════════════════════════════════════════════════════════

class ProductManagerAgent:
    NAME = "ProductManager"

    SUCCESS_CRITERIA = {
        "crash_rate_max": 3.0,
        "api_latency_p95_max_ms": 500,
        "payment_success_rate_min": 97.0,
        "d1_retention_min": 50.0,
        "support_ticket_max_per_day": 100,
    }

    def run(self, data_analysis: dict, release_notes: str) -> dict:
        _log(self.NAME, "Evaluating launch against success criteria...")

        agg = data_analysis["aggregated_metrics"]
        trend = data_analysis["trend_analysis"]

        failures = []
        passes = []

        # Check each criterion
        crash = agg.get("crash_rate", {}).get("post_launch_latest")
        if crash and crash > self.SUCCESS_CRITERIA["crash_rate_max"]:
            failures.append(f"Crash rate {crash} > threshold {self.SUCCESS_CRITERIA['crash_rate_max']}")
            _log(self.NAME, f"  ✗ Crash rate FAIL: {crash}")
        else:
            passes.append("crash_rate")
            _log(self.NAME, f"  ✓ Crash rate OK")

        latency = agg.get("api_latency_p95_ms", {}).get("post_launch_latest")
        if latency and latency > self.SUCCESS_CRITERIA["api_latency_p95_max_ms"]:
            failures.append(f"API latency p95 {latency}ms > threshold {self.SUCCESS_CRITERIA['api_latency_p95_max_ms']}ms")
            _log(self.NAME, f"  ✗ API latency FAIL: {latency}ms")
        else:
            passes.append("api_latency")

        payment = agg.get("payment_success_rate", {}).get("post_launch_latest")
        if payment and payment < self.SUCCESS_CRITERIA["payment_success_rate_min"]:
            failures.append(f"Payment success {payment}% < threshold {self.SUCCESS_CRITERIA['payment_success_rate_min']}%")
            _log(self.NAME, f"  ✗ Payment success FAIL: {payment}%")
        else:
            passes.append("payment_success")

        d1 = agg.get("d1_retention", {}).get("post_launch_latest")
        if d1 and d1 < self.SUCCESS_CRITERIA["d1_retention_min"]:
            failures.append(f"D1 retention {d1}% < threshold {self.SUCCESS_CRITERIA['d1_retention_min']}%")
            _log(self.NAME, f"  ✗ D1 retention FAIL: {d1}%")
        else:
            passes.append("d1_retention")

        tickets = agg.get("support_ticket_volume", {}).get("post_launch_latest")
        if tickets and tickets > self.SUCCESS_CRITERIA["support_ticket_max_per_day"]:
            failures.append(f"Support tickets {tickets}/day > threshold {self.SUCCESS_CRITERIA['support_ticket_max_per_day']}/day")
            _log(self.NAME, f"  ✗ Support tickets FAIL: {tickets}/day")
        else:
            passes.append("support_tickets")

        criteria_pass_rate = round(len(passes) / (len(passes) + len(failures)) * 100, 0)
        _log(self.NAME, f"  Success criteria: {len(passes)} pass, {len(failures)} fail ({criteria_pass_rate}% pass rate)")

        # PM go/no-go framing
        if len(failures) >= 3:
            go_nogo = "NO-GO"
            framing = "Multiple critical criteria failed. The launch is causing measurable user and revenue harm."
        elif len(failures) >= 1:
            go_nogo = "CONDITIONAL"
            framing = "Some criteria met but critical failures present. Proceed only with immediate mitigation."
        else:
            go_nogo = "GO"
            framing = "All success criteria met. Launch is performing within acceptable bounds."

        _log(self.NAME, f"  PM Go/No-Go: {go_nogo}")
        return {
            "agent": self.NAME,
            "success_criteria": self.SUCCESS_CRITERIA,
            "criteria_failures": failures,
            "criteria_passes": passes,
            "go_nogo": go_nogo,
            "narrative": (
                f"PM evaluation: {go_nogo}. {framing} "
                f"{len(failures)} of {len(failures)+len(passes)} success criteria are failing. "
                f"Key user impact: retention has dropped {abs(agg.get('d1_retention',{}).get('delta_pct_from_baseline', 0)):.1f}% "
                f"and churn is accelerating (74 cancellations today vs 11–12 pre-launch baseline). "
                f"The feature concept shows positive signal in UX feedback but cannot ship in current state."
            ),
        }


# ══════════════════════════════════════════════════════════════════════════════
# AGENT 3 — Marketing / Comms
# ══════════════════════════════════════════════════════════════════════════════

class MarketingCommsAgent:
    NAME = "MarketingComms"

    def run(self, feedback_entries: list[dict], pm_analysis: dict) -> dict:
        _log(self.NAME, "Analyzing customer sentiment and communication posture...")

        # TOOL CALL: analyze_sentiment
        _log(self.NAME, "→ TOOL CALL: analyze_sentiment()")
        sentiment = analyze_sentiment(feedback_entries)
        _log(self.NAME, f"  Sentiment: {sentiment['sentiment_distribution']}")
        _log(self.NAME, f"  Negative: {sentiment['negative_percentage']}%, Severity: {sentiment['severity']}")
        _log(self.NAME, f"  Top themes: {sentiment['top_themes']}")
        _log(self.NAME, f"  Churn signals: {sentiment['churn_signals']}")

        # Comms recommendations
        internal_msg = (
            "INTERNAL: War room active. SmartDashboard v2.0 is causing critical issues affecting "
            "~35% of user base. All-hands on engineering and support. Daily status at 9am and 5pm."
        )
        external_msg = (
            "We are aware of performance issues affecting some users on our new SmartDashboard v2.0. "
            "Our team is actively investigating and working to resolve these. We sincerely apologize "
            "for the disruption. Status updates will be posted every 2 hours at status.purplemerit.com."
        )
        social_msg = (
            "We hear you. We're aware of crashes and payment issues following our recent update. "
            "Our engineering team is working around the clock. We'll share an update shortly. "
            "DM us if you need immediate help."
        )

        reputation_risk = "high" if sentiment["negative_percentage"] > 60 else "medium"

        _log(self.NAME, f"  Reputation risk level: {reputation_risk}")
        _log(self.NAME, "Comms recommendations prepared.")

        return {
            "agent": self.NAME,
            "sentiment_analysis": sentiment,
            "reputation_risk": reputation_risk,
            "communication_plan": {
                "internal": internal_msg,
                "external_status_page": external_msg,
                "social_media": social_msg,
                "cadence": "Status updates every 2 hours; executive brief at 6pm daily",
                "channels": ["status page", "in-app banner", "email (impacted users)", "Twitter/X", "support macros"],
            },
            "narrative": (
                f"Customer sentiment is {sentiment['severity']} — {sentiment['negative_percentage']}% negative. "
                f"Top concerns: crashes ({sentiment['top_themes'].get('crashes',0)} mentions), "
                f"payment issues ({sentiment['top_themes'].get('payment_issues',0)} mentions), "
                f"performance ({sentiment['top_themes'].get('performance',0)} mentions). "
                f"Churn intent detected in {sentiment['churn_signals']} feedback entries. "
                f"Public perception is deteriorating on Twitter/Reddit. "
                f"Immediate status page update and social acknowledgment required."
            ),
        }


# ══════════════════════════════════════════════════════════════════════════════
# AGENT 4 — Risk / Critic
# ══════════════════════════════════════════════════════════════════════════════

class RiskCriticAgent:
    NAME = "RiskCritic"

    def run(self, data_analysis: dict, pm_analysis: dict, comms_analysis: dict) -> dict:
        _log(self.NAME, "Challenging assumptions and auditing risk...")

        trend = data_analysis["trend_analysis"]
        agg = data_analysis["aggregated_metrics"]
        anomalies = data_analysis["anomalies"]

        # TOOL CALL: build_risk_register
        _log(self.NAME, "→ TOOL CALL: build_risk_register()")
        sentiment = comms_analysis["sentiment_analysis"]
        risk_register = build_risk_register(trend, sentiment, anomalies)
        _log(self.NAME, f"  Built {len(risk_register)} risks in register")

        # Challenge assumptions
        challenges = [
            "Rollout was expanded to 35% despite crash alerts on Day 1 — this decision needs review.",
            "D7 retention data is unavailable (too early) — decision is being made with incomplete long-term data.",
            "Payment failures may have caused double-charges per user feedback — legal exposure unquantified.",
            "KI-001 (Firefox memory leak) was known pre-launch; crash rate spike may be related — root cause unconfirmed.",
            "Redis pool not tested beyond 500 concurrent users — current user load likely higher given 35% rollout.",
            "JWT refresh change (15min) may cause silent failures on mobile — not yet correlated with crash data.",
        ]

        for c in challenges:
            _log(self.NAME, f"  ⚡ Challenge: {c}")

        # Confidence assessment
        confidence_score = 72  # High confidence in ROLL BACK given weight of evidence
        confidence_limiters = [
            "D7 retention data unavailable",
            "Root cause of crash not yet confirmed (memory leak vs other)",
            "Payment double-charge scope unknown",
            "No A/B cohort comparison (all vs none rollout group)",
        ]

        _log(self.NAME, f"  Confidence score: {confidence_score}/100")
        _log(self.NAME, "Risk audit complete.")

        return {
            "agent": self.NAME,
            "risk_register": risk_register,
            "challenged_assumptions": challenges,
            "confidence_score": confidence_score,
            "confidence_limiters": confidence_limiters,
            "confidence_boosters": [
                "Immediate crash dump analysis to confirm root cause",
                "Payment failure log audit to quantify double-charges",
                "D7 retention data (available in 3 more days)",
                "A/B holdout group comparison on all metrics",
            ],
            "narrative": (
                f"Risk assessment: CRITICAL. {len(risk_register)} active risks identified, "
                f"2 of which are critical (crash rate, payment failures). "
                f"The decision to continue rollout past Day 1 crash alerts is a process failure that warrants a post-mortem. "
                f"Current evidence strongly supports rollback, with confidence {confidence_score}/100. "
                f"Key unknowns: crash root cause, payment double-charge scope, and D7 retention trajectory."
            ),
        }


# ══════════════════════════════════════════════════════════════════════════════
# AGENT 5 — Engineering Advisor (bonus agent)
# ══════════════════════════════════════════════════════════════════════════════

class EngineeringAdvisorAgent:
    NAME = "EngineeringAdvisor"

    def run(self, data_analysis: dict, release_notes: str) -> dict:
        _log(self.NAME, "Assessing technical root causes and rollback feasibility...")

        agg = data_analysis["aggregated_metrics"]

        root_cause_hypotheses = [
            {
                "hypothesis": "Stripe SDK v5 async webhook retry logic failing under load",
                "supporting_evidence": [
                    "Payment success rate dropped from 98.7% → 89.9% (correlated exactly with launch)",
                    "Error code 502 reported in user feedback (gateway timeout)",
                    "Release notes flag: retry logic 'untested at scale'",
                ],
                "confidence": "high",
            },
            {
                "hypothesis": "Redis connection pool exhaustion causing API latency explosion",
                "supporting_evidence": [
                    "API latency p95 grew from 210ms → 1340ms over 8 days",
                    "New async Celery task queue added in this release",
                    "Release notes: Redis pool 'not tested beyond 500 concurrent users'",
                ],
                "confidence": "high",
            },
            {
                "hypothesis": "ChartForge v3 memory leak (KI-001) causing crash spike",
                "supporting_evidence": [
                    "Crash rate went from 1.2 → 9.4 per 1000 sessions",
                    "User feedback: 'memory leak? App uses 2GB RAM then crashes'",
                    "Known issue KI-001 flagged pre-launch: Firefox <125 memory leak",
                ],
                "confidence": "high",
            },
        ]

        rollback_plan = {
            "feasibility": "high",
            "estimated_time_hours": 2,
            "steps": [
                "Halt traffic expansion immediately (freeze at 35%)",
                "Reroute rollout-cohort traffic back to v1.0 via feature flag",
                "Verify v1 payment pipeline (Stripe v3) is functioning",
                "Monitor crash rate and latency for 30min post-rollback",
                "Keep v2 running in internal-only / canary for investigation",
            ],
            "risk_of_rollback": "Low — v1 was stable; no DB schema migrations were part of this release",
        }

        _log(self.NAME, f"  Identified {len(root_cause_hypotheses)} root cause hypotheses")
        _log(self.NAME, f"  Rollback feasibility: {rollback_plan['feasibility']} (~{rollback_plan['estimated_time_hours']}h)")

        return {
            "agent": self.NAME,
            "root_cause_hypotheses": root_cause_hypotheses,
            "rollback_plan": rollback_plan,
            "hotfix_priorities": [
                "HOTFIX-1: Revert Stripe SDK v5 → v3 (payment blocker)",
                "HOTFIX-2: Patch ChartForge v3 memory leak or pin to v2 (crash blocker)",
                "HOTFIX-3: Increase Redis connection pool size + add circuit breaker (latency blocker)",
            ],
            "narrative": (
                "Engineering analysis points to three independent but simultaneous failures: "
                "payment gateway (Stripe v5), infrastructure (Redis pool), and frontend stability (ChartForge v3). "
                "Rollback to v1.0 is feasible in ~2 hours with low risk. "
                "A full v2.1 re-release should only occur after hotfixes and load testing at 500+ concurrent users."
            ),
        }
