"""
app.py – LegalMind main entry point.
Initialises DB, starts scheduler, and renders the home dashboard.
"""
import streamlit as st
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from src.database.models import init_db, get_all_contracts, get_upcoming_milestones
from src.vectorstore import collection_size, list_contracts

# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="LegalMind – AI Contract Analysis",
    page_icon="⚖️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Init DB & Scheduler (once per session) ────────────────────────────────────
if "initialised" not in st.session_state:
    init_db()
    try:
        from scheduler.payment_checker import start_scheduler
        start_scheduler()
    except Exception as e:
        st.warning(f"Scheduler not started: {e}")
    st.session_state.initialised = True

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.image("https://img.icons8.com/color/96/scales--v1.png", width=64)
    st.title("LegalMind")
    st.caption("AI-Powered Contract Analysis")
    st.divider()
    st.page_link("app.py", label="🏠 Dashboard", icon="🏠")
    st.page_link("pages/1_chat.py", label="Chat with Contracts", icon="💬")
    st.page_link("pages/2_compare.py", label="Compare Contracts", icon="🔍")
    st.page_link("pages/3_generate.py", label="Generate Contract", icon="📝")
    st.page_link("pages/4_payments.py", label="Payment Schedule", icon="💰")
    st.page_link("pages/5_approval.py", label="Supervisor Approval", icon="✅")
    st.divider()
    st.caption("Built with LangChain · Gemini · ChromaDB")

# ── Main Dashboard ────────────────────────────────────────────────────────────
st.title("⚖️ LegalMind — Contract Intelligence Platform")
st.caption("Agentic RAG · Human-in-the-Loop · UK Legal Standards")

st.divider()

# KPI row
col1, col2, col3, col4 = st.columns(4)

try:
    contracts = get_all_contracts()
    milestones_due = get_upcoming_milestones(days_ahead=7)
    vec_size = collection_size()
    contract_names = list_contracts()

    col1.metric("📄 Contracts in DB", len(contracts))
    col2.metric("🗂️ Contract Chunks (Vector)", vec_size)
    col3.metric("⏰ Milestones Due (7 days)", len(milestones_due),
                delta="Needs approval" if milestones_due else None,
                delta_color="inverse")
    col4.metric("📚 Ingested Contracts", len(contract_names))
except Exception as e:
    st.error(f"DB not ready: {e}")

st.divider()

# ── Urgent Alerts ─────────────────────────────────────────────────────────────
try:
    urgent = get_upcoming_milestones(days_ahead=7)
    if urgent:
        st.subheader("🔔 Urgent: Payments Awaiting Approval")
        for m in urgent:
            with st.expander(
                f"⚠️ {m['contract_title']} — Phase {m['phase_number']} — "
                f"{m['currency']} {float(m['amount']):,.2f} — Due {m['due_date']}"
            ):
                st.write(f"**Description:** {m['description']}")
                st.write(f"**Parties:** {m['party_a']} ↔ {m['party_b']}")
                st.write(f"**Status:** {m['status']}")
                st.page_link("pages/5_approval.py", label="→ Go to Approval Page")
        st.divider()
except Exception:
    pass

# ── Quick Start ───────────────────────────────────────────────────────────────
st.subheader("Quick Start")

c1, c2, c3 = st.columns(3)
with c1:
    st.info("**Step 1: Ingest Contracts**\n\nRun the ingestion pipeline to load "
            "CUAD contracts into the vector store.\n\n"
            "```bash\npython -m src.ingestion\n```")
with c2:
    st.info("**Step 2: Chat & Analyse**\n\nUse the Chat page to ask questions, "
            "analyse risks, and compare contracts using natural language.")
with c3:
    st.info("**Step 3: Manage Payments**\n\nAdd contracts and milestones in the "
            "Payment Schedule page. Supervisor approval emails are sent automatically.")

st.divider()

# ── Architecture Overview ──────────────────────────────────────────────────────
with st.expander("🏗️ System Architecture"):
    st.markdown("""
    ```
    User Query
        │
        ▼
    LangChain ReAct Agent (Gemini 1.5 Flash)
        │
        ├── SearchContracts    → ChromaDB semantic search
        ├── AnalyzeRisk        → 7-dimension risk report
        ├── CompareContracts   → 12-dimension comparison table
        ├── GenerateContract   → DRAFT .docx via python-docx
        └── CheckPaymentSchedule → SQLite milestone tracker
                                        │
                                        ▼
                               Human-in-the-Loop
                               Email → Supervisor
                               Approve / Reject
                                        │
                                        ▼
                               Approval logged in DB
    ```

    **Dataset:** CUAD – Contract Understanding Atticus Dataset (510 real contracts, Kaggle)
    **Embeddings:** Google text-embedding-004
    **Compliance:** Human approval required for all payments & generated contracts
    """)
