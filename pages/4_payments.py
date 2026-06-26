"""
pages/4_payments.py – Payment milestone dashboard and manual entry.
"""
import streamlit as st
import pandas as pd
import sys
from pathlib import Path
from datetime import date

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

st.set_page_config(page_title="Payments – LegalMind", page_icon="💰", layout="wide")
st.title("💰 Payment Schedule")
st.caption("Track contract payment milestones. Supervisor approval required before each payment.")

from src.database.models import (
    get_all_contracts, get_milestones_for_contract,
    insert_contract, insert_milestone, get_upcoming_milestones
)
from scheduler.payment_checker import run_payment_check

# ── Urgent banner ─────────────────────────────────────────────────────────────
urgent = get_upcoming_milestones(days_ahead=7)
if urgent:
    st.error(f"🔔 {len(urgent)} payment(s) due within 7 days require supervisor approval!")

# ── Run check manually ────────────────────────────────────────────────────────
col_btn, col_info = st.columns([2, 8])
if col_btn.button("📧 Send Approval Emails Now"):
    with st.spinner("Checking milestones and sending emails…"):
        run_payment_check()
    st.success("Email check complete. Check logs for details.")

st.divider()

# ── All milestones table ───────────────────────────────────────────────────────
contracts = get_all_contracts()
if contracts:
    st.subheader("📋 All Milestones")
    rows = []
    for c in contracts:
        milestones = get_milestones_for_contract(c["id"])
        for m in milestones:
            rows.append({
                "Contract": c["title"],
                "Party A": c["party_a"],
                "Party B": c["party_b"],
                "Phase": m["phase_number"],
                "Description": m["description"],
                "Amount": f"{m['currency']} {float(m['amount']):,.2f}",
                "Due Date": m["due_date"],
                "Status": m["status"],
            })

    if rows:
        df = pd.DataFrame(rows)

        # Colour by status
        def colour_status(val):
            colours = {
                "pending": "background-color: #fff3cd",
                "notified": "background-color: #cce5ff",
                "approved": "background-color: #d4edda",
                "rejected": "background-color: #f8d7da",
                "paid": "background-color: #d1ecf1",
            }
            return colours.get(val, "")

        styled = df.style.applymap(colour_status, subset=["Status"])
        st.dataframe(styled, use_container_width=True, hide_index=True)
    else:
        st.info("No milestones yet. Add contracts below.")

st.divider()

# ── Add contract + milestones manually ────────────────────────────────────────
with st.expander("➕ Add Contract & Milestones Manually"):
    with st.form("manual_contract"):
        st.subheader("Contract")
        c1, c2 = st.columns(2)
        title = c1.text_input("Contract title *")
        ctype = c2.selectbox("Type", ["Service", "NDA", "Employment", "Vendor", "Partnership"])
        pa = c1.text_input("Party A *")
        pb = c2.text_input("Party B *")
        sd = c1.date_input("Start date")
        ed = c2.date_input("End date")

        st.subheader("Milestones")
        n = st.number_input("Number of phases", 1, 8, 3)
        phases = []
        for i in range(int(n)):
            r1, r2, r3, r4 = st.columns([3, 1, 1, 1])
            d = r1.text_input(f"Phase {i+1} description", key=f"md_{i}")
            amt = r2.number_input(f"Amount", 0.0, key=f"ma_{i}")
            cur = r3.selectbox("Currency", ["GBP", "EUR", "USD"], key=f"mc_{i}")
            due = r4.date_input("Due", key=f"mdu_{i}")
            phases.append({"desc": d, "amount": amt, "currency": cur, "due": str(due)})

        if st.form_submit_button("💾 Save Contract", type="primary"):
            if title and pa and pb:
                cid = insert_contract(title, ctype, pa, pb, str(sd), str(ed))
                for i, p in enumerate(phases):
                    insert_milestone(cid, i+1, p["desc"] or f"Phase {i+1}",
                                     p["amount"], p["currency"], p["due"])
                st.success(f"✅ Contract '{title}' saved with {len(phases)} milestones.")
                st.rerun()
            else:
                st.error("Title, Party A, and Party B are required.")
