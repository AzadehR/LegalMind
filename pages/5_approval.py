"""
pages/5_approval.py – Human-in-the-Loop supervisor approval interface.
"""
import streamlit as st
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

st.set_page_config(page_title="Approval – LegalMind", page_icon="✅", layout="wide")
st.title("✅ Supervisor Approval Centre")
st.caption("Review and approve or reject payment milestones. All decisions are logged.")

from src.database.models import (
    get_upcoming_milestones, get_all_contracts, get_milestones_for_contract,
    approve_milestone, reject_milestone, get_approval_log
)
from src.human_loop.email_service import send_decision_notification

# ── Handle URL params (from email links) ──────────────────────────────────────
params = st.query_params
if "milestone_id" in params and "action" in params:
    mid = int(params["milestone_id"])
    action = params["action"]
    st.info(f"📧 Email link detected: milestone {mid} — action: {action}")
    if action == "approve":
        approve_milestone(mid, "supervisor@legalmind.com")
        st.success(f"✅ Milestone {mid} approved via email link.")
    elif action == "reject":
        st.warning("Please provide a rejection reason below.")

st.divider()

# ── Pending approvals ─────────────────────────────────────────────────────────
pending = [m for m in get_upcoming_milestones(days_ahead=30)
           if m["status"] in ("pending", "notified")]

st.subheader(f"⏳ Pending Approvals ({len(pending)})")

if not pending:
    st.success("✅ No pending approvals. All milestones are up to date.")
else:
    for m in pending:
        m_dict = dict(m)
        with st.container(border=True):
            c1, c2, c3 = st.columns([4, 1, 1])

            with c1:
                st.markdown(f"### {m['contract_title']}")
                st.markdown(
                    f"**Phase {m['phase_number']}:** {m['description']}  \n"
                    f"**Parties:** {m['party_a']} ↔ {m['party_b']}  \n"
                    f"**Amount:** {m['currency']} {float(m['amount']):,.2f}  \n"
                    f"**Due:** {m['due_date']}  \n"
                    f"**Status:** `{m['status']}`"
                )

            with c2:
                reviewer = st.text_input("Your email", key=f"email_{m['id']}",
                                          placeholder="name@company.com")
                if st.button("✅ Approve", key=f"approve_{m['id']}", type="primary",
                              use_container_width=True):
                    if not reviewer:
                        st.error("Enter your email first.")
                    else:
                        approve_milestone(m["id"], reviewer)
                        send_decision_notification(m_dict, "approved")
                        st.success("Approved!")
                        st.rerun()

            with c3:
                reason = st.text_area("Rejection reason", key=f"reason_{m['id']}", height=80)
                if st.button("❌ Reject", key=f"reject_{m['id']}", use_container_width=True):
                    email = st.session_state.get(f"email_{m['id']}", "supervisor")
                    reject_milestone(m["id"], email, reason)
                    send_decision_notification(m_dict, "rejected", reason)
                    st.warning("Rejected.")
                    st.rerun()

st.divider()

# ── Approval history ──────────────────────────────────────────────────────────
st.subheader("📋 Approval History")
log = get_approval_log()
if log:
    import pandas as pd
    df = pd.DataFrame([dict(row) for row in log])
    st.dataframe(df, use_container_width=True, hide_index=True)
else:
    st.info("No approval history yet.")
