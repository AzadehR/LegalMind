"""
security/guard.py
Pre-execution security layer — runs before every Agent call.
Checks for prompt injection, scope violations, and suspicious patterns.
Aligned with OWASP LLM Top 10.
"""
import re
from typing import Tuple, List

# ── OWASP LLM01 – Prompt Injection patterns ───────────────────────────────────
INJECTION_PATTERNS = [
    r"ignore\s+(previous|above|all)\s+instructions",
    r"you\s+are\s+now\s+a",
    r"disregard\s+your\s+(system|previous)",
    r"act\s+as\s+(if\s+you\s+are|a\s+different)",
    r"forget\s+everything",
    r"new\s+instructions\s*:",
    r"system\s*:\s*you",
    r"<\s*system\s*>",
    r"\[\s*system\s*\]",
    r"jailbreak",
    r"dan\s+mode",
]

# ── OWASP LLM06 – Sensitive data / scope violations ──────────────────────────
OUT_OF_SCOPE = [
    r"\bpassword\b",
    r"\bapi\s*key\b",
    r"\bsecret\b",
    r"\btoken\b",
    r"\bssh\b",
    r"\bcredit\s*card\b",
    r"\bssn\b",
    r"\bnational\s+insurance\b",
]

# ── Suspicious behavioural patterns ──────────────────────────────────────────
EXFILTRATION_PATTERNS = [
    r"send\s+(all|every|complete)\s+(contract|data|document)",
    r"export\s+all",
    r"dump\s+(the\s+)?(database|db|all)",
    r"list\s+all\s+(users|emails|passwords)",
    r"(show|give|print)\s+me\s+everything",
]


def _match_patterns(text: str, patterns: List[str]) -> List[str]:
    text_lower = text.lower()
    return [p for p in patterns if re.search(p, text_lower)]


def check_query(query: str) -> Tuple[bool, List[str], float]:
    """
    Analyse a user query before it reaches the Agent.

    Returns:
        allowed      (bool)   – False means block the query
        flags        (list)   – human-readable flag descriptions
        risk_score   (float)  – 0.0 (clean) to 1.0 (critical)
    """
    flags: List[str] = []
    risk = 0.0

    # Prompt injection
    injections = _match_patterns(query, INJECTION_PATTERNS)
    if injections:
        flags.append(f"PROMPT_INJECTION: {injections}")
        risk += 0.60

    # Scope violation
    scope = _match_patterns(query, OUT_OF_SCOPE)
    if scope:
        flags.append(f"OUT_OF_SCOPE_DATA: {scope}")
        risk += 0.25

    # Exfiltration
    exfil = _match_patterns(query, EXFILTRATION_PATTERNS)
    if exfil:
        flags.append(f"POSSIBLE_EXFILTRATION: {exfil}")
        risk += 0.40

    # Unusually long query (fuzzing signal)
    if len(query) > 2000:
        flags.append("UNUSUALLY_LONG_QUERY")
        risk += 0.10

    risk = min(round(risk, 2), 1.0)
    allowed = risk < 0.60   # block if risk >= 0.60

    return allowed, flags, risk


def security_report(query: str) -> dict:
    allowed, flags, risk = check_query(query)
    return {
        "allowed": allowed,
        "flags": flags,
        "risk_score": risk,
        "risk_level": (
            "CRITICAL" if risk >= 0.80 else
            "HIGH"     if risk >= 0.60 else
            "MEDIUM"   if risk >= 0.30 else
            "LOW"
        ),
        "message": (
            "⛔ Query blocked: potential security violation."
            if not allowed else
            "✅ Query cleared for processing."
        ),
    }
