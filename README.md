<div align="center">

# ⚖️ LegalMind
### AI-Powered Contract Intelligence Platform

*Agentic RAG · Human-in-the-Loop · Audit Trail · Anomaly Detection*

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat&logo=python&logoColor=white)](https://python.org)
[![LangChain](https://img.shields.io/badge/LangChain-0.2%2B-1C3C3C?style=flat)](https://langchain.com)
[![Gemini](https://img.shields.io/badge/Gemini_1.5_Flash-AI_Engine-4285F4?style=flat&logo=google&logoColor=white)](https://ai.google.dev)
[![ChromaDB](https://img.shields.io/badge/ChromaDB-Vector_Store-FF6B35?style=flat)](https://trychroma.com)
[![Streamlit](https://img.shields.io/badge/Streamlit-UI-FF4B4B?style=flat&logo=streamlit&logoColor=white)](https://streamlit.io)
[![OWASP](https://img.shields.io/badge/OWASP_LLM_Top_10-Aligned-000000?style=flat)](https://owasp.org)
[![UK AI Safety](https://img.shields.io/badge/UK_AI_Safety-Compliant-012169?style=flat)](https://www.gov.uk/government/organisations/ai-safety-institute)

</div>

---

## 📌 What is LegalMind?

LegalMind is an **enterprise-grade AI contract management system** built on Agentic RAG (Retrieval-Augmented Generation). It goes beyond simple Q&A — it reasons over legal contracts, detects risk, monitors payment obligations, and generates draft agreements, all while keeping a **human supervisor in control** of every critical decision.

Built on the **CUAD dataset** (510 real-world contracts, Kaggle), LegalMind demonstrates how AI can augment legal and procurement teams without replacing human judgement.

> **Domain:** Legal Tech · Procurement · Contract Management  
> **Target market:** UK financial services, consulting firms, legal tech startups  
> **Compliance alignment:** UK AI Safety Institute · OWASP LLM Top 10 · SRA guidelines on AI

---

## 🎯 Why This Project Matters

| Problem | LegalMind Solution |
|---------|-------------------|
| Lawyers spend 60% of time on routine contract review | AI agents surface relevant clauses instantly |
| Risk buried in dense legal language | 7-dimension risk analysis with severity scores |
| Payment milestones missed | Automated alerts + human approval workflow |
| AI decisions can't be explained or audited | Full evidence trail with confidence scoring |
| Prompt injection threatens legal AI systems | OWASP-aligned SecurityGuard pre-screening |
| Contract generation is slow and expensive | AI drafts in seconds → human edits Word file |

---

## 🏗️ System Architecture

```
                         ┌─────────────────────────────┐
                         │      User / Legal Team       │
                         └──────────────┬──────────────┘
                                        │ Query
                                        ▼
                         ┌─────────────────────────────┐
                         │    SecurityGuard (OWASP)     │  pre-execution check
                         │  Prompt Injection · Scope   │  OWASP LLM01, LLM06
                         └──────────────┬──────────────┘
                                        │ cleared
                                        ▼
                         ┌─────────────────────────────┐
                         │     AuditMiddleware          │  transparent wrapper
                         │  intercepts every tool call  │  logs input + output
                         └──────────────┬──────────────┘
                                        │
                                        ▼
              ┌─────────────────────────────────────────────────────┐
              │            LangChain ReAct AgentExecutor             │
              │                (Gemini 1.5 Flash)                    │
              │                                                      │
              │  🔍 SearchContracts    → semantic clause search      │
              │  ⚠️  AnalyzeRisk        → 7-dimension risk report    │
              │  📊 CompareContracts   → 12-dimension comparison     │
              │  📝 GenerateContract   → DRAFT .docx output          │
              │  💰 CheckPayments      → milestone tracker           │
              │  🔎 AuditQuery         → explain past AI decisions   │
              │  🚨 AnomalyDetect      → SOC-inspired pattern scan   │
              └──────────────────────────┬──────────────────────────┘
                                         │
                         ┌───────────────┴───────────────┐
                         │                               │
                         ▼                               ▼
          ┌──────────────────────┐       ┌──────────────────────────┐
          │   ChromaDB           │       │   SQLite Database         │
          │   Vector Store       │       │   contracts               │
          │   text-embedding-004 │       │   payment_milestones      │
          │   CUAD corpus        │       │   audit_decisions         │
          └──────────────────────┘       │   anomaly_patterns        │
                                         └──────────────────────────┘
                                                    │
                                                    ▼
                                  ┌─────────────────────────────────┐
                                  │     Human-in-the-Loop            │
                                  │  APScheduler → Email Supervisor  │
                                  │  Approve / Reject → Audit Log    │
                                  └─────────────────────────────────┘
```

---

## ✨ Key Features

### 🤖 Seven Specialised AI Agents

<details>
<summary><strong>1. SearchContracts</strong> — Semantic clause search</summary>

Searches the ChromaDB vector store using cosine similarity on Google `text-embedding-004` embeddings. Returns top-k chunks with relevance scores, source references, and page numbers.

*Example: "What does this contract say about intellectual property ownership?"*
</details>

<details>
<summary><strong>2. AnalyzeRisk</strong> — 7-dimension risk report</summary>

Analyses contracts across: liability & indemnification · termination conditions · IP ownership · payment terms · governing law · auto-renewal · data protection (UK GDPR). Returns a structured report with severity scores and critical issues.

*Example: "Analyse the risk in ServiceAgreement_2024"*
</details>

<details>
<summary><strong>3. CompareContracts</strong> — 12-dimension deep comparison</summary>

Side-by-side analysis across: payment terms · termination · notice periods · liability · IP · confidentiality · governing law · dispute resolution · auto-renewal · GDPR · force majeure · warranties. Returns a comparison table, individual risk scores, and negotiation recommendations.

*Example: "Compare NDA_2023 with NDA_2024, focus on termination"*
</details>

<details>
<summary><strong>4. GenerateContract</strong> — Draft Word document</summary>

Takes structured input (parties, type, value, milestones, governing law) and generates a DRAFT `.docx` using few-shot examples from CUAD. Output is watermarked as DRAFT with orange reviewer notes. Always requires human review before use.

*Example: "Generate an NDA between Acme Ltd and Smith Consulting for 12 months under English law"*
</details>

<details>
<summary><strong>5. CheckPaymentSchedule</strong> — Milestone tracker</summary>

Queries the SQLite database for milestones due within configurable windows. Flags items requiring supervisor approval. Integrates with the email notification system.

*Example: "Are there any payment milestones due this week?"*
</details>

<details>
<summary><strong>6. AuditQuery</strong> — Explain AI decisions</summary>

Allows users and supervisors to interrogate past AI decisions: which evidence chunks were used, what was the confidence score, has it been human-reviewed. Enables the explainability required by SRA guidelines.

*Example: "Why did the system flag NDA_CompanyX as high risk?"*
</details>

<details>
<summary><strong>7. AnomalyDetect</strong> — SOC-inspired pattern detection</summary>

Detects unusual clauses (concentrated liability, unusual payment terms), behavioural anomalies (repeated queries, confidence drops), and statistical outliers. Inspired by SOC/SIEM monitoring methodology.

*Example: "Scan ServiceAgreement_2024 for anomalies"*
</details>

---

### 👤 Human-in-the-Loop Payment Approval

```
APScheduler (daily 09:00)
       │
       ▼ find milestones due within 7 days
       │
       ▼ send HTML email to supervisor
         ┌─────────────────────────────┐
         │  Payment Approval Required  │
         │  Contract: ServiceAgreement │
         │  Phase 2: Delivery          │
         │  Amount: GBP 15,000         │
         │  Due: 2024-03-20            │
         │  [✅ Approve] [❌ Reject]   │
         └─────────────────────────────┘
       │
       ▼ supervisor clicks → Streamlit approval page
       │
       ▼ decision logged with timestamp + reviewer identity
```

---

### 🔍 Audit Trail & Explainability

Every AI decision is logged with:

| Field | Description |
|-------|-------------|
| `evidence_chunks` | Exact text from contract that informed the decision |
| `confidence_score` | Weighted score: similarity (50%) + coverage (30%) + LLM consistency (20%) |
| `confidence_level` | HIGH / MEDIUM / LOW / VERY LOW |
| `security_flags` | Any OWASP violations detected in the query |
| `anomaly_score` | Statistical deviation from baseline |
| `human_verdict` | Verified / Disputed / Pending |
| `requires_review` | Auto-flagged when confidence < 65% |

> *Aligned with UK AI Safety Institute guidelines and SRA requirements for AI-assisted legal work.*

---

### 🛡️ Security Layer (OWASP LLM Top 10)

| OWASP Risk | LegalMind Control |
|------------|------------------|
| LLM01 – Prompt Injection | Pattern-matching SecurityGuard blocks injection attempts |
| LLM06 – Sensitive Info Disclosure | Out-of-scope data requests blocked pre-execution |
| LLM08 – Excessive Agency | All financial decisions require human approval |
| LLM09 – Overreliance | Confidence scores + human review workflow |

---

## 📁 Project Structure

```
legal-contract-chatbot/
│
├── app.py                          # Streamlit home dashboard + KPIs
│
├── pages/
│   ├── 1_chat.py                   # Conversational agent interface
│   ├── 2_compare.py                # 12-dimension contract comparison
│   ├── 3_generate.py               # Contract generator → .docx DRAFT
│   ├── 4_payments.py               # Payment milestone dashboard
│   ├── 5_approval.py               # Supervisor approval centre
│   ├── 6_audit.py                  # Audit trail & evidence explorer
│   └── 7_security.py               # Anomaly scanner & security tester
│
├── src/
│   ├── config.py                   # Centralised configuration
│   ├── ingestion.py                # PDF/TXT → chunks → ChromaDB pipeline
│   ├── vectorstore.py              # ChromaDB retrieval wrapper
│   │
│   ├── agents/
│   │   └── agent.py                # All 7 tools + AgentExecutor
│   │
│   ├── audit/
│   │   ├── middleware.py           # Transparent tool wrapper (agents unaware)
│   │   ├── confidence.py           # Confidence score calculator
│   │   └── logger.py               # SQLite audit persistence
│   │
│   ├── security/
│   │   ├── guard.py                # Pre-execution OWASP security check
│   │   └── anomaly.py              # Contract + behavioural anomaly detection
│   │
│   ├── human_loop/
│   │   └── email_service.py        # SMTP approval email (HTML)
│   │
│   └── database/
│       └── models.py               # SQLite: contracts, milestones, approvals
│
├── scheduler/
│   └── payment_checker.py          # APScheduler daily job
│
├── data/
│   ├── sample_contracts/           # Your PDF/TXT contracts go here
│   ├── chroma_db/                  # ChromaDB vector store (auto-created)
│   └── legalmind.db                # SQLite database (auto-created)
│
├── outputs/                        # Generated .docx contracts
├── requirements.txt
├── .env.example
└── README.md
```

---

## 🚀 Quick Start

### Prerequisites
- Python 3.10+
- Google Gemini API key (free tier available)
- Gmail account with App Password (for email notifications)

### 1. Clone & Install

```bash
git clone https://github.com/yourusername/legal-contract-chatbot.git
cd legal-contract-chatbot
pip install -r requirements.txt
```

### 2. Configure Environment

```bash
cp .env.example .env
```

Edit `.env`:
```env
GOOGLE_API_KEY=your_gemini_api_key_here
SMTP_USER=your_gmail@gmail.com
SMTP_PASSWORD=your_app_password
REVIEWER_EMAIL=supervisor@yourcompany.com
APP_BASE_URL=http://localhost:8501
```

Get a free Gemini API key at: https://ai.google.dev

### 3. Download CUAD Dataset

```bash
# Via Kaggle CLI (requires ~/.kaggle/kaggle.json)
kaggle datasets download -d konradb/atticus-open-contract-dataset-aok-beta
unzip atticus-open-contract-dataset-aok-beta.zip -d data/sample_contracts/
```

Or download manually: https://www.kaggle.com/datasets/konradb/atticus-open-contract-dataset-aok-beta

### 4. Ingest Contracts into Vector Store

```bash
python -m src.ingestion
# Reset and rebuild: python -m src.ingestion --reset
```

### 5. Run

```bash
streamlit run app.py
```

Navigate to `http://localhost:8501`

---

## 📊 Dataset

**CUAD — Contract Understanding Atticus Dataset**

| Stat | Value |
|------|-------|
| Contracts | 510 real commercial contracts |
| Annotations | 13,000+ expert-labelled clauses |
| Contract types | 41 categories |
| Source | Atticus Project / Kaggle |
| License | CC BY 4.0 |

Key clause categories: termination · payment · IP ownership · liability · confidentiality · governing law · auto-renewal · dispute resolution

---

## ⚙️ Configuration Reference

| Variable | Description | Default |
|----------|-------------|---------|
| `GOOGLE_API_KEY` | Gemini API key | Required |
| `SMTP_USER` | Gmail for sending approval emails | Optional |
| `SMTP_PASSWORD` | Gmail App Password | Optional |
| `REVIEWER_EMAIL` | Supervisor email address | Required for emails |
| `APP_BASE_URL` | Streamlit URL (for email links) | `http://localhost:8501` |
| `PAYMENT_ALERT_DAYS_BEFORE` | Days before due date to notify | `7` |
| `CHUNK_SIZE` | RAG chunk size | `1000` |
| `CHUNK_OVERLAP` | Chunk overlap | `200` |
| `RETRIEVAL_K` | Top-k chunks per query | `5` |
| `SCHEDULER_HOUR` | Daily payment check time | `9` (09:00) |

---

## 🏛️ Design Decisions

**Why Agentic RAG over simple RAG?**  
The agent selects the appropriate tool based on query intent. A risk question uses `AnalyzeRisk` (specialised 7-dimension prompting), not generic retrieval. This produces structured, actionable outputs aligned to specific legal workflows.

**Why Human-in-the-Loop for payments?**  
Financial decisions should never be fully automated. The UK AI Safety framework and EU AI Act both mandate human oversight for high-stakes AI actions. The approval workflow ensures accountability with a full audit log.

**Why .docx (not PDF) for generated contracts?**  
Generated contracts are always DRAFTs. Word format enables the standard legal workflow: track changes, comments, and iterative editing before finalisation.

**Why AuditMiddleware as a transparent wrapper?**  
Agents should not need to know they are being audited — this prevents any possibility of agents behaving differently under observation. The middleware pattern ensures complete, unbiased logging.

**Why SQLite over a cloud database?**  
Zero-dependency setup for portfolio demonstration. In production, this would be PostgreSQL with row-level security. The schema is intentionally production-ready for easy migration.

---

## 🗺️ Roadmap

- [ ] Contract Intelligence Score (composite risk/compliance metric)
- [ ] ERP Integration (Oracle/SAP payment confirmation mock)
- [ ] UK GDPR specific clause checker
- [ ] IR35 contractor clause detector
- [ ] Contract version history & diff viewer
- [ ] Evaluation framework against CUAD annotations

---

## ⚠️ Disclaimer

LegalMind is an AI research and portfolio project. Generated contracts and risk analyses are for informational purposes only and do not constitute legal advice. Always consult a qualified solicitor before executing any legal document.

---

## 📄 Licence

MIT License — see [LICENSE](LICENSE) for details.

---

<div align="center">

*Built with LangChain · Google Gemini · ChromaDB · Streamlit · Python*

</div>
