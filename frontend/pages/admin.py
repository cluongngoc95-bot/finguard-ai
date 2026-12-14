from __future__ import annotations

import pandas as pd
import streamlit as st

from backend.services import (
    DEFAULT_POLICIES,
    GEMINI_CANDIDATE_MODELS,
    _TRAP_PATTERNS,
    retrieve_hybrid_policies,
    strip_vi_accents,
    test_live_api,
)
from frontend.context import AppContext
from frontend.helpers import _ask_policy_question, _go_to_policy_qa, _reset_ai_and_policies

# Policy and AI administration workflow
def render_admin_tab(tab_dev, context: AppContext) -> None:
    resolved_key = context.resolved_key
    active_provider = context.active_provider
    key_source_label = context.key_source_label
    if tab_dev.open:
        with tab_dev:
            with st.container(horizontal=True, vertical_alignment="center"):
                with st.container(gap=None):
                    st.subheader(
                        "Cấu hình AI & Quy định Tài chính Nội bộ",
                        icon=":material/tune:",
                        anchor=False,
                    )
                    st.caption(
                        f"Quản trị tập trung {len(st.session_state.policies_kb)} quy định tài chính làm tri thức nền và hiệu chuẩn toàn bộ thông số kỹ thuật của hệ thống AI."
                    )
                with st.container(horizontal=True, horizontal_alignment="right", width="content"):
                    st.button(
                        "Mở Trợ lý Hỏi đáp",
                        icon=":material/forum:",
                        type="secondary",
                        key="btn_cfg_to_qa",
                        on_click=_go_to_policy_qa,
                    )
                    st.button(
                        "Khôi phục mặc định",
                        icon=":material/restart_alt:",
                        type="tertiary",
                        key="btn_cfg_reset_all",
                        on_click=_reset_ai_and_policies,
                        help="Đưa kho quy định, System Prompt và trọng số Alpha về giá trị chuẩn ban đầu.",
                    )

            # ---- PHẦN I: QUY ĐỊNH TÀI CHÍNH & QUY TRÌNH NỘI BỘ ----
            with st.container(border=True):
                st.markdown("### 1. Quy định về tài chính & quy trình nội bộ")
                st.caption(
                    "Các quy tắc và ngưỡng định lượng bắt buộc mà bộ máy Python và AI sử dụng để xét duyệt khoản vay, kiểm toán dòng tiền và đối chiếu tuân thủ."
                )

                rule_kpis = st.columns(4, gap="small")
                rule_kpis[0].metric(
                    "Vay Nhanh [KB-02]",
                    "2–50 triệu đ",
                    "3–18 tháng · 2.1–2.9%/tháng",
                    delta_color="gray",
                    delta_arrow="off",
                    icon=":material/payments:",
                    border=True,
                    height="stretch",
                )
                rule_kpis[1].metric(
                    "Ngưỡng Nợ DTI [KB-03]",
                    "An toàn ≤ 30%",
                    "Lưu ý 30–40% · Trần > 40%",
                    delta_color="blue",
                    delta_arrow="off",
                    icon=":material/monitoring:",
                    border=True,
                    height="stretch",
                )
                rule_kpis[2].metric(
                    "Sinh trắc học [KB-04]",
                    "> 10 triệu / lần",
                    "Hoặc > 20tr/ngày · QĐ 2345",
                    delta_color="gray",
                    delta_arrow="off",
                    icon=":material/fingerprint:",
                    border=True,
                    height="stretch",
                )
                rule_kpis[3].metric(
                    "Dòng tiền [KB-06]",
                    "50 / 30 / 20",
                    "Thiết yếu ≤ 50% · Dư ≥ 20%",
                    delta_color="green",
                    delta_arrow="off",
                    icon=":material/account_balance_wallet:",
                    border=True,
                    height="stretch",
                )

                with st.container(horizontal=True, vertical_alignment="center"):
                    rule_query = st.text_input(
                        "Tìm kiếm quy định tài chính",
                        type="search",
                        live="300ms",
                        placeholder="Tìm theo mã (KB-01..KB-06), tiêu đề hoặc từ khóa (DTI, 2345, hạn mức, miễn lãi)...",
                        key="rules_search_input",
                        label_visibility="collapsed",
                    )
                    all_categories = list(dict.fromkeys(p["category"] for p in st.session_state.policies_kb))
                    picked_cats = st.pills(
                        "Lọc theo nhóm nghiệp vụ",
                        options=all_categories,
                        selection_mode="multi",
                        key="rules_cat_filter",
                        label_visibility="collapsed",
                    )

                q_norm = strip_vi_accents(rule_query or "").strip()
                filtered_policies = []
                for p in st.session_state.policies_kb:
                    if picked_cats and p["category"] not in picked_cats:
                        continue
                    if q_norm:
                        haystack = strip_vi_accents(
                            f"{p['chunk_id']} {p['category']} {p['title']} {p['keywords']} {p['content']}"
                        )
                        if q_norm not in haystack:
                            continue
                    filtered_policies.append(p)

                if not filtered_policies:
                    st.info(
                        "Không tìm thấy văn bản quy định phù hợp với bộ lọc hiện tại.",
                        icon=":material/search_off:",
                    )
                else:
                    rule_cols = st.columns(2, gap="medium")
                    for idx, policy in enumerate(filtered_policies):
                        with rule_cols[idx % 2]:
                            with st.container(border=True):
                                with st.container(horizontal=True, vertical_alignment="center"):
                                    st.badge(policy["chunk_id"], icon=":material/article:", color="blue")
                                    st.caption(policy["category"])
                                st.markdown(f"**{policy['title']}**")
                                st.markdown(policy["content"])
                                if policy.get("keywords"):
                                    st.caption(f"Từ khóa chỉ mục: {policy['keywords']}")
                                st.button(
                                    "Hỏi AI về quy định này",
                                    icon=":material/chat_bubble_outline:",
                                    type="tertiary",
                                    key=f"ask_rule_{policy['chunk_id']}_{idx}",
                                    on_click=_ask_policy_question,
                                    args=(
                                        f"Giải thích chi tiết và lưu ý áp dụng của quy định {policy['chunk_id']} ({policy['title']})?",
                                    ),
                                )

                with st.expander(
                    "Chỉnh sửa hoặc bổ sung kho quy định tài chính (KB-01..KB-06)",
                    icon=":material/edit_note:",
                ):
                    st.caption(
                        "Chỉnh sửa trực tiếp nội dung quy định hoặc thêm dòng mới để cập nhật tức thời cho bộ tìm kiếm Hybrid RAG."
                    )
                    kb_df = pd.DataFrame(st.session_state.policies_kb)
                    edited_kb_df = st.data_editor(
                        kb_df,
                        num_rows="dynamic",
                        width="stretch",
                        hide_index=True,
                        key="kb_editor",
                        alt="Bảng chỉnh sửa kho văn bản quy định tài chính nội bộ",
                        column_config={
                            "chunk_id": st.column_config.TextColumn("Mã QĐ", width="small", required=True),
                            "category": st.column_config.TextColumn("Nhóm nghiệp vụ", width="small"),
                            "title": st.column_config.TextColumn("Tiêu đề quy định", width="medium", required=True),
                            "keywords": st.column_config.TextColumn("Từ khóa chỉ mục", width="medium"),
                            "content": st.column_config.TextColumn("Nội dung quy định", width="large", required=True),
                        },
                    )
                    with st.container(horizontal=True):
                        if st.button(
                            "Áp dụng cập nhật kho quy định",
                            icon=":material/save:",
                            type="primary",
                            width="stretch",
                            key="btn_save_kb",
                            help="Lưu các thay đổi trong bảng và tái đánh chỉ mục Hybrid RAG ngay lập tức.",
                        ):
                            clean_records = [
                                {
                                    "chunk_id": str(r.get("chunk_id") or f"KB-0{idx+1}").strip(),
                                    "title": str(r.get("title") or "Quy định mới").strip(),
                                    "category": str(r.get("category") or "Quy định chung").strip(),
                                    "keywords": str(r.get("keywords") or "").strip(),
                                    "content": str(r.get("content") or "").strip(),
                                }
                                for idx, r in enumerate(edited_kb_df.to_dict(orient="records"))
                                if str(r.get("content") or "").strip()
                            ]
                            if clean_records:
                                st.session_state.policies_kb = clean_records
                                st.success(f"Đã cập nhật {len(clean_records)} văn bản quy định vào bộ nhớ AI.")
                        if st.button(
                            "Khôi phục quy định gốc",
                            icon=":material/restart_alt:",
                            width="stretch",
                            key="btn_reset_kb",
                        ):
                            st.session_state.policies_kb = [dict(p) for p in DEFAULT_POLICIES]
                            st.rerun()

            # ---- PHẦN II: CẤU HÌNH AI CHI TIẾT KỸ THUẬT ----
            st.subheader(
                "2. Cấu hình AI chi tiết kỹ thuật",
                icon=":material/memory:",
                anchor=False,
            )
            st.caption(
                "Thông số kết nối mô hình ngôn ngữ (LLM), trọng số tìm kiếm kết hợp Hybrid RAG, chỉ dẫn hệ thống (System Prompt) và cơ chế kiểm soát đầu ra."
            )

            tech_left, tech_right = st.columns([1.0, 1.15], gap="large")

            with tech_left:
                with st.container(border=True):
                    st.markdown("**2.1. Kết nối Mô hình Ngôn ngữ (LLM API) & Chế độ Vận hành**")
                    new_key = st.text_input(
                        "Khóa kết nối API (Google Gemini `AIza...` hoặc Groq `gsk_...`)",
                        value=st.session_state.custom_api_key,
                        type="password",
                        key="input_api_key",
                        placeholder="Để trống để tự động dùng khóa trong tệp .env (nếu có)...",
                        help="Hệ thống tự nhận diện nhà cung cấp theo tiền tố khóa: 'gsk_' dùng Groq Cloud, 'AIza...' dùng Google Gemini.",
                    )
                    if new_key != st.session_state.custom_api_key:
                        st.session_state.custom_api_key = new_key
                        st.rerun()

                    offline_toggle = st.toggle(
                        "Vận hành hoàn toàn bằng Bộ máy Quy tắc Nội bộ (Offline)",
                        value=st.session_state.force_offline,
                        key="toggle_force_offline",
                        help="Không gọi API ngoài; xử lý hoàn toàn bằng công thức Python và kho quy định nội bộ.",
                    )
                    if offline_toggle != st.session_state.force_offline:
                        st.session_state.force_offline = offline_toggle
                        st.rerun()

                    model_pipeline = (
                        "Bộ máy Quy tắc Nội bộ (Offline)"
                        if (st.session_state.force_offline or active_provider == "none")
                        else (
                            "Groq `/v1/models` auto-rank (`llama-4`, `llama-3.3`, `qwen`)"
                            if active_provider == "groq"
                            else f"Gemini Interactions (`{GEMINI_CANDIDATE_MODELS[0]}`)"
                        )
                    )
                    st.table(
                        {
                            "Nhà cung cấp": active_provider.upper() if active_provider != "none" else "Chưa cấu hình khóa ngoài",
                            "Nguồn khóa": key_source_label,
                            "Chuỗi mô hình": model_pipeline,
                        },
                        border="horizontal",
                        width="stretch",
                        alt="Trạng thái kết nối mô hình AI và pipeline thực thi hiện hành",
                    )

                    if st.button(
                        "Kiểm tra kết nối máy chủ AI",
                        icon=":material/network_check:",
                        width="stretch",
                        key="btn_test_api",
                        help="Gửi yêu cầu JSON ngắn tới máy chủ Gemini/Groq và đo độ trễ phản hồi.",
                    ):
                        with st.spinner("Đang kiểm tra kết nối tới máy chủ AI..."):
                            st.session_state.api_check_result = test_live_api(resolved_key, active_provider)

                    if st.session_state.api_check_result is not None:
                        ok_api, msg_api = st.session_state.api_check_result
                        if ok_api:
                            st.success(msg_api, icon=":material/check_circle:")
                        else:
                            st.warning(msg_api, icon=":material/warning:")

                with st.container(border=True):
                    st.markdown("**2.2. Chỉ dẫn Hệ thống (System Prompt) & Guardrail**")
                    edited_prompt = st.text_area(
                        "Nguyên tắc vận hành gửi kèm mô hình ngôn ngữ",
                        value=st.session_state.system_prompt,
                        height=180,
                        key="textarea_system_prompt",
                        help="Khóa chuẩn mực chuyên viên thẩm định, ép trích dẫn [KB-XX] và chặn AI suy diễn số liệu.",
                    )
                    st.session_state.system_prompt = edited_prompt
                    st.caption(
                        "Kiểm soát đầu ra: Ép cấu trúc `FinGuardAuditSchema` (`answer_vi`, `faithfulness_score`, `risk_level`, `audit_reason`) và chốt chặn regex chống thông tin sai."
                    )

            with tech_right:
                with st.container(border=True):
                    st.markdown("**2.3. Bộ máy Tìm kiếm Kết hợp (Hybrid RAG) & Kiểm thử Độ khớp**")
                    new_alpha = st.slider(
                        "Trọng số Alpha (0.0 = Khớp từ khóa BM25 · 1.0 = Ngữ nghĩa Cosine TF-IDF)",
                        min_value=0.0,
                        max_value=1.0,
                        value=float(st.session_state.alpha_weight),
                        step=0.05,
                        key="slider_alpha",
                        help="Điểm tổng hợp = Alpha × Cosine + (1 - Alpha) × BM25. Khuyến nghị cho tiếng Việt: 0.55–0.65.",
                    )
                    st.session_state.alpha_weight = new_alpha

                    rag_metrics = st.columns(2, gap="small")
                    rag_metrics[0].metric(
                        "Trọng số Ngữ nghĩa (Cosine)",
                        f"{int(round(new_alpha * 100))}%",
                        "TF-IDF Word + Char N-gram",
                        delta_color="blue",
                        delta_arrow="off",
                        border=True,
                    )
                    rag_metrics[1].metric(
                        "Trọng số Từ khóa (BM25)",
                        f"{int(round((1 - new_alpha) * 100))}%",
                        "Okapi BM25 song ngữ có/không dấu",
                        delta_color="gray",
                        delta_arrow="off",
                        border=True,
                    )

                    sandbox_q = st.text_input(
                        "Câu hỏi kiểm thử độ khớp chỉ mục quy định",
                        value="Chuyển tiền trên 10 triệu cần xác thực gì?",
                        key="sandbox_query_input",
                        help="Thay đổi thanh trượt Alpha phía trên để quan sát bảng xếp hạng quy định cập nhật tức thời.",
                    )
                    sb_ret = retrieve_hybrid_policies(sandbox_q, st.session_state.policies_kb, alpha=new_alpha, top_k=3)
                    sb_rows = [
                        {
                            "Hạng": f"#{i}",
                            "Mã QĐ": c["chunk_id"],
                            "Tên quy định": c["title"],
                            "Cosine": c["cosine_score"],
                            "BM25": c["bm25_score"],
                            "Tổng hợp": c["final_score"],
                        }
                        for i, c in enumerate(sb_ret["top_chunks"], start=1)
                    ]
                    st.caption(
                        f"Thời gian truy xuất: {sb_ret['latency_ms']} ms · Max Raw Cosine: {sb_ret['max_raw_cosine']}"
                    )
                    st.dataframe(
                        pd.DataFrame(sb_rows),
                        width="stretch",
                        hide_index=True,
                        alt="Bảng xếp hạng điểm Cosine, BM25 và điểm tổng hợp của bộ tìm kiếm Hybrid RAG",
                        column_config={
                            "Hạng": st.column_config.TextColumn("Hạng", width="small"),
                            "Mã QĐ": st.column_config.TextColumn("Mã QĐ", width="small"),
                            "Cosine": st.column_config.NumberColumn("Cosine", format="%.3f"),
                            "BM25": st.column_config.NumberColumn("BM25", format="%.3f"),
                            "Tổng hợp": st.column_config.ProgressColumn(
                                "Tổng hợp", min_value=0.0, max_value=1.0, format="%.3f"
                            ),
                        },
                    )

                    with st.expander("Đặc tả kỹ thuật Hybrid RAG & Guardrail", icon=":material/code:"):
                        st.table(
                            {
                                "Chuẩn hóa tiếng Việt": "Song song văn bản gốc có dấu + khử dấu Unicode (`strip_vi_accents`)",
                                "Vector hóa TF-IDF": "`FeatureUnion`: `word` ngram `(1, 2)` + `char_wb` ngram `(3, 5)`, `sublinear_tf=True`",
                                "Chấm điểm kết hợp": "`Alpha × norm(Cosine) + (1 - Alpha) × norm(BM25)`, lấy Top-3 văn bản",
                                "Ngưỡng chặn ngoài phạm vi": "Chặn trả lời tự do (`HALLUCINATION_BLOCKED`) khi `max_raw_cosine < 0.06`",
                                "Chốt chặn câu hỏi bẫy": f"{len(_TRAP_PATTERNS)} mẫu regex phát hiện gói vay/lãi suất sai quy định",
                                "Lược đồ đầu ra": "Pydantic `FinGuardAuditSchema` (`temperature=0.2`, `store=False`)",
                            },
                            border="horizontal",
                            width="stretch",
                            alt="Bảng thông số kiến trúc kỹ thuật Hybrid RAG và cơ chế Guardrail",
                        )
