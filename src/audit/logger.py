"""
audit/logger.py
Persists every Agent action, its evidence chunks, confidence score,
and security flags to SQLite.
"""
import json
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional

DB_PATH = Path(__file__).resolve().parent.parent.parent / "data" / "legalmind.db"


def _conn() -> sqlite3.Connection:
    c = sqlite3.connect(str(DB_PATH), check_same_thread=False)
    c.row_factory = sqlite3.Row
    return c


def init_audit_tables():
    with _conn() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS audit_sessions (
            id              TEXT PRIMARY KEY,
            started_at      TEXT DEFAULT (datetime('now')),
            ended_at        TEXT,
            total_queries   INTEGER DEFAULT 0,
            anomaly_flags   INTEGER DEFAULT 0,
            reviewed_by     TEXT,
            reviewed_at     TEXT
        );

        CREATE TABLE IF NOT EXISTS audit_decisions (
            id                  INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id          TEXT,
            timestamp           TEXT DEFAULT (datetime('now')),
            tool_used           TEXT,
            user_input          TEXT,
            output_summary      TEXT,
            evidence_chunks     TEXT,   -- JSON
            confidence_score    REAL,
            confidence_level    TEXT,
            confidence_breakdown TEXT,  -- JSON
            security_flags      TEXT,   -- JSON
            anomaly_score       REAL DEFAULT 0.0,
            requires_review     INTEGER DEFAULT 0,
            human_verdict       TEXT,   -- verified | disputed | pending
            human_notes         TEXT,
            reviewed_by         TEXT,
            reviewed_at         TEXT,
            FOREIGN KEY (session_id) REFERENCES audit_sessions(id)
        );

        CREATE TABLE IF NOT EXISTS anomaly_patterns (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            pattern_type    TEXT,
            description     TEXT,
            severity        TEXT,   -- low | medium | high | critical
            first_seen      TEXT DEFAULT (datetime('now')),
            last_seen       TEXT DEFAULT (datetime('now')),
            frequency       INTEGER DEFAULT 1,
            contract_ids    TEXT,   -- JSON list
            session_ids     TEXT    -- JSON list
        );
        """)


# ── Session management ────────────────────────────────────────────────────────

def start_session(session_id: str):
    with _conn() as c:
        c.execute(
            "INSERT OR IGNORE INTO audit_sessions (id) VALUES (?)",
            (session_id,)
        )


def end_session(session_id: str):
    with _conn() as c:
        c.execute(
            "UPDATE audit_sessions SET ended_at=datetime('now') WHERE id=?",
            (session_id,)
        )


# ── Decision logging ──────────────────────────────────────────────────────────

def log_decision(
    session_id: str,
    tool_used: str,
    user_input: str,
    output_summary: str,
    evidence_chunks: List[Dict],
    confidence: Dict,
    security_flags: List[str],
    anomaly_score: float = 0.0,
) -> int:
    """Log one agent decision. Returns the new record ID."""
    with _conn() as c:
        cur = c.execute(
            """INSERT INTO audit_decisions
               (session_id, tool_used, user_input, output_summary,
                evidence_chunks, confidence_score, confidence_level,
                confidence_breakdown, security_flags, anomaly_score, requires_review)
               VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
            (
                session_id,
                tool_used,
                user_input[:500],
                output_summary[:800],
                json.dumps(evidence_chunks),
                confidence.get("overall", 0.0),
                confidence.get("level", "UNKNOWN"),
                json.dumps(confidence.get("breakdown", {})),
                json.dumps(security_flags),
                anomaly_score,
                int(confidence.get("requires_review", False)),
            ),
        )
        # bump session counter
        c.execute(
            "UPDATE audit_sessions SET total_queries=total_queries+1 WHERE id=?",
            (session_id,)
        )
        if security_flags or anomaly_score > 0.5:
            c.execute(
                "UPDATE audit_sessions SET anomaly_flags=anomaly_flags+1 WHERE id=?",
                (session_id,)
            )
        return cur.lastrowid


def submit_human_review(
    decision_id: int,
    verdict: str,          # "verified" | "disputed"
    reviewer: str,
    notes: str = "",
):
    with _conn() as c:
        c.execute(
            """UPDATE audit_decisions
               SET human_verdict=?, reviewed_by=?, human_notes=?,
                   reviewed_at=datetime('now'), requires_review=0
               WHERE id=?""",
            (verdict, reviewer, notes, decision_id),
        )


# ── Query helpers ─────────────────────────────────────────────────────────────

def get_decisions(session_id: Optional[str] = None,
                  requires_review: bool = False,
                  limit: int = 100) -> List[sqlite3.Row]:
    with _conn() as c:
        if session_id:
            return c.execute(
                "SELECT * FROM audit_decisions WHERE session_id=? ORDER BY timestamp DESC LIMIT ?",
                (session_id, limit)
            ).fetchall()
        if requires_review:
            return c.execute(
                "SELECT * FROM audit_decisions WHERE requires_review=1 ORDER BY timestamp DESC LIMIT ?",
                (limit,)
            ).fetchall()
        return c.execute(
            "SELECT * FROM audit_decisions ORDER BY timestamp DESC LIMIT ?",
            (limit,)
        ).fetchall()


def get_sessions(limit: int = 50) -> List[sqlite3.Row]:
    with _conn() as c:
        return c.execute(
            "SELECT * FROM audit_sessions ORDER BY started_at DESC LIMIT ?",
            (limit,)
        ).fetchall()


def get_confidence_stats() -> Dict:
    with _conn() as c:
        row = c.execute(
            """SELECT
               COUNT(*) as total,
               AVG(confidence_score) as avg_confidence,
               SUM(CASE WHEN confidence_level='HIGH'    THEN 1 ELSE 0 END) as high,
               SUM(CASE WHEN confidence_level='MEDIUM'  THEN 1 ELSE 0 END) as medium,
               SUM(CASE WHEN confidence_level='LOW'     THEN 1 ELSE 0 END) as low,
               SUM(CASE WHEN confidence_level='VERY LOW'THEN 1 ELSE 0 END) as very_low,
               SUM(requires_review) as pending_review
               FROM audit_decisions"""
        ).fetchone()
        return dict(row) if row else {}


def log_anomaly_pattern(pattern_type: str, description: str,
                        severity: str, contract_id: str = "",
                        session_id: str = ""):
    with _conn() as c:
        existing = c.execute(
            "SELECT id, frequency FROM anomaly_patterns WHERE pattern_type=? AND description=?",
            (pattern_type, description)
        ).fetchone()

        if existing:
            c.execute(
                """UPDATE anomaly_patterns
                   SET frequency=frequency+1, last_seen=datetime('now')
                   WHERE id=?""",
                (existing["id"],)
            )
        else:
            c.execute(
                """INSERT INTO anomaly_patterns
                   (pattern_type, description, severity, contract_ids, session_ids)
                   VALUES (?,?,?,?,?)""",
                (pattern_type, description, severity,
                 json.dumps([contract_id] if contract_id else []),
                 json.dumps([session_id] if session_id else []))
            )


def get_anomaly_patterns(severity: Optional[str] = None) -> List[sqlite3.Row]:
    with _conn() as c:
        if severity:
            return c.execute(
                "SELECT * FROM anomaly_patterns WHERE severity=? ORDER BY frequency DESC",
                (severity,)
            ).fetchall()
        return c.execute(
            "SELECT * FROM anomaly_patterns ORDER BY last_seen DESC"
        ).fetchall()
