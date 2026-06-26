"""
scheduler/payment_checker.py
Daily job: find upcoming milestones → send approval emails → mark as notified.

Run standalone:  python -m scheduler.payment_checker
Run with APScheduler inside Streamlit: call start_scheduler()
"""
import sys
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.config import PAYMENT_ALERT_DAYS_BEFORE, SCHEDULER_HOUR
from src.database.models import get_upcoming_milestones, mark_milestone_notified
from src.human_loop.email_service import send_approval_email


def run_payment_check():
    """Core job: scan milestones, send emails, update DB."""
    print(f"\n[Scheduler] Payment check started – {datetime.now().strftime('%Y-%m-%d %H:%M')}")

    milestones = get_upcoming_milestones(days_ahead=PAYMENT_ALERT_DAYS_BEFORE)
    pending = [m for m in milestones if m["status"] == "pending"]

    if not pending:
        print("[Scheduler] No new milestones to notify.")
        return

    print(f"[Scheduler] {len(pending)} milestone(s) need notification.")

    for m in pending:
        m_dict = dict(m)
        success = send_approval_email(m_dict)
        if success:
            mark_milestone_notified(m["id"])
            print(f"[Scheduler] ✓ Notified milestone {m['id']} – {m['contract_title']} Phase {m['phase_number']}")
        else:
            print(f"[Scheduler] ✗ Failed to notify milestone {m['id']}")

    print(f"[Scheduler] Done – {datetime.now().strftime('%H:%M:%S')}\n")


def start_scheduler():
    """Start APScheduler background thread (call once at app startup)."""
    try:
        from apscheduler.schedulers.background import BackgroundScheduler

        scheduler = BackgroundScheduler()
        scheduler.add_job(
            run_payment_check,
            trigger="cron",
            hour=SCHEDULER_HOUR,
            minute=0,
            id="payment_check",
            replace_existing=True,
        )
        scheduler.start()
        print(f"[Scheduler] ✓ Payment monitor started – runs daily at {SCHEDULER_HOUR:02d}:00")
        return scheduler
    except ImportError:
        print("[Scheduler] apscheduler not installed – run: pip install apscheduler")
        return None


if __name__ == "__main__":
    run_payment_check()
