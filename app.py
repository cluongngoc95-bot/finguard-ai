"""FinGuard Governance — Hệ thống Thẩm định Tín dụng & Kiểm soát Tuân thủ Nội bộ.

Giao diện quản trị tín dụng chuẩn doanh nghiệp (Enterprise Credit Risk & Compliance):
- Quản lý danh mục hồ sơ khách hàng (.xlsx tải mẫu, chỉnh sửa trực tiếp, tải lên/xuất file)
- Các phân hệ nghiệp vụ: Danh mục hồ sơ | Thẩm định khoản vay | Kiểm toán dòng tiền | Tra cứu quy chế & Hỏi đáp | Quản trị hệ thống
- Biểu đồ phân tích ngưỡng DTI & định mức chi tiêu bằng Apache ECharts
- Hỗ trợ tự động cả Live API (Groq / Google Gemini) và Bộ máy Quy tắc Nội bộ (Offline)
"""

from __future__ import annotations

import streamlit as st

# Keep page configuration as the first Streamlit call.
st.set_page_config(
    page_title="FinGuard · Hệ thống Thẩm định Tín dụng & Quản trị Rủi ro",
    page_icon=":material/account_balance:",
    layout="wide",
    initial_sidebar_state="expanded",
)

from backend.services import ensure_sample_excel_on_disk
from frontend.constants import TAB_LABELS
from frontend.layout import render_app_shell, render_global_overlays
from frontend.pages.admin import render_admin_tab
from frontend.pages.cashflow import render_cashflow_tab
from frontend.pages.loan import render_loan_tab
from frontend.pages.portfolio import render_portfolio_tab
from frontend.pages.qa import render_qa_tab
from frontend.state import initialize_session_state

ensure_sample_excel_on_disk()
initialize_session_state()

context = render_app_shell()

tab_excel, tab_loan, tab_cashflow, tab_policy, tab_dev = st.tabs(
    TAB_LABELS, key="workspace_tab", on_change="rerun"
)

render_portfolio_tab(tab_excel, context)
render_loan_tab(tab_loan, context)
render_cashflow_tab(tab_cashflow, context)
render_qa_tab(tab_policy, context)
render_admin_tab(tab_dev, context)
render_global_overlays(tab_policy)
