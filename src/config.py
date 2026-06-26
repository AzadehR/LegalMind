"""
Central configuration for LegalMind - Agentic RAG Contract Analysis System
"""
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# ── Paths ─────────────────────────────────────────────────────────────────────
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
CONTRACTS_DIR = DATA_DIR / "sample_contracts"
CHROMA_DIR = DATA_DIR / "chroma_db"
OUTPUT_DIR = BASE_DIR / "outputs"

for d in [DATA_DIR, CONTRACTS_DIR, CHROMA_DIR, OUTPUT_DIR]:
    d.mkdir(parents=True, exist_ok=True)

# ── API Keys ──────────────────────────────────────────────────────────────────
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY", "")

# ── Model Settings ────────────────────────────────────────────────────────────
GEMINI_MODEL = "gemini-1.5-flash"
EMBEDDING_MODEL = "models/text-embedding-004"

# ── RAG Settings ──────────────────────────────────────────────────────────────
CHUNK_SIZE = 1000
CHUNK_OVERLAP = 200
RETRIEVAL_K = 5           # top-k chunks per query
RERANK_TOP_N = 3          # after reranking

# ── ChromaDB ──────────────────────────────────────────────────────────────────
CHROMA_COLLECTION = "legal_contracts"

# ── Email / Human-in-the-Loop ─────────────────────────────────────────────────
SMTP_HOST = os.getenv("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER = os.getenv("SMTP_USER", "")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
REVIEWER_EMAIL = os.getenv("REVIEWER_EMAIL", "reviewer@example.com")
APP_BASE_URL = os.getenv("APP_BASE_URL", "http://localhost:8501")

# ── Payment Monitor ───────────────────────────────────────────────────────────
PAYMENT_ALERT_DAYS_BEFORE = 7   # notify N days before due date
SCHEDULER_HOUR = 9               # run daily at 09:00

# ── Contract Generator ────────────────────────────────────────────────────────
CONTRACT_TYPES = ["NDA", "Service Agreement", "Employment", "Partnership", "Vendor"]
GOVERNING_LAWS = ["England & Wales", "Scotland", "New York (USA)", "California (USA)", "Other"]
