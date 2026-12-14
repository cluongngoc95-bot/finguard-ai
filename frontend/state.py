"""Initialize the per-session state used by the FinGuard frontend."""
from __future__ import annotations

import pandas as pd
import streamlit as st

from backend.services import DEFAULT_CUSTOMER_RECORDS, DEFAULT_POLICIES, DEFAULT_SYSTEM_PROMPT, normalize_customer_dataframe


def initialize_session_state() -> None:
    st.session_state.setdefault(
        "customers_df", normalize_customer_dataframe(pd.DataFrame(DEFAULT_CUSTOMER_RECORDS))
    )
    st.session_state.setdefault("policies_kb", [dict(p) for p in DEFAULT_POLICIES])
    st.session_state.setdefault("system_prompt", DEFAULT_SYSTEM_PROMPT)
    st.session_state.setdefault("alpha_weight", 0.60)
    st.session_state.setdefault("custom_api_key", "")
    st.session_state.setdefault("force_offline", False)
    st.session_state.setdefault("api_check_result", None)
    st.session_state.setdefault("loan_ai_memo", {})
    st.session_state.setdefault("cashflow_ai_memo", {})
    st.session_state.setdefault("qa_history", [])
    st.session_state.setdefault("last_audit_meta", None)
    st.session_state.setdefault("editor_rev", 0)
