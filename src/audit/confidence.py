"""
audit/confidence.py
Calculates confidence scores for every Agent decision.

Formula:
  confidence = (avg_similarity × 0.50) +
               (chunk_coverage  × 0.30) +
               (llm_consistency × 0.20)
"""
from typing import List


def calculate_confidence(chunks: List[dict],
                         tool_name: str = "",
                         llm_self_score: float = 0.75) -> dict:
    """
    chunks: list of {"text":..., "score": float, "metadata":...}
    tool_name: used to adjust expectations per tool type
    llm_self_score: 0-1, parsed from LLM output signals
    Returns a full breakdown dict.
    """
    if not chunks:
        return {
            "overall": 0.0,
            "level": "VERY LOW",
            "color": "#dc3545",
            "requires_review": True,
            "breakdown": {
                "avg_similarity": 0.0,
                "chunk_coverage": 0.0,
                "llm_consistency": llm_self_score,
            }
        }

    scores = [c.get("score", 0.0) for c in chunks]
    avg_sim = round(sum(scores) / len(scores), 4)

    # chunk_coverage: diversity of sources + quantity
    sources = {c.get("metadata", {}).get("contract_name", "unknown") for c in chunks}
    coverage = min(len(chunks) / 5.0, 1.0) * 0.7 + min(len(sources) / 3.0, 1.0) * 0.3
    coverage = round(coverage, 4)

    overall = round(
        avg_sim       * 0.50 +
        coverage      * 0.30 +
        llm_self_score * 0.20,
        4
    )

    if overall >= 0.85:
        level, color, requires_review = "HIGH",     "#28a745", False
    elif overall >= 0.65:
        level, color, requires_review = "MEDIUM",   "#ffc107", False
    elif overall >= 0.45:
        level, color, requires_review = "LOW",      "#fd7e14", True
    else:
        level, color, requires_review = "VERY LOW", "#dc3545", True

    return {
        "overall": overall,
        "level": level,
        "color": color,
        "requires_review": requires_review,
        "breakdown": {
            "avg_similarity":   avg_sim,
            "chunk_coverage":   coverage,
            "llm_consistency":  llm_self_score,
        }
    }


def parse_llm_confidence(text: str) -> float:
    """
    Heuristic: scan LLM output for confidence signals.
    Returns a 0-1 float.
    """
    text_lower = text.lower()
    high_signals = ["clearly", "definitively", "certainly", "strong evidence",
                    "explicitly states", "unambiguously", "clearly states"]
    low_signals  = ["unclear", "ambiguous", "may", "might", "possibly",
                    "insufficient", "not found", "cannot determine", "uncertain"]

    high_hits = sum(1 for s in high_signals if s in text_lower)
    low_hits  = sum(1 for s in low_signals  if s in text_lower)

    score = 0.75 + (high_hits * 0.05) - (low_hits * 0.08)
    return round(max(0.10, min(1.0, score)), 4)
