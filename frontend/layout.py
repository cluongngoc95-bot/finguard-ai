"""Shared sidebar, header, and global overlay rendering."""
from __future__ import annotations

from typing import Any, Literal

import pandas as pd
import streamlit as st

from backend.services import (
    DEFAULT_CUSTOMER_RECORDS,
    _fmt_vnd,
    appraise_customer_loan,
    audit_customer_cashflow,
    dataframe_to_xlsx_bytes,
    resolve_live_credentials,
)
from .context import AppContext
from .helpers import (
    _badge_color,
    _decision_icon,
    _go_to_policies_tab,
    _go_to_policy_qa,
    _reset_sample_customers,
    _short_decision_text,
    open_policy_drawer,
)


def render_app_shell() -> AppContext:
    resolved_key, active_provider, key_source_label = resolve_live_credentials(st.session_state.custom_api_key)
    customers_df: pd.DataFrame = st.session_state.customers_df
    sample_xlsx_bytes = dataframe_to_xlsx_bytes(pd.DataFrame(DEFAULT_CUSTOMER_RECORDS))

    # ---------------------------------------------------------------------------
    # 7. Thanh bên (Sidebar): Hồ sơ đang chọn & Tải mẫu Excel
    # ---------------------------------------------------------------------------

    with st.sidebar:
        st.subheader("Hồ sơ thẩm định", icon=":material/folder_shared:", anchor=False)
        st.caption("Chọn hồ sơ từ danh mục để đồng bộ dữ liệu trên toàn bộ phân hệ nghiệp vụ.")

        customer_options = [
            f"{row['ma_kh']} · {row['ho_ten']}" for _, row in customers_df.iterrows()
        ]
        has_customers = len(customer_options) > 0
        if has_customers:
            if (
                "active_customer_option" not in st.session_state
                or st.session_state.active_customer_option not in customer_options
            ):
                st.session_state.active_customer_option = customer_options[0]

            selected_label = st.selectbox(
                "Hồ sơ đang làm việc",
                options=customer_options,
                key="active_customer_option",
                help="Dữ liệu của khách hàng được chọn sẽ đồng bộ sang các phân hệ Thẩm định khoản vay, Kiểm toán dòng tiền và Tra cứu quy chế.",
            )
            selected_idx = customer_options.index(selected_label)
            active_customer: dict[str, Any] = customers_df.iloc[selected_idx].to_dict()
        else:
            st.warning("Danh mục hồ sơ đang trống.", icon=":material/warning:")
            active_customer = dict(DEFAULT_CUSTOMER_RECORDS[0])

        base_loan_eval = appraise_customer_loan(active_customer)
        base_cf_eval = audit_customer_cashflow(active_customer)

        with st.container(border=True):
            with st.container(horizontal=True, vertical_alignment="center"):
                st.markdown(f"**{active_customer['ho_ten']}**")
                with st.container(horizontal=True, horizontal_alignment="right", width="content"):
                    st.badge(active_customer["ma_kh"], color="blue")

            ekyc_md = (
                ":green-badge[:material/verified: Đạt eKYC]"
                if base_loan_eval["ekyc_ok"]
                else ":red-badge[:material/warning: Chưa đối khớp]"
            )
            st.table(
                {
                    "Nghề": active_customer["nghe_nghiep"],
                    "Tín dụng": f"**{active_customer['diem_tin_dung']}** / 900",
                    "eKYC": ekyc_md,
                    "Thu nhập": _fmt_vnd(active_customer["thu_nhap_thang"]),
                    "Xin vay": f"{_fmt_vnd(active_customer['so_tien_vay'])} ({active_customer['ky_han_thang']}T)",
                },
                border="horizontal",
                width="stretch",
                alt=f"Thông tin tóm tắt hồ sơ {active_customer['ma_kh']}",
            )
            st.badge(
                base_loan_eval["decision_label"],
                icon=_decision_icon(base_loan_eval["decision_code"]),
                color=_badge_color(base_loan_eval["badge_tone"]),
                help="Kết quả sơ duyệt tự động theo công thức DTI, hạn mức và điều kiện eKYC.",
            )

        st.download_button(
            label="Tải tệp Excel mẫu (.xlsx)",
            data=sample_xlsx_bytes,
            file_name="mau_ho_so_tham_dinh_momo.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            icon=":material/download:",
            width="stretch",
            key="dl_sample_sidebar",
            help="Tải bảng dữ liệu mẫu gồm 5 hồ sơ chuẩn 14 cột để tham khảo hoặc nhập liệu hàng loạt.",
        )
        st.caption(
            "Mọi số liệu tài chính được tính bằng công thức Python cố định và đối chiếu trên Kho Quy chế KB-01..KB-06."
        )

    # ---------------------------------------------------------------------------
    # 8. Thanh Tiêu đề Quản trị & 4 Thẻ Chỉ số Tóm tắt Hồ sơ
    # ---------------------------------------------------------------------------

    last_meta = st.session_state.last_audit_meta
    if last_meta and last_meta.get("ma_kh") == active_customer["ma_kh"]:
        faith_score_num = int(last_meta["faithfulness"])
        faith_display = f"{faith_score_num}%"
        faith_note = (
            "Đã chặn sai quy chế"
            if last_meta.get("is_trap")
            else "Kiểm chứng gần nhất"
        )
    else:
        faith_score_num = 96
        faith_display = "96%"
        faith_note = "Chuẩn KB-01..KB-06"

    faith_delta_color: Literal["green", "orange", "red"] = (
        "red" if faith_score_num < 40 else ("orange" if faith_score_num < 75 else "green")
    )
    loan_delta_color: Literal["green", "orange", "red"] = _badge_color(base_loan_eval["badge_tone"])  # type: ignore[assignment]

    with st.container(border=True, key="executive_header"):
        with st.container(horizontal=True, vertical_alignment="center"):
            st.markdown(":blue-badge[:material/verified_user: KHỐI QUẢN TRỊ RỦI RO TÍN DỤNG]")
            with st.container(horizontal=True, horizontal_alignment="right", vertical_alignment="center", width="content"):
                header_action = st.menu_button(
                    ":material/more_vert:",
                    [
                        ":material/menu_book: Xem quy định nội bộ",
                        ":material/restart_alt: Khôi phục danh sách mẫu",
                    ],
                    type="tertiary",
                    help="Tác vụ quản trị nhanh",
                    key="header_governance_menu",
                )

        hdr_left, hdr_right = st.columns([1.85, 1.35], vertical_alignment="center", gap="medium")
        with hdr_left:
            st.title(
                "FinGuard · Quản trị Thẩm định Tín dụng",
                icon=":material/account_balance:",
                anchor=False,
            )
            st.caption(
                "Cổng nghiệp vụ quản trị danh mục hồ sơ, kiểm soát tỷ lệ nợ DTI, kiểm toán dòng tiền và tra cứu quy chế nội bộ."
            )
        with hdr_right:
            with st.container(horizontal=True, horizontal_alignment="right", vertical_alignment="center"):
                st.button(
                    "Quy định & Cấu hình AI",
                    icon=":material/tune:",
                    type="secondary",
                    key="header_view_policies_btn",
                    on_click=_go_to_policies_tab,
                    help="Mở trang Cấu hình AI gồm hệ thống quy định tài chính nội bộ và thông số kỹ thuật AI.",
                )
                st.button(
                    "Hỏi đáp Quy chế",
                    icon=":material/forum:",
                    type="primary",
                    key="header_qa_bubble",
                    on_click=_go_to_policy_qa,
                    help="Dẫn thẳng vào mục Tra cứu & Hỏi đáp nghiệp vụ (KB-01..KB-06).",
                )
            st.caption(
                "Tra cứu nhanh quy định nội bộ hoặc mở trợ lý hỏi đáp",
                text_alignment="right",
            )

    if header_action == ":material/menu_book: Xem quy định nội bộ":
        open_policy_drawer()
    elif header_action == ":material/restart_alt: Khôi phục danh sách mẫu":
        _reset_sample_customers()
        st.rerun()

    dti_status_txt = (
        "An toàn (≤ 30%)"
        if base_loan_eval["combined_dti_pct"] <= 30.0
        else ("Lưu ý (30%–40%)" if base_loan_eval["combined_dti_pct"] <= 40.0 else "Vượt ngưỡng (> 40%)")
    )
    ekyc_short_txt = "Đạt Sinh trắc học" if base_loan_eval["ekyc_ok"] else "Thiếu đối khớp NFC"

    kpi_cols = st.columns(4, gap="small")
    kpi_cols[0].metric(
        label="Hồ sơ đang thẩm định",
        value=active_customer["ma_kh"],
        delta=active_customer["ho_ten"],
        delta_color="gray",
        delta_arrow="off",
        icon=":material/badge:",
        border=True,
        height="stretch",
        help=f"Điểm tín dụng: {active_customer['diem_tin_dung']} · Thu nhập: {_fmt_vnd(active_customer['thu_nhap_thang'])}",
    )
    kpi_cols[1].metric(
        label="Tỷ lệ Nợ / Thu nhập (DTI)",
        value=f"{base_loan_eval['combined_dti_pct']}%",
        delta=dti_status_txt,
        delta_color=loan_delta_color,
        delta_arrow="off",
        icon=":material/monitoring:",
        border=True,
        height="stretch",
        help=f"Tổng nghĩa vụ trả nợ hàng tháng: {_fmt_vnd(base_loan_eval['combined_debt_vnd'])}. An toàn ≤ 30%, tối đa 40% [KB-03].",
    )
    kpi_cols[2].metric(
        label="Độ bám sát quy chế",
        value=faith_display,
        delta=faith_note,
        delta_color=faith_delta_color,
        delta_arrow="off",
        icon=":material/fact_check:",
        border=True,
        height="stretch",
        help="Chỉ số Faithfulness (0–100%) đánh giá mức độ bám sát văn bản quy chế gốc.",
    )
    kpi_cols[3].metric(
        label="Đề xuất sơ duyệt",
        value=_short_decision_text(base_loan_eval["decision_code"]),
        delta=ekyc_short_txt,
        delta_color=loan_delta_color,
        delta_arrow="off",
        icon=":material/gavel:",
        border=True,
        height="stretch",
        help="Tổng hợp tự động từ ngưỡng DTI [KB-03], trần 50 triệu [KB-02] và đối khớp sinh trắc học [KB-04].",
    )

    return AppContext(
        active_customer=active_customer,
        base_loan_eval=base_loan_eval,
        base_cf_eval=base_cf_eval,
        resolved_key=resolved_key,
        active_provider=active_provider,
        key_source_label=key_source_label,
        customers_df=customers_df,
        sample_xlsx_bytes=sample_xlsx_bytes,
    )


def render_global_overlays(tab_policy) -> None:
    if not tab_policy.open:
        st.button(
            "Tra cứu Quy chế",
            icon=":material/chat_bubble:",
            type="primary",
            key="floating_qa_bubble",
            on_click=_go_to_policy_qa,
            help="Bong bóng chat: Mở thẳng mục Tra cứu quy chế & Hỏi đáp nghiệp vụ (KB-01..KB-06).",
        )

    is_dark_theme = getattr(st.context.theme, "type", "light") == "dark"
    header_bg = (
        "linear-gradient(135deg, #0F172A 0%, #111827 60%, #172554 100%)"
        if is_dark_theme
        else "linear-gradient(135deg, #F8FAFC 0%, #FFFFFF 60%, #EFF6FF 100%)"
    )
    header_accent = "#3B82F6" if is_dark_theme else "#1E3A8A"
    header_shadow = (
        "0 4px 14px rgba(2, 6, 23, 0.45)"
        if is_dark_theme
        else "0 2px 10px rgba(15, 23, 42, 0.06)"
    )
    bubble_bg = "#2563EB" if is_dark_theme else "#1E3A8A"
    bubble_hover = "#1D4ED8" if is_dark_theme else "#1E40AF"

    st.html(
        f"""
        <style>
          .st-key-executive_header {{
            background: {header_bg};
            border-left: 5px solid {header_accent};
            border-radius: 10px;
            box-shadow: {header_shadow};
          }}
          .st-key-header_qa_bubble button {{
            border-radius: 18px 18px 4px 18px;
            padding: 0.55rem 1.15rem;
            font-weight: 600;
            box-shadow: 0 4px 12px rgba(30, 58, 138, 0.22);
            transition: transform 0.15s ease, box-shadow 0.15s ease;
          }}
          .st-key-header_qa_bubble button:hover {{
            transform: translateY(-1px);
            box-shadow: 0 6px 16px rgba(30, 58, 138, 0.30);
          }}
          .st-key-floating_qa_bubble {{
            position: fixed;
            right: 24px;
            bottom: 24px;
            z-index: 999;
            width: auto !important;
          }}
          .st-key-floating_qa_bubble button {{
            background: {bubble_bg};
            border-radius: 22px 22px 4px 22px;
            padding: 0.65rem 1.2rem;
            font-weight: 600;
            border: 1px solid rgba(255, 255, 255, 0.2);
            box-shadow: 0 10px 24px rgba(15, 23, 42, 0.24), 0 2px 8px rgba(30, 58, 138, 0.28);
            transition: transform 0.15s ease, background 0.15s ease, box-shadow 0.15s ease;
          }}
          .st-key-floating_qa_bubble button:hover {{
            background: {bubble_hover};
            transform: translateY(-2px);
            box-shadow: 0 12px 28px rgba(15, 23, 42, 0.30);
          }}
          @media (max-width: 640px) {{
            .st-key-floating_qa_bubble {{
              right: 14px;
              bottom: 14px;
            }}
          }}
        </style>
        """
    )
