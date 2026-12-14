from __future__ import annotations

import streamlit as st

from backend.services import _fmt_vnd, appraise_customer_loan, run_ai_appraisal
from frontend.context import AppContext
from frontend.helpers import (
    _apply_suggested_months,
    _badge_color,
    _build_dti_sensitivity_chart,
    _decision_icon,
    _reset_loan_simulation,
)

# Loan appraisal and DTI workflow
def render_loan_tab(tab_loan, context: AppContext) -> None:
    active_customer = context.active_customer
    base_cf_eval = context.base_cf_eval
    resolved_key = context.resolved_key
    active_provider = context.active_provider
    if tab_loan.open:
        with tab_loan:
            with st.container(horizontal=True, vertical_alignment="center"):
                with st.container(gap=None):
                    st.subheader(
                        f"Thẩm định phương án vay — {active_customer['ho_ten']} ({active_customer['ma_kh']})",
                        icon=":material/calculate:",
                        anchor=False,
                    )
                    st.caption(
                        "Tính toán nghĩa vụ trả nợ hàng tháng theo công thức cố định, phân tích độ nhạy DTI theo kỳ hạn và soạn tờ trình thẩm định."
                    )

            loan_left, loan_right = st.columns([1.0, 1.35], gap="large")
            with loan_left:
                with st.container(border=True):
                    with st.container(horizontal=True, vertical_alignment="center"):
                        st.markdown("**Tham số đề xuất vay**")
                        with st.container(horizontal=True, horizontal_alignment="right", width="content"):
                            st.button(
                                "Đặt lại",
                                icon=":material/restart_alt:",
                                type="tertiary",
                                key=f"btn_reset_sim_{active_customer['ma_kh']}",
                                on_click=_reset_loan_simulation,
                                args=(
                                    active_customer["ma_kh"],
                                    int(active_customer["so_tien_vay"]),
                                    int(active_customer["ky_han_thang"]),
                                    float(active_customer["lai_suat_thang"]),
                                ),
                                help="Khôi phục thông số mô phỏng về đúng giá trị gốc trong bảng Excel.",
                            )

                    sim_amount = st.number_input(
                        "Số tiền đề xuất vay (VNĐ)",
                        min_value=1_000_000,
                        max_value=100_000_000,
                        value=int(active_customer["so_tien_vay"]),
                        step=1_000_000,
                        key=f"sim_amt_{active_customer['ma_kh']}",
                        help="Theo quy chế [KB-02], hạn mức Vay Nhanh từ 2.000.000 đ đến tối đa 50.000.000 đ.",
                    )
                    sim_months = st.slider(
                        "Kỳ hạn trả góp (tháng)",
                        min_value=3,
                        max_value=18,
                        value=min(18, max(3, int(active_customer["ky_han_thang"]))),
                        step=1,
                        key=f"sim_m_{active_customer['ma_kh']}",
                        help="Tăng kỳ hạn giúp giảm tiền gốc hàng tháng và hạ tỷ lệ DTI về ngưỡng an toàn ≤ 30%.",
                    )
                    sim_rate = st.number_input(
                        "Lãi suất áp dụng (%/tháng)",
                        min_value=0.5,
                        max_value=5.0,
                        value=float(active_customer["lai_suat_thang"]),
                        step=0.1,
                        format="%.2f",
                        key=f"sim_r_{active_customer['ma_kh']}",
                        help="Khung lãi suất chuẩn Vay Nhanh: 2.1%–2.9%/tháng [KB-02].",
                    )

                    sim_eval = appraise_customer_loan(
                        active_customer,
                        override_amount=int(sim_amount),
                        override_months=int(sim_months),
                        override_rate=float(sim_rate),
                    )

                    st.table(
                        {
                            "Thu nhập ròng tháng": _fmt_vnd(sim_eval["income_vnd"]),
                            "Trả góp hiện hữu": _fmt_vnd(sim_eval["existing_debt_vnd"]),
                            "Điểm tín dụng": f"**{sim_eval['credit_score']}** điểm",
                            "Xác thực eKYC": active_customer["ekyc_status"],
                        },
                        border="horizontal",
                        width="stretch",
                        alt=f"Thông số nền tảng của khách hàng {active_customer['ma_kh']}",
                    )

                    run_loan_ai = st.button(
                        "Lập tờ trình nhận xét thẩm định",
                        icon=":material/description:",
                        type="primary",
                        width="stretch",
                        key="btn_run_loan_ai",
                        help="Tổng hợp số liệu Python và đối chiếu Top-3 văn bản quy chế từ Hybrid RAG để lập tờ trình thẩm định.",
                    )

            with loan_right:
                with st.container(border=True):
                    with st.container(horizontal=True, vertical_alignment="center"):
                        st.markdown("**Kết quả tính toán nghĩa vụ trả nợ & ngưỡng DTI**")
                        with st.container(horizontal=True, horizontal_alignment="right", width="content"):
                            st.badge(
                                sim_eval["decision_label"],
                                icon=_decision_icon(sim_eval["decision_code"]),
                                color=_badge_color(sim_eval["badge_tone"]),
                            )

                    m_cols = st.columns(3, gap="small")
                    m_cols[0].metric(
                        "Trả góp mới / tháng",
                        _fmt_vnd(sim_eval["new_installment_vnd"]),
                        f"Gốc {_fmt_vnd(sim_eval['monthly_principal_vnd'])}",
                        delta_color="gray",
                        delta_arrow="off",
                        border=True,
                        height="stretch",
                        help=f"Gốc {_fmt_vnd(sim_eval['monthly_principal_vnd'])} + Lãi {_fmt_vnd(sim_eval['monthly_interest_vnd'])} mỗi tháng.",
                    )
                    m_cols[1].metric(
                        "Tổng nợ cũ + mới / tháng",
                        _fmt_vnd(sim_eval["combined_debt_vnd"]),
                        f"DTI: {sim_eval['combined_dti_pct']}% (≤ 30%)",
                        delta_color=_badge_color(sim_eval["badge_tone"]),  # type: ignore[arg-type]
                        delta_arrow="off",
                        border=True,
                        height="stretch",
                        help=f"Bao gồm trả góp cũ {_fmt_vnd(sim_eval['existing_debt_vnd'])} và trả góp mới {_fmt_vnd(sim_eval['new_installment_vnd'])}.",
                    )
                    m_cols[2].metric(
                        "Tổng hoàn trả cả kỳ",
                        _fmt_vnd(sim_eval["total_repayable_vnd"]),
                        f"Lãi: {_fmt_vnd(sim_eval['total_interest_vnd'])}",
                        delta_color="gray",
                        delta_arrow="off",
                        border=True,
                        height="stretch",
                    )

                    dti_spec, dti_alt = _build_dti_sensitivity_chart(
                        active_customer, int(sim_amount), int(sim_months), float(sim_rate)
                    )
                    st.caption("Phân tích độ nhạy tỷ lệ DTI (%) theo kỳ hạn vay (* đánh dấu kỳ hạn đang chọn)")
                    st.echarts_chart(
                        dti_spec,
                        height=230,
                        key=f"dti_chart_{active_customer['ma_kh']}",
                        alt=dti_alt,
                    )

                    st.markdown("**Đánh giá điều kiện quy chế (`KB-02`, `KB-03`, `KB-04`):**")
                    st.markdown("\n".join(f"- {r}" for r in sim_eval["reasons"]))

                    if sim_eval["suggested_months"]:
                        with st.container(horizontal=True, vertical_alignment="center"):
                            st.info(
                                f"Khuyến nghị cấu trúc lại kỳ hạn: nâng lên **{sim_eval['suggested_months']} tháng** để hạ DTI về ngưỡng an toàn ≤ 30%.",
                                icon=":material/lightbulb:",
                            )
                            st.button(
                                f"Áp dụng {sim_eval['suggested_months']} tháng",
                                icon=":material/check:",
                                key=f"btn_apply_term_{active_customer['ma_kh']}",
                                on_click=_apply_suggested_months,
                                args=(f"sim_m_{active_customer['ma_kh']}", int(sim_eval["suggested_months"])),
                            )

                memo_key = f"{active_customer['ma_kh']}_{sim_amount}_{sim_months}_{sim_rate}"
                if run_loan_ai:
                    q_loan = (
                        f"Soạn nhận xét tờ trình thẩm định khoản vay {_fmt_vnd(sim_amount)} kỳ hạn {sim_months} tháng "
                        f"lãi {sim_rate}%/tháng cho khách hàng {active_customer['ho_ten']} thu nhập {_fmt_vnd(active_customer['thu_nhap_thang'])}, "
                        f"eKYC: {active_customer['ekyc_status']}."
                    )
                    with st.spinner("Đang đối chiếu quy chế và soạn tờ trình thẩm định..."):
                        audit_res, ret_info, mode_used, warn_msg = run_ai_appraisal(
                            "LOAN_MEMO",
                            q_loan,
                            active_customer,
                            sim_eval,
                            base_cf_eval,
                            st.session_state.policies_kb,
                            st.session_state.alpha_weight,
                            st.session_state.system_prompt,
                            resolved_key,
                            active_provider,
                            st.session_state.force_offline,
                        )
                        st.session_state.loan_ai_memo[memo_key] = (audit_res, ret_info, mode_used, warn_msg)
                        st.session_state.last_audit_meta = {
                            "ma_kh": active_customer["ma_kh"],
                            "faithfulness": audit_res.faithfulness_score,
                            "is_trap": False,
                        }

                if memo_key in st.session_state.loan_ai_memo:
                    m_res, m_ret, m_mode, m_warn = st.session_state.loan_ai_memo[memo_key]
                    with st.container(border=True):
                        with st.container(horizontal=True, vertical_alignment="center"):
                            st.markdown("**Tờ trình nhận xét thẩm định**")
                            with st.container(horizontal=True, horizontal_alignment="right", width="content"):
                                st.badge(
                                    f"Độ bám sát: {m_res.faithfulness_score}%",
                                    icon=":material/fact_check:",
                                    color="green" if m_res.faithfulness_score >= 75 else "orange",
                                )
                        st.caption(f"Nguồn xử lý: {m_mode} · Truy xuất quy chế trong {m_ret['latency_ms']} ms")
                        if m_warn:
                            st.warning(f"Lưu ý kết nối API: {m_warn} — Đã tự động chuyển sang Bộ máy Quy tắc Nội bộ.")
                        st.markdown(m_res.answer_vi)
                        with st.expander("Căn cứ đối chiếu & văn bản trích dẫn", icon=":material/policy:"):
                            st.caption(m_res.audit_reason)
                            for ck in m_ret["top_chunks"]:
                                st.markdown(f"- **[{ck['chunk_id']}] {ck['title']}** *(Tổng hợp: {ck['final_score']:.3f})*")
