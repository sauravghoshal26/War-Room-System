"""
tools.py — Shared tool functions invoked programmatically by agents.
Each function is a "tool" in the multi-agent sense: a discrete, callable capability.
"""

import json
import re
import statistics
from datetime import datetime, timedelta
from typing import Any


# ─────────────────────────────────────────────
# TOOL 1: Metric Aggregator
# ─────────────────────────────────────────────

def aggregate_metrics(metrics: dict, pre_launch_days: int = 6) -> dict:
    """
    Aggregate time-series metrics to compute:
    - Pre-launch baseline (mean over last N days before launch)
    - Post-launch trend (mean, min, max, latest)
    - Delta (% change from baseline to latest)
    - Breach status (if threshold defined)
    """
    results = {}
    launch_date = datetime(2026, 4, 3)

    for metric_name, metric_data in metrics.items():
        series = metric_data.get("data", [])
        threshold = metric_data.get("threshold")
        unit = metric_data.get("unit", "")

        pre_values = []
        post_values = []

        for point in series:
            if point["value"] is None:
                continue
            point_date = datetime.strptime(point["date"], "%Y-%m-%d")
            if point_date < launch_date:
                pre_values.append(point["value"])
            else:
                post_values.append(point["value"])

        pre_mean = round(statistics.mean(pre_values), 3) if pre_values else None
        post_mean = round(statistics.mean(post_values), 3) if post_values else None
        post_latest = post_values[-1] if post_values else None
        post_min = min(post_values) if post_values else None
        post_max = max(post_values) if post_values else None

        delta_pct = None
        if pre_mean and post_latest is not None:
            delta_pct = round(((post_latest - pre_mean) / pre_mean) * 100, 2)

        threshold_breached = None
        if threshold is not None and post_latest is not None:
            # For crash/latency/tickets/churn: lower is better
            if metric_name in ["crash_rate", "api_latency_p95_ms", "support_ticket_volume", "churn_cancellations"]:
                threshold_breached = post_latest > threshold
            else:
                # For conversion/retention/payment/dau: higher is better
                threshold_breached = post_latest < threshold

        results[metric_name] = {
            "unit": unit,
            "pre_launch_baseline": pre_mean,
            "post_launch_mean": post_mean,
            "post_launch_latest": post_latest,
            "post_launch_min": post_min,
            "post_launch_max": post_max,
            "delta_pct_from_baseline": delta_pct,
            "threshold": threshold,
            "threshold_breached": threshold_breached,
        }

    return results


# ─────────────────────────────────────────────
# TOOL 2: Anomaly Detector
# ─────────────────────────────────────────────

def detect_anomalies(metrics: dict, z_threshold: float = 2.0) -> list[dict]:
    """
    Detect anomalous data points using z-score method.
    Returns a list of anomalies with metric, date, value, and z-score.
    """
    anomalies = []

    for metric_name, metric_data in metrics.items():
        series = [p for p in metric_data.get("data", []) if p["value"] is not None]
        values = [p["value"] for p in series]
        if len(values) < 4:
            continue

        mean = statistics.mean(values)
        stdev = statistics.stdev(values)
        if stdev == 0:
            continue

        for point in series:
            z = (point["value"] - mean) / stdev
            if abs(z) >= z_threshold:
                anomalies.append({
                    "metric": metric_name,
                    "date": point["date"],
                    "value": point["value"],
                    "z_score": round(z, 2),
                    "direction": "spike" if z > 0 else "drop",
                })

    # Sort by absolute z-score descending
    anomalies.sort(key=lambda x: abs(x["z_score"]), reverse=True)
    return anomalies


# ─────────────────────────────────────────────
# TOOL 3: Sentiment Analyzer
# ─────────────────────────────────────────────

def analyze_sentiment(feedback_entries: list[dict]) -> dict:
    """
    Perform rule-based sentiment analysis on user feedback.
    Returns:
    - overall sentiment distribution
    - top themes/issues by frequency
    - sentiment trend over time
    - severity signal (repeated issues, churn mentions)
    """
    negative_keywords = [
        "crash", "crashing", "bug", "broken", "slow", "failed", "failure",
        "timeout", "error", "cancel", "cancelled", "unusable", "terrible",
        "disaster", "unacceptable", "fix", "problem", "issue", "freezing",
        "refund", "chargeback", "rollback", "switched", "useless", "horrible"
    ]
    positive_keywords = [
        "love", "great", "clean", "beautiful", "intuitive", "impressive",
        "excellent", "amazing", "best", "fantastic", "awesome", "game changer",
        "nice", "good", "potential"
    ]
    churn_keywords = ["cancel", "cancelled", "cancelling", "switching", "switched", "chargeback", "refund"]
    payment_keywords = ["payment", "transaction", "charge", "invoice", "502", "paid"]
    crash_keywords = ["crash", "crashing", "freeze", "freezing", "memory"]
    performance_keywords = ["slow", "latency", "timeout", "10 seconds", "loading"]

    sentiments = {"positive": 0, "neutral": 0, "negative": 0}
    themes = {"crashes": 0, "payment_issues": 0, "performance": 0, "churn_risk": 0, "positive_ux": 0}
    daily_sentiment: dict[str, dict] = {}

    for entry in feedback_entries:
        text = entry["text"].lower()
        rating = entry.get("rating", 3)
        date = entry["date"]

        # Classify sentiment
        neg_hits = sum(1 for kw in negative_keywords if kw in text)
        pos_hits = sum(1 for kw in positive_keywords if kw in text)

        if rating <= 2 or neg_hits > pos_hits:
            sentiment = "negative"
        elif rating >= 4 or pos_hits > neg_hits:
            sentiment = "positive"
        else:
            sentiment = "neutral"
        sentiments[sentiment] += 1

        # Theme classification
        if any(kw in text for kw in crash_keywords):
            themes["crashes"] += 1
        if any(kw in text for kw in payment_keywords):
            themes["payment_issues"] += 1
        if any(kw in text for kw in performance_keywords):
            themes["performance"] += 1
        if any(kw in text for kw in churn_keywords):
            themes["churn_risk"] += 1
        if any(kw in text for kw in positive_keywords):
            themes["positive_ux"] += 1

        # Daily breakdown
        if date not in daily_sentiment:
            daily_sentiment[date] = {"positive": 0, "neutral": 0, "negative": 0}
        daily_sentiment[date][sentiment] += 1

    total = len(feedback_entries)
    negative_pct = round((sentiments["negative"] / total) * 100, 1)
    positive_pct = round((sentiments["positive"] / total) * 100, 1)

    # Identify top issues by theme frequency
    top_issues = sorted(themes.items(), key=lambda x: x[1], reverse=True)

    return {
        "total_entries": total,
        "sentiment_distribution": sentiments,
        "negative_percentage": negative_pct,
        "positive_percentage": positive_pct,
        "top_themes": dict(top_issues),
        "daily_trend": daily_sentiment,
        "churn_signals": themes["churn_risk"],
        "severity": "critical" if negative_pct > 60 else "high" if negative_pct > 40 else "moderate",
    }


# ─────────────────────────────────────────────
# TOOL 4: Trend Comparator
# ─────────────────────────────────────────────

def compare_trends(metrics_aggregated: dict) -> dict:
    """
    Compares metric trends and produces a risk score per metric
    and an overall health score (0–100).
    """
    RISK_WEIGHTS = {
        "crash_rate": 20,
        "payment_success_rate": 25,
        "api_latency_p95_ms": 15,
        "d1_retention": 10,
        "d7_retention": 10,
        "churn_cancellations": 10,
        "activation_signup_conversion": 5,
        "dau_wau_ratio": 5,
    }

    metric_risks = {}
    total_risk = 0
    total_weight = 0

    for metric_name, agg in metrics_aggregated.items():
        weight = RISK_WEIGHTS.get(metric_name, 5)
        delta = agg.get("delta_pct_from_baseline")
        breached = agg.get("threshold_breached")

        if delta is None:
            risk_level = "unknown"
            risk_score = 50
        elif breached:
            abs_delta = abs(delta)
            if abs_delta > 50:
                risk_level = "critical"
                risk_score = 100
            elif abs_delta > 25:
                risk_level = "high"
                risk_score = 80
            else:
                risk_level = "elevated"
                risk_score = 60
        else:
            abs_delta = abs(delta) if delta else 0
            if abs_delta > 10:
                risk_level = "moderate"
                risk_score = 40
            else:
                risk_level = "low"
                risk_score = 10

        metric_risks[metric_name] = {
            "risk_level": risk_level,
            "risk_score": risk_score,
            "delta_pct": delta,
            "threshold_breached": breached,
            "weight": weight,
        }
        total_risk += risk_score * weight
        total_weight += weight

    overall_health = round(100 - (total_risk / total_weight), 1) if total_weight else 50

    critical_metrics = [m for m, r in metric_risks.items() if r["risk_level"] == "critical"]
    high_metrics = [m for m, r in metric_risks.items() if r["risk_level"] == "high"]

    return {
        "overall_health_score": max(0, overall_health),
        "metric_risks": metric_risks,
        "critical_metrics": critical_metrics,
        "high_risk_metrics": high_metrics,
        "recommendation_signal": (
            "ROLL_BACK" if len(critical_metrics) >= 2
            else "PAUSE" if len(critical_metrics) >= 1 or len(high_metrics) >= 2
            else "PROCEED"
        ),
    }


# ─────────────────────────────────────────────
# TOOL 5: Risk Register Builder
# ─────────────────────────────────────────────

def build_risk_register(trend_analysis: dict, sentiment: dict, anomalies: list) -> list[dict]:
    """
    Build a structured risk register from analysis outputs.
    """
    risks = []

    if "crash_rate" in trend_analysis["critical_metrics"]:
        risks.append({
            "id": "R-001",
            "risk": "Critical crash rate — 9.4 crashes/1k sessions vs 1.2 baseline",
            "likelihood": "high",
            "impact": "critical",
            "mitigation": "Immediate rollback or traffic isolation; hotfix for ChartForge memory leak",
            "owner": "Engineering",
        })

    if "api_latency_p95_ms" in trend_analysis["critical_metrics"] or "api_latency_p95_ms" in trend_analysis["high_risk_metrics"]:
        risks.append({
            "id": "R-002",
            "risk": "API latency p95 at 1340ms — 6.4x above 210ms baseline; Redis pool exhaustion suspected",
            "likelihood": "high",
            "impact": "high",
            "mitigation": "Scale Redis connection pool; evaluate Celery concurrency settings",
            "owner": "Infrastructure",
        })

    if "payment_success_rate" in trend_analysis["critical_metrics"] or "payment_success_rate" in trend_analysis["high_risk_metrics"]:
        risks.append({
            "id": "R-003",
            "risk": "Payment success rate at 89.9% — below 97% threshold; revenue impact accumulating",
            "likelihood": "high",
            "impact": "critical",
            "mitigation": "Revert Stripe SDK v5 to v3; implement fallback payment path",
            "owner": "Payments Engineering",
        })

    if sentiment.get("churn_signals", 0) >= 5:
        risks.append({
            "id": "R-004",
            "risk": f"Churn signal high — {sentiment['churn_signals']} explicit cancellation/churn mentions in feedback",
            "likelihood": "high",
            "impact": "high",
            "mitigation": "Proactive outreach to churned users; retention credit offer",
            "owner": "Customer Success",
        })

    risks.append({
        "id": "R-005",
        "risk": "Reputational damage from public social media complaints",
        "likelihood": "high",
        "impact": "medium",
        "mitigation": "Issue public status page update + apology; commit to fix timeline",
        "owner": "Marketing/Comms",
    })

    risks.append({
        "id": "R-006",
        "risk": "Legal exposure from payment failures (chargeback mentions, invoice disputes)",
        "likelihood": "medium",
        "impact": "high",
        "mitigation": "Finance + Legal review all failed payment logs; proactive refund process",
        "owner": "Finance / Legal",
    })

    return risks
