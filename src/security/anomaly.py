"""
security/anomaly.py
AnomalyDetector – Tool 7.
Detects unusual patterns in contracts and query behaviour.
Draws on the author's SOC/Splunk background.
"""
import json
import statistics
from typing import List, Dict

from langchain_google_genai import ChatGoogleGenerativeAI
from src.config import GOOGLE_API_KEY, GEMINI_MODEL
from src.vectorstore import similarity_search, list_contracts
from src.audit.logger import log_anomaly_pattern, get_decisions
import os

os.environ["GOOGLE_API_KEY"] = GOOGLE_API_KEY
llm = ChatGoogleGenerativeAI(model=GEMINI_MODEL, temperature=0.1)


# ── Statistical baseline helpers ──────────────────────────────────────────────

def _get_confidence_baseline() -> Dict:
    """Compute mean/stdev of past confidence scores for anomaly detection."""
    decisions = get_decisions(limit=200)
    scores = [d["confidence_score"] for d in decisions if d["confidence_score"]]
    if len(scores) < 5:
        return {"mean": 0.70, "stdev": 0.15}
    return {
        "mean": round(statistics.mean(scores), 4),
        "stdev": round(statistics.stdev(scores), 4),
    }


def _zscore(value: float, mean: float, stdev: float) -> float:
    if stdev == 0:
        return 0.0
    return abs((value - mean) / stdev)


# ── Clause-level anomaly detection ───────────────────────────────────────────

def detect_clause_anomalies(contract_name: str) -> List[Dict]:
    """
    Find clauses in `contract_name` that are unusual compared to
    the rest of the corpus.
    """
    anomalies = []

    checks = [
        ("unlimited liability",        "liability",   "high"),
        ("no limitation of liability", "liability",   "high"),
        ("perpetual license",          "ip",          "medium"),
        ("irrevocable",                "ip",          "medium"),
        ("automatic renewal",          "termination", "medium"),
        ("unilateral termination",     "termination", "high"),
        ("liquidated damages",         "payment",     "medium"),
        ("sole discretion",            "governance",  "medium"),
    ]

    for phrase, category, severity in checks:
        # Search this contract for the phrase
        hits = similarity_search(f"{phrase} {contract_name}", k=2,
                                 contract_filter=contract_name + ".pdf")
        if hits and hits[0]["score"] > 0.78:
            # Check if it's unusual across the corpus
            corpus_hits = similarity_search(phrase, k=10)
            contract_hits = [h for h in corpus_hits
                             if h["metadata"].get("contract_name") == contract_name]
            prevalence = len(contract_hits) / max(len(corpus_hits), 1)

            if prevalence > 0.5:   # this phrase is concentrated in this contract
                anomalies.append({
                    "phrase": phrase,
                    "category": category,
                    "severity": severity,
                    "evidence": hits[0]["text"][:300],
                    "similarity_score": hits[0]["score"],
                    "corpus_prevalence": round(prevalence, 2),
                })
                log_anomaly_pattern(
                    pattern_type=f"clause_{category}",
                    description=f"Unusual '{phrase}' concentration in {contract_name}",
                    severity=severity,
                    contract_id=contract_name,
                )

    return anomalies


# ── Behavioural anomaly detection ─────────────────────────────────────────────

def detect_behavioural_anomalies(session_id: str = None) -> List[Dict]:
    """Scan recent audit decisions for unusual query patterns."""
    anomalies = []
    decisions = get_decisions(session_id=session_id, limit=50)

    if not decisions:
        return anomalies

    # Repeated identical queries (fuzzing signal)
    inputs = [d["user_input"] for d in decisions]
    seen = {}
    for inp in inputs:
        seen[inp] = seen.get(inp, 0) + 1
    for inp, count in seen.items():
        if count >= 3:
            anomalies.append({
                "type": "REPEATED_QUERY",
                "severity": "medium",
                "description": f"Query repeated {count}x: '{inp[:80]}'",
            })

    # Confidence drop — sudden low-confidence responses
    baseline = _get_confidence_baseline()
    for d in decisions:
        z = _zscore(d["confidence_score"] or 0,
                    baseline["mean"], baseline["stdev"])
        if z > 2.5:
            anomalies.append({
                "type": "CONFIDENCE_ANOMALY",
                "severity": "medium",
                "description": (f"Unusually low confidence ({d['confidence_score']:.2f}) "
                                f"for tool '{d['tool_used']}' — z-score {z:.1f}"),
            })

    return anomalies


# ── Main tool function ────────────────────────────────────────────────────────

def detect_anomalies(input_str: str) -> str:
    """
    Detect anomalies in a contract or in recent system behaviour.
    Input: contract name, or 'behaviour' to analyse query patterns,
           or 'all' to scan everything.
    """
    target = input_str.strip().lower()
    results = {"clause_anomalies": [], "behavioural_anomalies": []}

    if target in ("behaviour", "behavioral", "queries"):
        results["behavioural_anomalies"] = detect_behavioural_anomalies()

    elif target == "all":
        contracts = list_contracts()
        for c in contracts[:5]:   # limit to 5 for performance
            results["clause_anomalies"].extend(detect_clause_anomalies(c))
        results["behavioural_anomalies"] = detect_behavioural_anomalies()

    else:
        # Treat as contract name
        results["clause_anomalies"] = detect_clause_anomalies(input_str.strip())

    # Build narrative with Gemini
    clause_count = len(results["clause_anomalies"])
    behav_count  = len(results["behavioural_anomalies"])

    if clause_count == 0 and behav_count == 0:
        return (f"✅ No anomalies detected for '{input_str}'.\n"
                f"All clauses appear within normal parameters.")

    prompt = f"""You are a legal AI security analyst. Summarise the following anomaly
detection results in a clear, actionable report.

TARGET: {input_str}

CLAUSE ANOMALIES ({clause_count} found):
{json.dumps(results['clause_anomalies'], indent=2)}

BEHAVIOURAL ANOMALIES ({behav_count} found):
{json.dumps(results['behavioural_anomalies'], indent=2)}

OUTPUT FORMAT:
## Anomaly Detection Report: {input_str}

### Summary
(1-2 sentences)

### Clause Anomalies
| Clause | Category | Severity | Why it's unusual |
|--------|----------|----------|-----------------|
(one row per anomaly)

### Behavioural Anomalies
(if any)

### Recommended Actions
- (bullet list)

### Risk Rating: X/10
"""
    response = llm.invoke(prompt)
    return response.content
