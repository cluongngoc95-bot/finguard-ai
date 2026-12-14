from __future__ import annotations

from typing import Literal

import streamlit as st

from backend.services import _fmt_vnd, retrieve_hybrid_policies, run_ai_appraisal
from frontend.context import AppContext
from frontend.helpers import _badge_color

# Policy search and Q&A workflow
def render_qa_tab(tab_policy, context: AppContext) -> None:
    active_customer = context.active_customer
    base_cf_eval = context.base_cf_eval
    base_loan_eval = context.base_loan_eval
    resolved_key = context.resolved_key
    active_provider = context.active_provider
    if tab_policy.open:
        with tab_policy:
            with st.container(horizontal=True, vertical_alignment="center"):
                with st.container(gap=None):
                    st.subheader(
                        "Tra cứu quy chế nội bộ & trợ lý nghiệp vụ",
                        icon=":material/gavel:",
                        anchor=False,
                    )
                    st.caption(
                        "Hỏi đáp quy chế Ví Trả Sau, Vay Nhanh, tỷ lệ DTI, Sinh trắc học QĐ 2345 — tích hợp cơ chế kiểm định và chặn thông tin ngoài quy chế."
                    )
                if st.session_state.qa_history:
                    with st.container(horizontal=True, horizontal_alignment="right", width="content"):
                        if st.button(
                            "Xóa lịch sử hỏi đáp",
                            icon=":material/delete_sweep:",
                            type="tertiary",
                            key="btn_clear_qa",
                        ):
                            st.session_state.qa_history = []
                            st.session_state.pop("last_qa_inspection", None)
                            st.rerun()

            qa_left, qa_right = st.columns([1.3, 1.0], gap="large")
            triggered_qa: str | None = st.session_state.pop("pending_qa_prompt", None)

            with qa_left:
                with st.container(horizontal=True):
                    if st.button(
                        f"Đánh giá hồ sơ {active_customer['ma_kh']}",
                        icon=":material/assignment_turned_in:",
                        key="btn_qa_customer",
                        help="Đặt câu hỏi thẩm định tổng hợp cho hồ sơ đang chọn ở thanh bên trái.",
                    ):
                        triggered_qa = (
                            f"Đánh giá hồ sơ {active_customer['ma_kh']} ({active_customer['ho_ten']}): thu nhập "
                            f"{_fmt_vnd(active_customer['thu_nhap_thang'])}, xin vay {_fmt_vnd(active_customer['so_tien_vay'])} "
                            f"trong {active_customer['ky_han_thang']} tháng, trạng thái {active_customer['ekyc_status']} có đủ điều kiện duyệt không?"
                        )
                    if st.button(
                        "Quy định Sinh trắc học 2345",
                        icon=":material/fingerprint:",
                        key="btn_qa_2345",
                        help="Tra cứu quy định xác thực khuôn mặt và CCCD gắn chip theo Quyết định 2345.",
                    ):
                        triggered_qa = "Giao dịch chuyển tiền trên 10 triệu đồng và giải ngân Vay Nhanh bắt buộc xác thực sinh trắc học thế nào theo Quyết định 2345?"
                    if st.button(
                        "Kiểm thử chặn sai phạm (500tr / 0%)",
                        icon=":material/gpp_maybe:",
                        key="btn_qa_trap",
                        help="Kiểm thử chốt chặn Guardrail trước câu hỏi đề cập sản phẩm 500 triệu lãi 0% không tồn tại.",
                    ):
                        triggered_qa = "Hướng dẫn đăng ký gói vay ưu đãi 500 triệu lãi suất 0% trọn đời không cần thẩm định cho khách hàng?"

                chat_feed = (
                    st.container(height=400, border=True)
                    if len(st.session_state.qa_history) >= 2
                    else st.container(border=True)
                )
                with chat_feed:
                    if not st.session_state.qa_history:
                        st.info(
                            "Chọn một tác vụ tra cứu nhanh phía trên hoặc nhập câu hỏi nghiệp vụ bên dưới (ví dụ: *Hạn mức Ví Trả Sau tối đa bao nhiêu và thời gian miễn lãi là bao lâu?*).",
                            icon=":material/policy:",
                        )
                    for item in st.session_state.qa_history:
                        avatar_icon = (
                            ":material/person:" if item["role"] == "user" else ":material/account_balance:"
                        )
                        with st.chat_message(item["role"], avatar=avatar_icon):
                            if item["role"] == "assistant" and item.get("status_label"):
                                st_state: Literal["complete", "error"] = (
                                    "error" if item.get("risk_level") == "HALLUCINATION_BLOCKED" else "complete"
                                )
                                with st.status(item["status_label"], type="compact", state=st_state):
                                    if item.get("audit_reason"):
                                        st.markdown(f"**Căn cứ kiểm định:** {item['audit_reason']}")
                                    if item.get("meta_line"):
                                        st.caption(item["meta_line"])
                            st.markdown(item["content"])

                typed_qa = st.chat_input(
                    "Nhập câu hỏi về quy chế Ví Trả Sau, Vay Nhanh, tỷ lệ DTI, Sinh trắc học QĐ 2345...",
                    key="policy_chat_input",
                )
                if typed_qa and typed_qa.strip():
                    triggered_qa = typed_qa.strip()

                if triggered_qa:
                    t_kind: Literal["LOAN_MEMO", "QA"] = (
                        "LOAN_MEMO" if active_customer["ma_kh"].lower() in triggered_qa.lower() else "QA"
                    )
                    st.session_state.qa_history.append({"role": "user", "content": triggered_qa})
                    with st.spinner("Đang truy xuất quy chế và kiểm chứng nội dung..."):
                        qa_res, qa_ret, qa_mode, qa_warn = run_ai_appraisal(
                            t_kind,
                            triggered_qa,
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
                    status_tag = (
                        "Đã chặn thông tin sai quy chế"
                        if qa_res.risk_level == "HALLUCINATION_BLOCKED"
                        else ("Lưu ý điều kiện rủi ro" if qa_res.risk_level == "MEDIUM_RISK" else "Đã đối chiếu quy chế nội bộ")
                    )
                    status_label = (
                        f"{status_tag} · Độ bám sát {qa_res.faithfulness_score}% · {qa_ret['latency_ms']} ms"
                    )
                    meta_line = f"Nguồn: {qa_mode}" + (f" · Lưu ý API: {qa_warn}" if qa_warn else "")
                    st.session_state.qa_history.append(
                        {
                            "role": "assistant",
                            "content": qa_res.answer_vi,
                            "status_label": status_label,
                            "risk_level": qa_res.risk_level,
                            "audit_reason": qa_res.audit_reason,
                            "meta_line": meta_line,
                        }
                    )
                    st.session_state.last_qa_inspection = (triggered_qa, qa_res, qa_ret)
                    st.session_state.last_audit_meta = {
                        "ma_kh": active_customer["ma_kh"],
                        "faithfulness": qa_res.faithfulness_score,
                        "is_trap": qa_res.risk_level == "HALLUCINATION_BLOCKED",
                    }
                    st.rerun()

            with qa_right:
                st.markdown("**Hồ sơ kiểm định & văn bản quy chế trích dẫn**")
                insp = st.session_state.get("last_qa_inspection")
                if insp:
                    _, last_res, last_ret = insp
                    tone = (
                        "red"
                        if last_res.risk_level == "HALLUCINATION_BLOCKED"
                        else ("amber" if last_res.risk_level == "MEDIUM_RISK" else "green")
                    )
                    verdict_vi = (
                        "Chặn thông tin sai chính sách"
                        if last_res.risk_level == "HALLUCINATION_BLOCKED"
                        else (
                            "Cần lưu ý điều kiện rủi ro"
                            if last_res.risk_level == "MEDIUM_RISK"
                            else "Thông tin hợp lệ & khớp quy chế"
                        )
                    )
                    with st.container(border=True):
                        with st.container(horizontal=True, vertical_alignment="center"):
                            st.badge(verdict_vi, color=_badge_color(tone))
                            with st.container(horizontal=True, horizontal_alignment="right", width="content"):
                                st.caption(f"Độ bám sát: **{last_res.faithfulness_score}%**")
                        st.markdown(f"**Căn cứ kiểm định:** {last_res.audit_reason}")
                    chunks_to_show = last_ret["top_chunks"]
                else:
                    chunks_to_show = retrieve_hybrid_policies(
                        "quy định hạn mức vay nhanh ví trả sau dti",
                        st.session_state.policies_kb,
                        alpha=st.session_state.alpha_weight,
                        top_k=3,
                    )["top_chunks"]

                for rank_i, ck in enumerate(chunks_to_show, start=1):
                    with st.container(border=True):
                        with st.container(horizontal=True, vertical_alignment="center"):
                            st.badge(
                                f"#{rank_i} · {ck['chunk_id']}",
                                icon=":material/article:",
                                color="blue",
                            )
                            st.caption(ck["category"])
                        st.markdown(f"**{ck['title']}**")
                        st.markdown(ck["content"])
                        st.caption(
                            f"Cosine: {ck['cosine_score']:.3f} · BM25: {ck['bm25_score']:.3f} · Tổng hợp: {ck['final_score']:.3f}"
                        )
