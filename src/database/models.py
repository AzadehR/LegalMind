"""
SQLite database models for contracts and payment milestones.
"""
import sqlite3
from pathlib import Path
from datetime import datetime
from typing import Optional

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "legalmind.db"


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Create all tables if they don't exist."""
    with get_conn() as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS contracts (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            title       TEXT NOT NULL,
            type        TEXT,
            party_a     TEXT,
            party_b     TEXT,
            start_date  TEXT,
            end_date    TEXT,
            file_path   TEXT,
            status      TEXT DEFAULT 'active',
            notes       TEXT,
            created_at  TEXT DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS payment_milestones (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            contract_id     INTEGER NOT NULL,
            phase_number    INTEGER,
            description     TEXT,
            amount          REAL,
            currency        TEXT DEFAULT 'GBP',
            due_date        TEXT,
            status          TEXT DEFAULT 'pending',
            -- status: pending | notified | approved | rejected | paid
            approved_by     TEXT,
            approved_at     TEXT,
            rejection_reason TEXT,
            notified_at     TEXT,
            created_at      TEXT DEFAULT (datetime('now')),
            FOREIGN KEY (contract_id) REFERENCES contracts(id)
        );

        CREATE TABLE IF NOT EXISTS approval_log (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            milestone_id    INTEGER NOT NULL,
            action          TEXT,   -- approved | rejected
            reviewer_email  TEXT,
            reason          TEXT,
            timestamp       TEXT DEFAULT (datetime('now')),
            FOREIGN KEY (milestone_id) REFERENCES payment_milestones(id)
        );
        """)
    print(f"[DB] Initialised at {DB_PATH}")


# ── Contract CRUD ─────────────────────────────────────────────────────────────

def insert_contract(title, contract_type, party_a, party_b,
                    start_date, end_date, file_path="", notes="") -> int:
    with get_conn() as conn:
        cur = conn.execute(
            """INSERT INTO contracts (title,type,party_a,party_b,start_date,end_date,file_path,notes)
               VALUES (?,?,?,?,?,?,?,?)""",
            (title, contract_type, party_a, party_b, start_date, end_date, file_path, notes)
        )
        return cur.lastrowid


def get_all_contracts():
    with get_conn() as conn:
        return conn.execute("SELECT * FROM contracts ORDER BY created_at DESC").fetchall()


def get_contract(contract_id: int):
    with get_conn() as conn:
        return conn.execute("SELECT * FROM contracts WHERE id=?", (contract_id,)).fetchone()


# ── Milestone CRUD ────────────────────────────────────────────────────────────

def insert_milestone(contract_id, phase_number, description, amount, currency, due_date) -> int:
    with get_conn() as conn:
        cur = conn.execute(
            """INSERT INTO payment_milestones
               (contract_id,phase_number,description,amount,currency,due_date)
               VALUES (?,?,?,?,?,?)""",
            (contract_id, phase_number, description, amount, currency, due_date)
        )
        return cur.lastrowid


def get_milestones_for_contract(contract_id: int):
    with get_conn() as conn:
        return conn.execute(
            "SELECT * FROM payment_milestones WHERE contract_id=? ORDER BY phase_number",
            (contract_id,)
        ).fetchall()


def get_upcoming_milestones(days_ahead: int = 7):
    """Return pending milestones due within `days_ahead` days."""
    with get_conn() as conn:
        return conn.execute(
            """SELECT m.*, c.title as contract_title, c.party_a, c.party_b
               FROM payment_milestones m
               JOIN contracts c ON m.contract_id = c.id
               WHERE m.status = 'pending'
                 AND date(m.due_date) <= date('now', ? || ' days')
               ORDER BY m.due_date""",
            (str(days_ahead),)
        ).fetchall()


def mark_milestone_notified(milestone_id: int):
    with get_conn() as conn:
        conn.execute(
            "UPDATE payment_milestones SET status='notified', notified_at=datetime('now') WHERE id=?",
            (milestone_id,)
        )


def approve_milestone(milestone_id: int, reviewer_email: str):
    with get_conn() as conn:
        conn.execute(
            """UPDATE payment_milestones
               SET status='approved', approved_by=?, approved_at=datetime('now')
               WHERE id=?""",
            (reviewer_email, milestone_id)
        )
        conn.execute(
            "INSERT INTO approval_log (milestone_id,action,reviewer_email) VALUES (?,?,?)",
            (milestone_id, "approved", reviewer_email)
        )


def reject_milestone(milestone_id: int, reviewer_email: str, reason: str):
    with get_conn() as conn:
        conn.execute(
            """UPDATE payment_milestones
               SET status='rejected', rejection_reason=?, approved_by=?, approved_at=datetime('now')
               WHERE id=?""",
            (reason, reviewer_email, milestone_id)
        )
        conn.execute(
            """INSERT INTO approval_log (milestone_id,action,reviewer_email,reason)
               VALUES (?,?,?,?)""",
            (milestone_id, "rejected", reviewer_email, reason)
        )


def get_approval_log(milestone_id: Optional[int] = None):
    with get_conn() as conn:
        if milestone_id:
            return conn.execute(
                "SELECT * FROM approval_log WHERE milestone_id=? ORDER BY timestamp DESC",
                (milestone_id,)
            ).fetchall()
        return conn.execute(
            "SELECT * FROM approval_log ORDER BY timestamp DESC"
        ).fetchall()
