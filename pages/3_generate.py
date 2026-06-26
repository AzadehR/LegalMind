"""
pages/3_generate.py – Contract generator UI → outputs .docx DRAFT.
"""
import streamlit as st
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

st.set_page_config(page_title="Generate – LegalMind", page_icon="📝", layout="wide")
st.title("📝 Contract Generator")
st.caption("Generate a DRAFT contract. All outputs require supervisor review before use.")

st.warning("⚠️ **DRAFT ONLY** — Generated contracts are starting points for legal review, "
           "not final documents. Always consult a qualified solicitor before execution.")

from src.config import CONTRACT_TYPES, GOVERNING_LAWS
from src.agents.agent import generate_contract
from src.database.models import insert_contract, insert_milestone

# ── Form ──────────────────────────────────────────────────────────────────────
with st.form("contract_form"):
    st.subheader("Contract Details")
    col1, col2 = st.columns(2)

    with col1:
        contract_type = st.selectbox("Contract Type", CONTRACT_TYPES)
        party_a = st.text_input("Party A (Client / Employer)", placeholder="Acme Ltd, London")
        party_b = st.text_input("Party B (Provider / Employee)", placeholder="Smith Consulting Ltd")
        subject = st.text_area("Subject / Scope", placeholder="Software development services for CRM system", height=80)

    with col2:
        duration = st.number_input("Duration (months)", min_value=1, max_value=120, value=12)
        total_value = st.text_input("Total Value", placeholder="50,000")
        currency = st.selectbox("Currency", ["GBP", "EUR", "USD"])
        governing_law = st.selectbox("Governing Law", GOVERNING_LAWS)

    st.subheader("Payment Milestones")
    st.caption("Define payment phases (these will also be added to the payment tracker).")

    num_phases = st.number_input("Number of payment phases", min_value=1, max_value=8, value=3)

    milestones = []
    for i in range(int(num_phases)):
        mc1, mc2, mc3 = st.columns([3, 1, 1])
        desc = mc1.text_input(f"Phase {i+1} description",
                              placeholder=f"e.g. {'Kickoff & requirements' if i==0 else 'Final delivery'}",
                              key=f"desc_{i}")
        pct = mc2.number_input(f"Phase {i+1} %", 0, 100, value=int(100//num_phases), key=f"pct_{i}")
        due = mc3.date_input(f"Due date", key=f"due_{i}")
        milestones.append({"description": desc, "percentage": pct, "due_date": str(due)})

    special_terms = st.text_area("Special Terms / Notes (optional)",
                                  placeholder="e.g. NDA required, remote work only, IP to client", height=80)

    submitted = st.form_submit_button("🚀 Generate Draft Contract", type="primary", use_container_width=True)

if submitted:
    if not party_a or not party_b or not subject:
        st.error("Please fill in Party A, Party B, and Subject.")
    else:
        milestone_summary = "; ".join([
            f"Phase {i+1}: {m['description']} ({m['percentage']}%) due {m['due_date']}"
            for i, m in enumerate(milestones)
        ])

        params = {
            "contract_type": contract_type,
            "party_a": party_a,
            "party_b": party_b,
            "subject": subject,
            "duration_months": str(duration),
            "total_value": total_value or "TBD",
            "currency": currency,
            "governing_law": governing_law,
            "special_terms": special_terms or "None",
            "milestones": milestone_summary,
        }

        with st.spinner("Drafting contract using AI + CUAD reference contracts…"):
            result = generate_contract(json.dumps(params))

        st.success(result)

        # Extract file path and offer download
        for line in result.split("\n"):
            if line.strip().startswith("📄 File:"):
                docx_path = line.split("File:")[-1].strip()
                try:
                    with open(docx_path, "rb") as f:
                        st.download_button(
                            label="📥 Download Draft (.docx)",
                            data=f.read(),
                            file_name=Path(docx_path).name,
                            mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document"
                        )
                except FileNotFoundError:
                    st.info(f"File saved at: {docx_path}")

        # Save to DB with milestones
        st.subheader("💾 Save to Contract Tracker")
        with st.form("save_form"):
            save_title = st.text_input("Contract title for tracker", value=f"{contract_type} – {party_a}")
            start_d = st.date_input("Contract start date")
            save_btn = st.form_submit_button("Save contract + milestones to DB")

            if save_btn:
                try:
                    from src.database.models import insert_contract, insert_milestone
                    total_val_num = float(total_value.replace(",", "")) if total_value else 0

                    contract_id = insert_contract(
                        title=save_title,
                        contract_type=contract_type,
                        party_a=party_a,
                        party_b=party_b,
                        start_date=str(start_d),
                        end_date="",
                        notes=subject
                    )

                    for i, m in enumerate(milestones):
                        amount = (m["percentage"] / 100) * total_val_num
                        insert_milestone(
                            contract_id=contract_id,
                            phase_number=i + 1,
                            description=m["description"] or f"Phase {i+1}",
                            amount=round(amount, 2),
                            currency=currency,
                            due_date=m["due_date"]
                        )

                    st.success(f"✅ Contract saved with {len(milestones)} milestones. "
                               f"Payment monitor will alert supervisor before each due date.")
                except Exception as e:
                    st.error(f"Save failed: {e}")
