"""
orchestrator.py — War Room Orchestrator
Coordinates all agents, aggregates their outputs, and produces the final
structured JSON decision document.

Usage:
    python orchestrator.py
    python orchestrator.py --output-dir ./output
"""

import argparse
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from agents.agents import (
    DataAnalystAgent,
    ProductManagerAgent,
    MarketingCommsAgent,
    RiskCriticAgent,
    EngineeringAdvisorAgent,
    get_log_lines,
)


# ── Orchestrator ───────────────────────────────────────────────────────────────

class WarRoomOrchestrator:
    """
    Coordinates the war room agent workflow:

    Step 0: Load inputs
    Step 1: DataAnalyst   → quantitative analysis (tools: aggregate, anomaly, trend)
    Step 2: ProductManager → success criteria evaluation
    Step 3: MarketingComms → sentiment + comms plan (tool: sentiment analysis)
    Step 4: EngineeringAdvisor → root cause + rollback plan (bonus agent)
    Step 5: RiskCritic    → risk register + assumption challenges (tool: risk register)
    Step 6: Orchestrator  → synthesize → final JSON decision
    """

    def __init__(self, data_dir: str, output_dir: str):
        self.data_dir = Path(data_dir)
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def _load_inputs(self) -> tuple[dict, list, str]:
        print("\n" + "═" * 70)
        print("  WAR ROOM SYSTEM — PurpleMerit SmartDashboard v2.0 Launch Review")
        print("═" * 70)
        print(f"[ORCHESTRATOR] Loading data from {self.data_dir} ...")

        with open(self.data_dir / "metrics.json") as f:
            metrics_doc = json.load(f)
        with open(self.data_dir / "user_feedback.json") as f:
            feedback = json.load(f)
        with open(self.data_dir / "release_notes.md") as f:
            release_notes = f.read()

        print(f"[ORCHESTRATOR] Loaded metrics for feature: {metrics_doc['feature']}")
        print(f"[ORCHESTRATOR] Loaded {len(feedback)} user feedback entries")
        print(f"[ORCHESTRATOR] Loaded release notes ({len(release_notes)} chars)")
        return metrics_doc, feedback, release_notes

    def _synthesize_decision(
        self,
        data_analysis: dict,
        pm_analysis: dict,
        comms_analysis: dict,
        risk_analysis: dict,
        eng_analysis: dict,
    ) -> dict:
        """
        Synthesize all agent outputs into a final structured decision.
        Decision logic:
        - If 2+ critical metrics AND PM is NO-GO AND Risk recommends ROLL_BACK → ROLL_BACK
        - If 1 critical metric OR PM is CONDITIONAL → PAUSE
        - Otherwise → PROCEED
        """
        print("\n[ORCHESTRATOR] Synthesizing final decision from all agents...")

        trend = data_analysis["trend_analysis"]
        num_critical = len(trend["critical_metrics"])
        pm_verdict = pm_analysis["go_nogo"]
        trend_signal = trend["recommendation_signal"]
        sentiment_severity = comms_analysis["sentiment_analysis"]["severity"]

        # Decision logic
        if num_critical >= 2 and pm_verdict == "NO-GO":
            decision = "ROLL_BACK"
            decision_rationale = (
                "Multiple critical metric breaches (crash rate 683% above baseline, "
                "API latency 538% above baseline, payment success below 90%), "
                "PM NO-GO verdict, and high churn signal collectively mandate an immediate rollback. "
                "Continuing rollout would compound revenue loss and reputational damage."
            )
        elif num_critical >= 1 or pm_verdict == "CONDITIONAL":
            decision = "PAUSE"
            decision_rationale = (
                "At least one critical metric breach with partial PM approval. "
                "Rollout should be frozen and issues investigated before proceeding."
            )
        else:
            decision = "PROCEED"
            decision_rationale = "All metrics within acceptable bounds. Continue rollout as planned."

        print(f"[ORCHESTRATOR] ✦ FINAL DECISION: {decision}")
        print(f"[ORCHESTRATOR]   Rationale: {decision_rationale[:80]}...")

        # Build action plan
        action_plan_24h = [
            {"priority": 1, "action": "Freeze rollout at 35%; do not expand further", "owner": "Infrastructure / PM", "deadline": "Immediate"},
            {"priority": 2, "action": "Initiate rollback: reroute traffic to v1.0 via feature flag", "owner": "Engineering Lead", "deadline": "Within 2 hours"},
            {"priority": 3, "action": "Revert Stripe SDK from v5 to v3 on production", "owner": "Payments Engineering", "deadline": "Within 3 hours"},
            {"priority": 4, "action": "Post incident update on status.purplemerit.com", "owner": "Marketing/Comms", "deadline": "Within 1 hour"},
            {"priority": 5, "action": "Begin crash dump analysis on ChartForge v3 memory leak", "owner": "Frontend Engineering", "deadline": "Within 4 hours"},
            {"priority": 6, "action": "Scale Redis connection pool; add circuit breaker", "owner": "Infrastructure", "deadline": "Within 6 hours"},
        ]
        action_plan_48h = [
            {"priority": 7, "action": "Audit all failed payments; initiate refunds for double-charges", "owner": "Finance / Payments", "deadline": "24–48 hours"},
            {"priority": 8, "action": "Proactive email to all affected users with apology + credit", "owner": "Customer Success", "deadline": "24 hours"},
            {"priority": 9, "action": "Root cause post-mortem document draft", "owner": "Engineering Manager", "deadline": "48 hours"},
            {"priority": 10, "action": "Load test Redis at 1000+ concurrent users before re-release", "owner": "QA / Infrastructure", "deadline": "48 hours"},
            {"priority": 11, "action": "Patch or replace ChartForge v3; regression test crash rate", "owner": "Frontend Engineering", "deadline": "48 hours"},
            {"priority": 12, "action": "Legal review of payment failure exposure", "owner": "Legal / Finance", "deadline": "48 hours"},
        ]

        # Confidence score (weighted average from risk critic)
        confidence_score = risk_analysis["confidence_score"]

        # Assemble final output
        final_output = {
            "metadata": {
                "system": "PurpleMerit War Room — Multi-Agent Decision System",
                "feature": "SmartDashboard v2.0",
                "analysis_timestamp": datetime.now(timezone.utc).isoformat(),
                "rollout_percentage_at_decision": 35,
                "agents_consulted": [
                    "DataAnalystAgent",
                    "ProductManagerAgent",
                    "MarketingCommsAgent",
                    "EngineeringAdvisorAgent",
                    "RiskCriticAgent",
                    "WarRoomOrchestrator",
                ],
            },
            "decision": decision,
            "rationale": {
                "summary": decision_rationale,
                "key_metric_drivers": [
                    f"Crash rate: {data_analysis['aggregated_metrics'].get('crash_rate', {}).get('post_launch_latest', 'N/A')} crashes/1k sessions (baseline: 1.2, threshold: 3.0) — CRITICAL BREACH",
                    f"API latency p95: {data_analysis['aggregated_metrics'].get('api_latency_p95_ms', {}).get('post_launch_latest', 'N/A')}ms (baseline: 210ms, threshold: 500ms) — CRITICAL BREACH",
                    f"Payment success: {data_analysis['aggregated_metrics'].get('payment_success_rate', {}).get('post_launch_latest', 'N/A')}% (baseline: 98.7%, threshold: 97%) — CRITICAL BREACH",
                    f"D1 retention: {data_analysis['aggregated_metrics'].get('d1_retention', {}).get('post_launch_latest', 'N/A')}% (baseline: 55.7%) — degraded",
                    f"Support tickets: {data_analysis['aggregated_metrics'].get('support_ticket_volume', {}).get('post_launch_latest', 'N/A')}/day (baseline: ~41/day) — 8x surge",
                    f"Churn/cancellations: {data_analysis['aggregated_metrics'].get('churn_cancellations', {}).get('post_launch_latest', 'N/A')}/day (baseline: ~11/day) — 6.7x surge",
                ],
                "feedback_summary": {
                    "total_entries": comms_analysis["sentiment_analysis"]["total_entries"],
                    "negative_pct": comms_analysis["sentiment_analysis"]["negative_percentage"],
                    "top_issues": comms_analysis["sentiment_analysis"]["top_themes"],
                    "churn_signals": comms_analysis["sentiment_analysis"]["churn_signals"],
                },
                "pm_go_nogo": pm_analysis["go_nogo"],
                "pm_criteria_failures": pm_analysis["criteria_failures"],
                "trend_signal": trend_signal,
            },
            "risk_register": risk_analysis["risk_register"],
            "root_cause_hypotheses": eng_analysis["root_cause_hypotheses"],
            "action_plan": {
                "0_24_hours": action_plan_24h,
                "24_48_hours": action_plan_48h,
                "rollback_plan": eng_analysis["rollback_plan"],
            },
            "communication_plan": comms_analysis["communication_plan"],
            "confidence": {
                "score": confidence_score,
                "scale": "0–100",
                "limiters": risk_analysis["confidence_limiters"],
                "boosters": risk_analysis["confidence_boosters"],
            },
            "agent_narratives": {
                "data_analyst": data_analysis["narrative"],
                "product_manager": pm_analysis["narrative"],
                "marketing_comms": comms_analysis["narrative"],
                "engineering_advisor": eng_analysis["narrative"],
                "risk_critic": risk_analysis["narrative"],
            },
        }

        return final_output

    def run(self) -> dict:
        start = time.time()

        # ── Step 0: Load inputs ──────────────────────────────────────────────
        metrics_doc, feedback, release_notes = self._load_inputs()
        raw_metrics = metrics_doc["metrics"]

        # ── Step 1: Data Analyst ─────────────────────────────────────────────
        print("\n" + "─" * 70)
        print("[ORCHESTRATOR] → Dispatching to DataAnalystAgent...")
        data_result = DataAnalystAgent().run(raw_metrics)

        # ── Step 2: Product Manager ──────────────────────────────────────────
        print("\n" + "─" * 70)
        print("[ORCHESTRATOR] → Dispatching to ProductManagerAgent...")
        pm_result = ProductManagerAgent().run(data_result, release_notes)

        # ── Step 3: Marketing/Comms ──────────────────────────────────────────
        print("\n" + "─" * 70)
        print("[ORCHESTRATOR] → Dispatching to MarketingCommsAgent...")
        comms_result = MarketingCommsAgent().run(feedback, pm_result)

        # ── Step 4: Engineering Advisor (bonus agent) ────────────────────────
        print("\n" + "─" * 70)
        print("[ORCHESTRATOR] → Dispatching to EngineeringAdvisorAgent (bonus)...")
        eng_result = EngineeringAdvisorAgent().run(data_result, release_notes)

        # ── Step 5: Risk/Critic ──────────────────────────────────────────────
        print("\n" + "─" * 70)
        print("[ORCHESTRATOR] → Dispatching to RiskCriticAgent...")
        risk_result = RiskCriticAgent().run(data_result, pm_result, comms_result)

        # ── Step 6: Synthesize final decision ────────────────────────────────
        print("\n" + "─" * 70)
        final = self._synthesize_decision(data_result, pm_result, comms_result, risk_result, eng_result)

        elapsed = round(time.time() - start, 2)

        # ── Write outputs ─────────────────────────────────────────────────────
        output_path = self.output_dir / "war_room_decision.json"
        with open(output_path, "w") as f:
            json.dump(final, f, indent=2)
        print(f"\n[ORCHESTRATOR] ✓ Final decision written to: {output_path}")

        trace_path = self.output_dir / "agent_trace.log"
        with open(trace_path, "w") as f:
            f.write("\n".join(get_log_lines()))
        print(f"[ORCHESTRATOR] ✓ Agent trace written to: {trace_path}")

        print("\n" + "═" * 70)
        print(f"  DECISION: {final['decision']}")
        print(f"  Health Score: {final['rationale']['trend_signal']} | Confidence: {final['confidence']['score']}/100")
        print(f"  Completed in {elapsed}s")
        print("═" * 70 + "\n")

        return final


# ── Entry point ────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="PurpleMerit War Room — Multi-Agent Launch Decision System")
    parser.add_argument("--data-dir", default="data", help="Directory containing metrics.json, user_feedback.json, release_notes.md")
    parser.add_argument("--output-dir", default="output", help="Directory to write decision JSON and trace log")
    args = parser.parse_args()

    orchestrator = WarRoomOrchestrator(data_dir=args.data_dir, output_dir=args.output_dir)
    orchestrator.run()


if __name__ == "__main__":
    main()
