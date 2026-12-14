"""Shared Streamlit callbacks and presentation helpers."""
from __future__ import annotations

from typing import Any, Literal

import pandas as pd
import streamlit as st

from backend.services import (
    DEFAULT_CUSTOMER_RECORDS,
    DEFAULT_POLICIES,
    DEFAULT_SYSTEM_PROMPT,
    appraise_customer_loan,
    normalize_customer_dataframe,
)
from .constants import TAB_AI_CONFIG, TAB_LOAN, TAB_QA


def _badge_color(tone: str) -> Literal["green", "orange", "red", "blue", "gray"]:
    if tone == "green":
        return "green"
    if tone in {"amber", "orange", "yellow"}:
        return "orange"
    if tone == "red":
        return "red"
    if tone == "blue":
        return "blue"
    return "gray"


def _decision_icon(code: str) -> str:
    if code == "APPROVE":
        return ":material/check_circle:"
    if code == "REVIEW_TERM":
        return ":material/schedule:"
    return ":material/error:"


def _short_decision_text(code: str) -> str:
    if code == "APPROVE":
        return "Đủ điều kiện duyệt"
    if code == "REVIEW_TERM":
        return "Cần rà soát kỳ hạn"
    return "Chưa đạt / Giảm mức"


def _reset_sample_customers() -> None:
    st.session_state.customers_df = normalize_customer_dataframe(
        pd.DataFrame(DEFAULT_CUSTOMER_RECORDS)
    )
    st.session_state.editor_rev += 1
    st.session_state.pop("last_uploaded_sig", None)


def _open_customer_in_loan_tab(customer_labels: list[str]) -> None:
    click = st.session_state.get("portfolio_open_btn")
    if click is not None and 0 <= click.row < len(customer_labels):
        st.session_state.active_customer_option = customer_labels[click.row]
        st.session_state.workspace_tab = TAB_LOAN


def _go_to_policies_tab() -> None:
    st.session_state.workspace_tab = TAB_AI_CONFIG


def _reset_ai_and_policies() -> None:
    st.session_state.policies_kb = [dict(p) for p in DEFAULT_POLICIES]
    st.session_state.system_prompt = DEFAULT_SYSTEM_PROMPT
    st.session_state.alpha_weight = 0.60


def _go_to_policy_qa() -> None:
    st.session_state.workspace_tab = TAB_QA


def _ask_policy_question(question_text: str) -> None:
    st.session_state.pending_qa_prompt = question_text
    st.session_state.workspace_tab = TAB_QA


def _apply_suggested_months(slider_key: str, months_val: int) -> None:
    st.session_state[slider_key] = months_val


def _reset_loan_simulation(ma_kh: str, amount: int, months: int, rate: float) -> None:
    st.session_state[f"sim_amt_{ma_kh}"] = amount
    st.session_state[f"sim_m_{ma_kh}"] = min(18, max(3, months))
    st.session_state[f"sim_r_{ma_kh}"] = rate


@st.dialog("Quy định nội bộ", width="medium", position="right", icon=":material/menu_book:")
def open_policy_drawer() -> None:
    st.caption(
        "Toàn bộ văn bản quy định nội bộ đang nạp trong bộ nhớ tìm kiếm Hybrid RAG để đối chiếu thẩm định và kiểm soát rủi ro."
    )
    if st.button(
        "Mở trang Cấu hình AI & Quy định",
        icon=":material/open_in_new:",
        type="primary",
        width="stretch",
        key="drawer_open_policies_tab",
    ):
        st.session_state.workspace_tab = TAB_AI_CONFIG
        st.rerun()
    for policy in st.session_state.policies_kb:
        with st.container(border=True):
            with st.container(horizontal=True, vertical_alignment="center"):
                st.badge(policy["chunk_id"], icon=":material/article:", color="blue")
                st.caption(policy["category"])
            st.markdown(f"**{policy['title']}**")
            st.markdown(policy["content"])


def _build_dti_sensitivity_chart(
    customer: dict[str, Any], amount: int, active_months: int, rate: float
) -> tuple[dict[str, Any], str]:
    candidate_terms = sorted({3, 6, 9, 12, 15, 18, int(active_months)})
    rows: list[dict[str, Any]] = []
    for term in candidate_terms:
        ev = appraise_customer_loan(
            customer,
            override_amount=amount,
            override_months=term,
            override_rate=rate,
        )
        rows.append(
            {
                "Kỳ hạn": f"{term}T*" if term == int(active_months) else f"{term}T",
                "Tổng DTI (%)": ev["combined_dti_pct"],
                "Trả góp mới (đ)": ev["new_installment_vnd"],
            }
        )
    df_chart = pd.DataFrame(rows)
    spec: dict[str, Any] = {
        "tooltip": {"trigger": "axis", "valueFormatter": "%.1f%%"},
        "grid": {"left": 48, "right": 24, "top": 36, "bottom": 32},
        "dataset": {"source": df_chart},
        "xAxis": {"type": "category"},
        "yAxis": {"type": "value", "axisLabel": {"formatter": "%.0f%%"}},
        "series": [
            {
                "type": "bar",
                "name": "Tổng DTI (%)",
                "barMaxWidth": 40,
                "encode": {"x": "Kỳ hạn", "y": "Tổng DTI (%)", "tooltip": ["Tổng DTI (%)"]},
                "markLine": {
                    "silent": True,
                    "symbol": "none",
                    "label": {"formatter": "{b}", "position": "insideEndTop"},
                    "data": [
                        {
                            "yAxis": 30,
                            "name": "An toàn (30%)",
                            "lineStyle": {"type": "dashed", "color": "#047857", "width": 1.5},
                        },
                        {
                            "yAxis": 40,
                            "name": "Trần rủi ro (40%)",
                            "lineStyle": {"type": "dashed", "color": "#B91C1C", "width": 1.5},
                        },
                    ],
                },
            }
        ],
    }
    alt_text = (
        f"Biểu đồ độ nhạy tỷ lệ DTI theo kỳ hạn từ 3 đến 18 tháng cho hồ sơ {customer['ma_kh']}, "
        f"đối chiếu ngưỡng an toàn 30% và trần rủi ro 40%"
    )
    return spec, alt_text


def _short_cf_label(label: str) -> str:
    if "Thiết yếu" in label:
        return "Chi phí Thiết yếu"
    return label


def _short_cf_status(tone: str) -> str:
    if tone == "green":
        return "Lành mạnh"
    if tone == "amber":
        return "Cần lưu ý"
    return "Cần điều chỉnh"


def _build_cashflow_comparison_chart(cf_eval: dict[str, Any], ma_kh: str) -> tuple[dict[str, Any], str]:
    chart_df = pd.DataFrame(
        [
            {
                "Hạng mục": _short_cf_label(r["label"]),
                "Thực tế (%)": r["share_pct"],
                "Định mức tối đa (%)": r["limit_pct"],
            }
            for r in cf_eval["rows"]
        ]
    )
    spec: dict[str, Any] = {
        "legend": {"top": 0},
        "tooltip": {"trigger": "axis", "valueFormatter": "%.1f%%"},
        "grid": {"left": 155, "right": 28, "top": 36, "bottom": 28},
        "dataset": {"source": chart_df},
        "xAxis": {"type": "value", "axisLabel": {"formatter": "%.0f%%"}},
        "yAxis": {"type": "category", "inverse": True},
        "series": [
            {
                "type": "bar",
                "name": "Thực tế (%)",
                "encode": {"x": "Thực tế (%)", "y": "Hạng mục", "tooltip": ["Thực tế (%)"]},
            },
            {
                "type": "bar",
                "name": "Định mức tối đa (%)",
                "encode": {
                    "x": "Định mức tối đa (%)",
                    "y": "Hạng mục",
                    "tooltip": ["Định mức tối đa (%)"],
                },
            },
        ],
    }
    alt_text = (
        f"So sánh tỷ trọng chi tiêu thực tế với định mức tối đa KB-06 cho hồ sơ {ma_kh}, "
        f"tổng chi {cf_eval['spent_pct']}% và tiết kiệm ròng {cf_eval['surplus_pct']}%"
    )
    return spec, alt_text
