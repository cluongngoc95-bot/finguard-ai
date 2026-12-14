from __future__ import annotations

import pandas as pd
import streamlit as st

from backend.services import _fmt_vnd, run_ai_appraisal
from frontend.context import AppContext
from frontend.helpers import _badge_color, _build_cashflow_comparison_chart

# Cashflow audit workflow
def render_cashflow_tab(tab_cashflow, context: AppContext) -> None:
    active_customer = context.active_customer
    base_cf_eval = context.base_cf_eval
    base_loan_eval = context.base_loan_eval
    resolved_key = context.resolved_key
    active_provider = context.active_provider
    if tab_cashflow.open:
        with tab_cashflow:
            st.subheader(
                f"Kiểm toán dòng tiền hàng tháng — {active_customer['ho_ten']} ({active_customer['ma_kh']})",
                icon=":material/account_balance_wallet:",
                anchor=False,
            )
            st.caption(
                "Đối chiếu cơ cấu chi tiêu thực tế của khách hàng với khung định mức an toàn 50/30/20 [KB-06] để đánh giá năng lực tích lũy và trả nợ bền vững."
            )

            cf_kpis = st.columns(3, gap="small")
            cf_kpis[0].metric(
                "Thu nhập ròng tháng",
                _fmt_vnd(base_cf_eval["income_vnd"]),
                "Cơ sở 100% ngân sách tháng",
                delta_color="gray",
                delta_arrow="off",
                icon=":material/payments:",
                border=True,
                height="stretch",
            )
            cf_kpis[1].metric(
                "Tổng chi & trả góp hiện hữu",
                _fmt_vnd(base_cf_eval["total_spent_vnd"]),
                f"Chiếm {base_cf_eval['spent_pct']}% thu nhập",
                delta_color="gray",
                delta_arrow="off",
                icon=":material/receipt_long:",
                border=True,
                height="stretch",
            )
            cf_kpis[2].metric(
                "Dư tích lũy ròng",
                _fmt_vnd(base_cf_eval["net_surplus_vnd"]),
                f"{base_cf_eval['surplus_pct']}% thu nhập (Chuẩn ≥ 20%)",
                delta_color="green" if base_cf_eval["surplus_pct"] >= 20.0 else "orange",
                delta_arrow="off",
                icon=":material/savings:",
                border=True,
                height="stretch",
            )

            cf_col1, cf_col2 = st.columns([1.25, 1.0], gap="large")
            with cf_col1:
                with st.container(border=True):
                    with st.container(horizontal=True, vertical_alignment="center"):
                        st.markdown("**So sánh tỷ trọng chi tiêu thực tế với định mức quy chế**")
                        with st.container(horizontal=True, horizontal_alignment="right", width="content"):
                            st.badge(
                                base_cf_eval["overall_label"],
                                color=_badge_color(base_cf_eval["overall_tone"]),
                            )

                    cf_spec, cf_alt = _build_cashflow_comparison_chart(base_cf_eval, active_customer["ma_kh"])
                    st.echarts_chart(
                        cf_spec,
                        height=250,
                        key=f"cf_chart_{active_customer['ma_kh']}",
                        alt=cf_alt,
                    )

                    cf_table_df = pd.DataFrame(
                        [
                            {
                                "Hạng mục": r["label"],
                                "Thực tế (đ)": r["amount_vnd"],
                                "Tỷ trọng (%)": r["share_pct"],
                                "Định mức (%)": r["limit_pct"],
                                "Vượt ngưỡng (đ)": r["over_vnd"],
                                "Đánh giá": r["status_vi"],
                            }
                            for r in base_cf_eval["rows"]
                        ]
                    )
                    st.dataframe(
                        cf_table_df,
                        width="stretch",
                        hide_index=True,
                        alt=f"Chi tiết các hạng mục chi tiêu và mức chênh lệch định mức KB-06 cho hồ sơ {active_customer['ma_kh']}",
                        column_config={
                            "Hạng mục": st.column_config.TextColumn("Hạng mục chi tiêu", width="medium"),
                            "Thực tế (đ)": st.column_config.NumberColumn("Thực tế (đ)", format="%,d đ"),
                            "Tỷ trọng (%)": st.column_config.NumberColumn("Tỷ trọng (%)", format="%.1f%%"),
                            "Định mức (%)": st.column_config.NumberColumn("Định mức tối đa", format="%.1f%%"),
                            "Vượt ngưỡng (đ)": st.column_config.NumberColumn("Vượt ngưỡng (đ)", format="%,d đ"),
                            "Đánh giá": st.column_config.TextColumn("Trạng thái"),
                        },
                    )

            with cf_col2:
                with st.container(border=True):
                    st.markdown("**Báo cáo kiểm toán & khuyến nghị dòng tiền**")
                    st.caption(
                        "Đối chiếu số liệu vượt ngưỡng từng nhóm chi tiêu với quy định [KB-06] để xuất nhận xét đính kèm hồ sơ."
                    )
                    if st.button(
                        "Tạo báo cáo kiểm toán dòng tiền",
                        icon=":material/fact_check:",
                        type="primary",
                        width="stretch",
                        key="btn_run_cf_ai",
                        help="Kiểm toán từng nhóm chi tiêu theo chuẩn 50/30/20 và tổng hợp khuyến nghị xử lý rủi ro.",
                    ):
                        q_cf = f"Phân tích chi tiêu tháng này của khách hàng {active_customer['ho_ten']} và cảnh báo khoản vượt định mức rủi ro theo quy định."
                        with st.spinner("Đang kiểm toán cơ cấu dòng tiền..."):
                            cf_res, cf_ret, cf_mode, cf_warn = run_ai_appraisal(
                                "CASHFLOW_MEMO",
                                q_cf,
                                active_customer,
                                base_loan_eval,
                                base_cf_eval,
                                st.session_state.policies_kb,
                                st.session_state.alpha_weight,
                                st.session_state.system_prompt,
                                resolved_key,
                                active_provider,
                                st.session_state.force_offline,
                            )
                            st.session_state.cashflow_ai_memo[active_customer["ma_kh"]] = (
                                cf_res,
                                cf_ret,
                                cf_mode,
                                cf_warn,
                            )
                            st.session_state.last_audit_meta = {
                                "ma_kh": active_customer["ma_kh"],
                                "faithfulness": cf_res.faithfulness_score,
                                "is_trap": False,
                            }

                    saved_cf = st.session_state.cashflow_ai_memo.get(active_customer["ma_kh"])
                    if saved_cf:
                        c_res, c_ret, c_mode, c_warn = saved_cf
                        st.caption(
                            f"Nguồn xử lý: {c_mode} · Đối chiếu [KB-06] trong {c_ret['latency_ms']} ms · Độ bám sát: {c_res.faithfulness_score}%"
                        )
                        if c_warn:
                            st.warning(f"Lưu ý API: {c_warn}")
                        st.markdown(c_res.answer_vi)
                        with st.expander("Căn cứ kiểm toán", icon=":material/policy:"):
                            st.caption(c_res.audit_reason)
                    else:
                        st.info(
                            "Nhấn **Tạo báo cáo kiểm toán dòng tiền** để xuất nhận xét chi tiết đính kèm hồ sơ thẩm định.",
                            icon=":material/info:",
                        )
