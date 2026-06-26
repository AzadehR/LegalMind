"""
agents/agent.py  — LegalMind Master AgentExecutor
Seven tools + AuditMiddleware + SecurityGuard.
"""
import os
import json
from datetime import datetime
from pathlib import Path

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain.agents import AgentExecutor, create_react_agent
from langchain.tools import Tool
from langchain import hub

from src.config import GOOGLE_API_KEY, GEMINI_MODEL, OUTPUT_DIR
from src.vectorstore import similarity_search, list_contracts
from src.database.models import get_upcoming_milestones
from src.security.guard import security_report
from src.security.anomaly import detect_anomalies
from src.audit.logger import get_decisions, get_confidence_stats

os.environ["GOOGLE_API_KEY"] = GOOGLE_API_KEY
llm = ChatGoogleGenerativeAI(model=GEMINI_MODEL, temperature=0.2)

COMPARE_DIMENSIONS = [
    "payment_terms", "termination_conditions", "notice_periods",
    "liability_and_indemnification", "intellectual_property_ownership",
    "confidentiality_obligations", "governing_law_and_jurisdiction",
    "dispute_resolution_mechanism", "auto_renewal_and_lock_in",
    "data_protection_gdpr", "force_majeure", "warranties_and_representations",
]

def search_contracts(query: str) -> str:
    chunks = similarity_search(query, k=5)
    if not chunks:
        return "No relevant contract text found."
    parts = []
    for i, c in enumerate(chunks, 1):
        src = c["metadata"].get("contract_name", "unknown")
        parts.append(f"[{i}] Source: {src} (relevance: {c['score']})\n{c['text'][:600]}")
    return "\n\n---\n\n".join(parts)

def analyze_risk(contract_name: str) -> str:
    risk_areas = [
        "unlimited liability or indemnification",
        "unfair termination or short notice periods",
        "intellectual property ownership risks",
        "payment terms and milestone ambiguity",
        "governing law and dispute resolution",
        "auto-renewal and lock-in clauses",
        "confidentiality and GDPR / UK GDPR obligations",
    ]
    findings = []
    for area in risk_areas:
        chunks = similarity_search(f"{area} {contract_name}", k=2,
                                   contract_filter=contract_name + ".pdf")
        if chunks:
            findings.append({"area": area, "evidence": chunks[0]["text"][:400]})
    if not findings:
        chunks = similarity_search(f"risks clauses {contract_name}", k=5)
        findings = [{"area": "General", "evidence": c["text"][:400]} for c in chunks]
    prompt = f"""You are a senior UK contract lawyer. Analyse extracted clauses
from '{contract_name}' and produce a structured risk report.
EXTRACTED CLAUSES: {json.dumps(findings, indent=2)}
OUTPUT FORMAT:
## Risk Analysis: {contract_name}
### Overall Risk Score: X/10
### Risk Breakdown
| Risk Area | Severity | Finding |
|-----------|----------|---------|
### Critical Issues
### Recommendations
### Summary"""
    return llm.invoke(prompt).content

def compare_contracts(input_str: str) -> str:
    params = {}
    for part in input_str.split(","):
        if "=" in part:
            k, v = part.split("=", 1)
            params[k.strip()] = v.strip()
    contract_a = params.get("contract_a", "")
    contract_b = params.get("contract_b", "")
    focus = params.get("focus", None)
    if not contract_a or not contract_b:
        return "Error: provide 'contract_a=<name>, contract_b=<name>'"
    dimensions = [focus] if focus else COMPARE_DIMENSIONS
    evidence = {}
    for dim in dimensions:
        query = dim.replace("_", " ")
        chunks_a = similarity_search(f"{query} {contract_a}", k=2,
                                     contract_filter=contract_a + ".pdf")
        chunks_b = similarity_search(f"{query} {contract_b}", k=2,
                                     contract_filter=contract_b + ".pdf")
        evidence[dim] = {
            "contract_a": chunks_a[0]["text"][:500] if chunks_a else "Not found",
            "contract_b": chunks_b[0]["text"][:500] if chunks_b else "Not found",
        }
    prompt = f"""You are a senior UK contract solicitor. Compare the two contracts.
CONTRACT A: {contract_a} | CONTRACT B: {contract_b}
EVIDENCE: {json.dumps(evidence, indent=2)}
OUTPUT FORMAT:
## Contract Comparison Report
**Contract A:** {contract_a}  |  **Contract B:** {contract_b}
**Date:** {datetime.now().strftime('%d %B %Y')}
### Dimension-by-Dimension Comparison
| Dimension | Contract A | Contract B | Winner / Risk Flag |
|-----------|------------|------------|--------------------|
### Risk Scores
### Key Differences (narrative)
### Recommendation
### Clauses Requiring Legal Review"""
    return llm.invoke(prompt).content

def generate_contract(input_str: str) -> str:
    try:
        params = json.loads(input_str)
    except json.JSONDecodeError:
        params = {}
        for part in input_str.split(","):
            if "=" in part:
                k, v = part.split("=", 1)
                params[k.strip()] = v.strip()
    contract_type = params.get("contract_type", "Service Agreement")
    party_a = params.get("party_a", "Party A")
    party_b = params.get("party_b", "Party B")
    subject = params.get("subject", "Professional services")
    duration = params.get("duration_months", "12")
    total_value = params.get("total_value", "TBD")
    currency = params.get("currency", "GBP")
    governing_law = params.get("governing_law", "England & Wales")
    special_terms = params.get("special_terms", "None")
    similar = similarity_search(f"{contract_type} {subject}", k=3)
    few_shot = "\n\n---\n\n".join([c["text"][:600] for c in similar])
    prompt = f"""You are a UK-qualified contract solicitor. Draft a {contract_type}.
Mark as [DRAFT - NOT FOR EXECUTION].
DETAILS: Type={contract_type}, Party A={party_a}, Party B={party_b},
Subject={subject}, Duration={duration} months, Value={currency} {total_value},
Governing Law={governing_law}, Special Terms={special_terms}
REFERENCE CLAUSES: {few_shot}
Include: Definitions, Scope, Payment Terms (phased), Confidentiality, IP, Termination,
Liability, Governing Law, Dispute Resolution, Signatures.
Add [REVIEWER NOTES] where reviewer should customise. Return contract text only."""
    contract_text = llm.invoke(prompt).content
    try:
        from docx import Document
        from docx.shared import Pt, Inches, RGBColor
        from docx.enum.text import WD_ALIGN_PARAGRAPH
        doc = Document()
        section = doc.sections[0]
        section.top_margin = section.bottom_margin = Inches(1)
        section.left_margin = section.right_margin = Inches(1.2)
        header = doc.sections[0].header
        hp = header.paragraphs[0]
        hp.text = "DRAFT – NOT FOR EXECUTION – REQUIRES LEGAL REVIEW"
        hp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        hp.runs[0].font.color.rgb = RGBColor(0xCC, 0x00, 0x00)
        hp.runs[0].font.bold = True
        hp.runs[0].font.size = Pt(10)
        title = doc.add_paragraph()
        title.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = title.add_run(f"DRAFT {contract_type.upper()}")
        r.bold = True; r.font.size = Pt(16)
        doc.add_paragraph(f"Between: {party_a}  AND  {party_b}").alignment = WD_ALIGN_PARAGRAPH.CENTER
        doc.add_paragraph(f"Date: {datetime.now().strftime('%d %B %Y')}").alignment = WD_ALIGN_PARAGRAPH.CENTER
        doc.add_paragraph()
        for line in contract_text.split("\n"):
            line = line.strip()
            if not line:
                doc.add_paragraph(); continue
            if line.startswith(("## ", "# ")):
                doc.add_heading(line.lstrip("# ").strip(), level=1)
            elif line.startswith("### "):
                doc.add_heading(line.lstrip("# ").strip(), level=2)
            elif line.startswith("[REVIEWER"):
                p = doc.add_paragraph()
                run = p.add_run(line)
                run.font.color.rgb = RGBColor(0xFF, 0x66, 0x00)
                run.italic = True
            else:
                doc.add_paragraph(line)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_name = f"DRAFT_{contract_type.replace(' ', '_')}_{timestamp}.docx"
        out_path = Path(OUTPUT_DIR) / safe_name
        doc.save(str(out_path))
        return (f"✅ Draft contract generated.\n📄 File: {out_path}\n"
                f"⚠️  DRAFT — review in Word before use.\n"
                f"👤 Supervisor approval required before distribution.")
    except ImportError:
        return f"Install python-docx first.\n\nContract text:\n{contract_text[:1000]}..."

def check_payment_schedule(query: str = "") -> str:
    milestones = get_upcoming_milestones(days_ahead=7)
    if not milestones:
        m30 = get_upcoming_milestones(days_ahead=30)
        if not m30:
            return "✅ No upcoming milestones in the next 30 days."
        lines = ["No milestones due in 7 days. Next 30 days:\n"]
        for m in m30:
            lines.append(f"• {m['contract_title']} | Phase {m['phase_number']}: "
                         f"{m['description']} | {m['currency']} {m['amount']:,.2f} | Due: {m['due_date']}")
        return "\n".join(lines)
    lines = [f"⚠️  {len(milestones)} milestone(s) due within 7 days:\n"]
    for m in milestones:
        lines.append(f"🔔 {m['contract_title']} — Phase {m['phase_number']}: "
                     f"{m['description']} | {m['currency']} {m['amount']:,.2f} | Due: {m['due_date']}\n")
    return "\n".join(lines)

def query_audit(question: str) -> str:
    stats = get_confidence_stats()
    recent = get_decisions(limit=20)
    recent_summary = [
        {"tool": d["tool_used"], "input": d["user_input"][:100],
         "confidence": d["confidence_score"], "level": d["confidence_level"],
         "reviewed": d["human_verdict"] or "pending"}
        for d in recent
    ]
    prompt = f"""You are an AI audit assistant. Answer this question using the audit log.
QUESTION: {question}
CONFIDENCE STATS: {json.dumps(stats, indent=2)}
RECENT DECISIONS: {json.dumps(recent_summary, indent=2)}
Provide a clear, factual, auditable answer."""
    return llm.invoke(prompt).content

BASE_TOOLS = [
    Tool(name="SearchContracts", func=search_contracts,
         description="Search for clauses or terms in the contract database."),
    Tool(name="AnalyzeRisk", func=analyze_risk,
         description="Analyse risk in a named contract. Returns 7-dimension risk report."),
    Tool(name="CompareContracts", func=compare_contracts,
         description="Deep comparison of two contracts. Input: 'contract_a=<name>, contract_b=<name>[, focus=<topic>]'"),
    Tool(name="GenerateContract", func=generate_contract,
         description="Generate a DRAFT .docx contract. Input JSON with contract_type, party_a, party_b, subject, etc."),
    Tool(name="CheckPaymentSchedule", func=check_payment_schedule,
         description="Check upcoming payment milestones needing supervisor approval."),
    Tool(name="QueryAudit", func=query_audit,
         description="Answer questions about past AI decisions and confidence scores."),
    Tool(name="DetectAnomalies", func=detect_anomalies,
         description="Detect anomalies in a contract or query behaviour. Input: contract name, 'behaviour', or 'all'."),
]

def get_agent(session_id: str = None) -> tuple:
    from src.audit.middleware import get_audited_tools
    audited_tools, sid = get_audited_tools(BASE_TOOLS, session_id)
    prompt = hub.pull("hwchase17/react")
    agent = create_react_agent(llm=llm, tools=audited_tools, prompt=prompt)
    executor = AgentExecutor(
        agent=agent, tools=audited_tools, verbose=True,
        max_iterations=6, handle_parsing_errors=True,
        return_intermediate_steps=True,
    )
    return executor, sid

def run_query(query: str, session_id: str = None) -> dict:
    sec = security_report(query)
    if not sec["allowed"]:
        return {
            "output": f"⛔ Query blocked.\n{sec['message']}\nFlags: {sec['flags']}",
            "session_id": session_id, "security": sec, "intermediate_steps": [],
        }
    agent, sid = get_agent(session_id)
    result = agent.invoke({"input": query})
    result["session_id"] = sid
    result["security"] = sec
    return result
