"""Stable imports for the FinGuard backend service layer.

Implementation is grouped by responsibility in config, excel, credit, policies, and ai.
"""
from __future__ import annotations

from .config import (
    COLUMN_LABELS_VI,
    DEFAULT_CUSTOMER_RECORDS,
    DEFAULT_POLICIES,
    DEFAULT_SYSTEM_PROMPT,
    EXCEL_SAMPLE_PATH,
    GEMINI_CANDIDATE_MODELS,
    GROQ_EXCLUDED_KEYWORDS,
    GROQ_PREFERRED_KEYWORDS,
    LABEL_TO_KEY_VI,
    PROJECT_ROOT,
    _TRAP_PATTERNS,
)
from .credit import _fmt_vnd, appraise_customer_loan, audit_customer_cashflow
from .excel import (
    _col_letter,
    _col_letters_to_idx,
    dataframe_to_xlsx_bytes,
    ensure_sample_excel_on_disk,
    normalize_customer_dataframe,
    xlsx_bytes_to_dataframe,
)
from .policies import build_dual_vi_text, is_hallucination_trap_query, retrieve_hybrid_policies, strip_vi_accents
from .ai import (
    FinGuardAuditSchema,
    _call_gemini_structured,
    _call_groq_structured,
    _coerce_audit_schema,
    _discover_groq_chat_models,
    _extract_json_object,
    _is_placeholder_key,
    _read_env_files,
    _sanitize_error_msg,
    generate_internal_fallback,
    resolve_live_credentials,
    run_ai_appraisal,
    test_live_api,
)

__all__ = [
    "COLUMN_LABELS_VI",
    "DEFAULT_CUSTOMER_RECORDS",
    "DEFAULT_POLICIES",
    "DEFAULT_SYSTEM_PROMPT",
    "EXCEL_SAMPLE_PATH",
    "FinGuardAuditSchema",
    "GEMINI_CANDIDATE_MODELS",
    "GROQ_EXCLUDED_KEYWORDS",
    "GROQ_PREFERRED_KEYWORDS",
    "LABEL_TO_KEY_VI",
    "PROJECT_ROOT",
    "_TRAP_PATTERNS",
    "_call_gemini_structured",
    "_call_groq_structured",
    "_coerce_audit_schema",
    "_col_letter",
    "_col_letters_to_idx",
    "_discover_groq_chat_models",
    "_extract_json_object",
    "_fmt_vnd",
    "_is_placeholder_key",
    "_read_env_files",
    "_sanitize_error_msg",
    "appraise_customer_loan",
    "audit_customer_cashflow",
    "build_dual_vi_text",
    "dataframe_to_xlsx_bytes",
    "ensure_sample_excel_on_disk",
    "generate_internal_fallback",
    "is_hallucination_trap_query",
    "normalize_customer_dataframe",
    "resolve_live_credentials",
    "retrieve_hybrid_policies",
    "run_ai_appraisal",
    "strip_vi_accents",
    "test_live_api",
    "xlsx_bytes_to_dataframe",
]
