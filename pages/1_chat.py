"""
pages/1_chat.py – Conversational interface with the LegalMind agent.
"""
import streamlit as st
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

st.set_page_config(page_title="Chat – LegalMind", page_icon="💬", layout="wide")

st.title("💬 Chat with Your Contracts")
st.caption("Ask anything about your contracts — search, risk, comparison, or payment status.")

# ── Session state ─────────────────────────────────────────────────────────────
if "messages" not in st.session_state:
    st.session_state.messages = []
if "agent" not in st.session_state:
    st.session_state.agent = None

# ── Sidebar options ───────────────────────────────────────────────────────────
with st.sidebar:
    st.header("⚙️ Chat Settings")
    show_steps = st.toggle("Show agent reasoning steps", value=True)
    if st.button("🗑️ Clear conversation"):
        st.session_state.messages = []
        st.rerun()

    st.divider()
    st.subheader("💡 Example Questions")
    examples = [
        "What does the termination clause say?",
        "Analyse the risk in NDA_CompanyA contract",
        "Compare ServiceAgreement_2023 with ServiceAgreement_2024",
        "Are there any payment milestones due this week?",
        "What are the IP ownership terms?",
        "Which contracts have unlimited liability clauses?",
    ]
    for ex in examples:
        if st.button(ex, use_container_width=True):
            st.session_state.pending_question = ex

# ── Load agent ────────────────────────────────────────────────────────────────
@st.cache_resource
def load_agent():
    from src.agents.agent import get_agent
    return get_agent()

# ── Chat UI ───────────────────────────────────────────────────────────────────
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg.get("steps") and show_steps:
            with st.expander("🔍 Agent reasoning"):
                for step in msg["steps"]:
                    action = step[0]
                    obs = step[1]
                    st.markdown(f"**Tool:** `{action.tool}`")
                    st.markdown(f"**Input:** {action.tool_input}")
                    st.markdown(f"**Result:** {str(obs)[:500]}...")
                    st.divider()

# Handle example button click
if "pending_question" in st.session_state:
    user_input = st.session_state.pop("pending_question")
else:
    user_input = st.chat_input("Ask about your contracts…")

if user_input:
    st.session_state.messages.append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.markdown(user_input)

    with st.chat_message("assistant"):
        with st.spinner("Analysing…"):
            try:
                agent = load_agent()
                result = agent.invoke({"input": user_input})
                answer = result["output"]
                steps = result.get("intermediate_steps", [])
            except Exception as e:
                answer = f"⚠️ Error: {str(e)}\n\nPlease ensure the vector store is initialised."
                steps = []

        st.markdown(answer)

        if steps and show_steps:
            with st.expander("🔍 Agent reasoning"):
                for step in steps:
                    action = step[0]
                    obs = step[1]
                    st.markdown(f"**Tool:** `{action.tool}`")
                    st.markdown(f"**Input:** {action.tool_input}")
                    st.markdown(f"**Result:** {str(obs)[:500]}...")
                    st.divider()

    st.session_state.messages.append({
        "role": "assistant",
        "content": answer,
        "steps": steps
    })
