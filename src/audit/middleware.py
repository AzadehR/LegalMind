"""
audit/middleware.py
Transparent wrapper around every LangChain tool.
Intercepts input/output, calculates confidence, logs to DB.
Agents are unaware this wrapper exists.
"""
import uuid
import time
from typing import Callable, Any
from langchain.tools import Tool

from src.audit.confidence import calculate_confidence, parse_llm_confidence
from src.audit.logger import log_decision, start_session
from src.vectorstore import similarity_search


def _extract_chunks_for_tool(tool_name: str, tool_input: str) -> list:
    """Re-fetch the top chunks used for a given tool call (for evidence logging)."""
    try:
        if tool_name in ("SearchContracts", "AnalyzeRisk", "CompareContracts"):
            return similarity_search(tool_input, k=5)
    except Exception:
        pass
    return []


def wrap_tool(tool: Tool, session_id: str) -> Tool:
    """Return a new Tool that logs every call to the audit DB."""
    original_func: Callable = tool.func

    def audited_func(tool_input: str) -> Any:
        start = time.time()

        # ── Run original tool ─────────────────────────────────────────────
        output = original_func(tool_input)
        elapsed = round(time.time() - start, 2)

        # ── Gather evidence chunks ────────────────────────────────────────
        chunks = _extract_chunks_for_tool(tool.name, tool_input)

        # ── Confidence score ──────────────────────────────────────────────
        llm_score = parse_llm_confidence(str(output))
        confidence = calculate_confidence(chunks, tool.name, llm_score)

        # ── Log to DB ─────────────────────────────────────────────────────
        safe_chunks = [
            {
                "text": c.get("text", "")[:300],
                "score": c.get("score", 0.0),
                "source": c.get("metadata", {}).get("contract_name", "unknown"),
                "page": c.get("metadata", {}).get("page", "?"),
            }
            for c in chunks
        ]

        log_decision(
            session_id=session_id,
            tool_used=tool.name,
            user_input=tool_input,
            output_summary=str(output)[:800],
            evidence_chunks=safe_chunks,
            confidence=confidence,
            security_flags=[],          # SecurityGuard fills this separately
            anomaly_score=0.0,
        )

        return output

    return Tool(
        name=tool.name,
        func=audited_func,
        description=tool.description,
    )


def get_audited_tools(tools: list, session_id: str = None) -> tuple:
    """
    Wrap all tools with audit middleware.
    Returns (audited_tools_list, session_id).
    """
    if session_id is None:
        session_id = str(uuid.uuid4())[:8]
    start_session(session_id)
    audited = [wrap_tool(t, session_id) for t in tools]
    return audited, session_id
