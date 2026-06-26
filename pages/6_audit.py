"""
pages/6_audit.py – Audit Trail & Explainability Dashboard
"""
import streamlit as st
import pandas as pd
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

st.set_page_config(page_title="Audit – LegalMind", page_icon="🔍", layout="wide")
st.title("🔍 Audit Trail & Explainability")
st.caption("Every AI decision is logged with evidence, confidence scores, and human review status.")
st.info("**UK AI Safety aligned** — Full traceability of all AI-assisted decisions per SRA guidelines.")

from src.audit.logger import (
    get_decisions, get_sessions, get_confidence_stats,
    submit_human_review, init_audit_tables
)

init_audit_tables()

# ── KPIs ──────────────────────────────────────────────────────────────────────
stats = get_confidence_stats()
if stats and stats.get("total", 0) > 0:
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Total Decisions", stats.get("total", 0))
    avg = stats.get("avg_confidence", 0) or 0
    c2.metric("Avg Confidence", f"{avg:.0%}")
    c3.metric("🟢 High", stats.get("high", 0))
    c4.metric("🟡 Medium", stats.get("medium", 0))
    c5.metric("⏳ Pending Review", stats.get("pending_review", 0),
              delta_color="inverse")
    st.divider()

# ── Tabs ──────────────────────────────────────────────────────────────────────
tab1, tab2, tab3 = st.tabs(["📋 Decision Log", "🔎 Evidence Explorer", "✅ Human Review"])

# ── Tab 1: Decision Log ───────────────────────────────────────────────────────
with tab1:
    decisions = get_decisions(limit=100)
    if not decisions:
        st.info("No audit records yet. Start chatting to generate decisions.")
    else:
        rows = []
        for d in decisions:
            rows.append({
                "ID": d["id"],
                "Timestamp": d["timestamp"],
                "Tool": d["tool_used"],
                "Input": d["user_input"][:60] + "..." if d["user_input"] and len(d["user_input"]) > 60 else d["user_input"],
                "Confidence": f"{(d['confidence_score'] or 0):.0%}",
                "Level": d["confidence_level"],
                "Anomaly": f"{(d['anomaly_score'] or 0):.2f}",
                "Review": d["human_verdict"] or "⏳ pending",
            })

        df = pd.DataFrame(rows)

        def colour_level(val):
            return {
                "HIGH": "color: green",
                "MEDIUM": "color: orange",
                "LOW": "color: red",
                "VERY LOW": "color: darkred",
            }.get(val, "")

        st.dataframe(
            df.style.applymap(colour_level, subset=["Level"]),
            use_container_width=True, hide_index=True
        )

        # Confidence distribution chart
        if len(rows) >= 3:
            st.subheader("Confidence Distribution")
            conf_data = {
                "HIGH": stats.get("high", 0),
                "MEDIUM": stats.get("medium", 0),
                "LOW": stats.get("low", 0),
                "VERY LOW": stats.get("very_low", 0),
            }
            st.bar_chart(conf_data)

# ── Tab 2: Evidence Explorer ──────────────────────────────────────────────────
with tab2:
    st.subheader("Inspect Evidence Behind Any Decision")
    decisions_list = get_decisions(limit=50)
    if not decisions_list:
        st.info("No decisions yet.")
    else:
        options = {
            f"#{d['id']} | {d['tool_used']} | {d['timestamp'][:16]}": d
            for d in decisions_list
        }
        selected_key = st.selectbox("Select a decision to inspect", list(options.keys()))
        if selected_key:
            d = options[selected_key]

            col1, col2 = st.columns([2, 1])
            with col1:
                st.markdown(f"**Tool:** `{d['tool_used']}`")
                st.markdown(f"**Input:** {d['user_input']}")
                st.markdown(f"**Output:** {d['output_summary']}")

            with col2:
                st.markdown(f"**Confidence:** {(d['confidence_score'] or 0):.0%} — `{d['confidence_level']}`")
                try:
                    breakdown = json.loads(d["confidence_breakdown"] or "{}")
                    st.markdown(f"- Similarity: `{breakdown.get('avg_similarity', 0):.2f}`")
                    st.markdown(f"- Chunk coverage: `{breakdown.get('chunk_coverage', 0):.2f}`")
                    st.markdown(f"- LLM consistency: `{breakdown.get('llm_consistency', 0):.2f}`")
                except Exception:
                    pass

            st.subheader("📎 Evidence Chunks")
            try:
                chunks = json.loads(d["evidence_chunks"] or "[]")
                if chunks:
                    for i, chunk in enumerate(chunks, 1):
                        score = chunk.get("score", 0)
                        bar_width = int(score * 100)
                        with st.expander(
                            f"Chunk {i} — Source: {chunk.get('source', 'unknown')} "
                            f"| Score: {score:.2f} | Page: {chunk.get('page', '?')}"
                        ):
                            st.progress(score)
                            st.text(chunk.get("text", ""))
                else:
                    st.info("No evidence chunks recorded for this decision.")
            except Exception as e:
                st.error(f"Could not parse evidence: {e}")

# ── Tab 3: Human Review ───────────────────────────────────────────────────────
with tab3:
    st.subheader("Review Pending AI Decisions")
    pending = [d for d in get_decisions(requires_review=True)]

    if not pending:
        st.success("✅ All decisions have been reviewed.")
    else:
        st.warning(f"{len(pending)} decision(s) require human review.")
        for d in pending:
            with st.container(border=True):
                c1, c2 = st.columns([3, 2])
                with c1:
                    st.markdown(f"**#{d['id']} | {d['tool_used']}** — {d['timestamp'][:16]}")
                    st.markdown(f"Input: `{d['user_input'][:100]}`")
                    st.markdown(f"Confidence: **{(d['confidence_score'] or 0):.0%}** ({d['confidence_level']})")
                    if d["anomaly_score"] and d["anomaly_score"] > 0.3:
                        st.warning(f"⚠️ Anomaly score: {d['anomaly_score']:.2f}")

                with c2:
                    reviewer = st.text_input("Your name/email", key=f"rev_{d['id']}")
                    notes    = st.text_area("Notes (optional)", key=f"notes_{d['id']}", height=60)
                    bc1, bc2 = st.columns(2)
                    if bc1.button("✅ Verified", key=f"ver_{d['id']}", type="primary"):
                        if reviewer:
                            submit_human_review(d["id"], "verified", reviewer, notes)
                            st.success("Marked as verified.")
                            st.rerun()
                    if bc2.button("❌ Disputed", key=f"dis_{d['id']}"):
                        if reviewer:
                            submit_human_review(d["id"], "disputed", reviewer, notes)
                            st.warning("Marked as disputed.")
                            st.rerun()
