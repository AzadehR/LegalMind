"""
pages/2_compare.py – Deep contract comparison UI.
"""
import streamlit as st
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

st.set_page_config(page_title="Compare – LegalMind", page_icon="🔍", layout="wide")

st.title("🔍 Contract Comparison")
st.caption("Compare two contracts across 12 legal dimensions with risk scoring.")

from src.vectorstore import list_contracts
from src.agents.agent import compare_contracts

contracts = list_contracts()

if len(contracts) < 2:
    st.warning("⚠️ At least 2 contracts must be ingested. Run `python -m src.ingestion` first.")
    st.stop()

col1, col2 = st.columns(2)
with col1:
    contract_a = st.selectbox("📄 Contract A", contracts, key="ca")
with col2:
    contract_b = st.selectbox("📄 Contract B", [c for c in contracts if c != contract_a], key="cb")

focus_options = ["All dimensions", "payment terms", "termination", "liability",
                 "intellectual property", "confidentiality", "governing law"]
focus = st.selectbox("🎯 Focus area (optional)", focus_options)

if st.button("🔍 Compare Contracts", type="primary", use_container_width=True):
    if contract_a == contract_b:
        st.error("Please select two different contracts.")
    else:
        with st.spinner("Running deep comparison across 12 legal dimensions…"):
            input_str = f"contract_a={contract_a}, contract_b={contract_b}"
            if focus != "All dimensions":
                input_str += f", focus={focus}"
            result = compare_contracts(input_str)

        st.markdown(result)
        st.download_button(
            "📥 Download Report",
            data=result,
            file_name=f"comparison_{contract_a}_vs_{contract_b}.md",
            mime="text/markdown"
        )
