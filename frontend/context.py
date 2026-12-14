"""Values shared between the FinGuard layout and tab renderers."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal

import pandas as pd


@dataclass(frozen=True)
class AppContext:
    active_customer: dict[str, Any]
    base_loan_eval: dict[str, Any]
    base_cf_eval: dict[str, Any]
    resolved_key: str
    active_provider: Literal["gemini", "groq", "none"]
    key_source_label: str
    customers_df: pd.DataFrame
    sample_xlsx_bytes: bytes
