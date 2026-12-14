from __future__ import annotations

import io
from typing import Any

import pandas as pd
import streamlit as st

from backend.services import (
    appraise_customer_loan,
    audit_customer_cashflow,
    dataframe_to_xlsx_bytes,
    normalize_customer_dataframe,
    xlsx_bytes_to_dataframe,
)
from frontend.context import AppContext
from frontend.helpers import _open_customer_in_loan_tab, _reset_sample_customers, _short_cf_status, _short_decision_text

# Customer portfolio and spreadsheet workflow
def render_portfolio_tab(tab_excel, context: AppContext) -> None:
    customers_df = context.customers_df
    sample_xlsx_bytes = context.sample_xlsx_bytes
    if tab_excel.open:
        with tab_excel:
            with st.container(horizontal=True, vertical_alignment="center"):
                with st.container(gap=None):
                    st.subheader(
                        "Bảng dữ liệu hồ sơ khách hàng",
                        icon=":material/folder_shared:",
                        anchor=False,
                    )
                    st.caption(
                        "Chỉnh sửa trực tiếp từng ô dữ liệu, bổ sung hồ sơ mới ở cuối bảng hoặc tải tệp .xlsx / .csv lên hệ thống."
                    )
                with st.container(horizontal=True, horizontal_alignment="right", width="content"):
                    st.download_button(
                        label="Tải mẫu (.xlsx)",
                        data=sample_xlsx_bytes,
                        file_name="mau_ho_so_tham_dinh_momo.xlsx",
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        icon=":material/download:",
                        key="dl_sample_tab1",
                        help="Tải tệp Excel mẫu chuẩn 14 cột.",
                    )
                    current_export_bytes = dataframe_to_xlsx_bytes(customers_df)
                    st.download_button(
                        label="Xuất dữ liệu (.xlsx)",
                        data=current_export_bytes,
                        file_name="ket_qua_ho_so_tham_dinh_momo.xlsx",
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        icon=":material/file_save:",
                        key="dl_export_tab1",
                        help="Xuất toàn bộ danh mục hồ sơ hiện hành ra tệp Excel (.xlsx).",
                    )
                    st.button(
                        "Khôi phục mẫu",
                        icon=":material/restart_alt:",
                        key="btn_reset_sample_tab1",
                        on_click=_reset_sample_customers,
                        help="Đưa danh mục về lại 5 hồ sơ mẫu ban đầu.",
                    )

            summary_rows: list[dict[str, Any]] = []
            summary_labels: list[str] = []
            approve_cnt = 0
            review_cnt = 0
            reject_cnt = 0
            for _, r in st.session_state.customers_df.iterrows():
                r_dict = r.to_dict()
                ev = appraise_customer_loan(r_dict)
                cf_ev = audit_customer_cashflow(r_dict)
                if ev["decision_code"] == "APPROVE":
                    approve_cnt += 1
                elif ev["decision_code"] == "REVIEW_TERM":
                    review_cnt += 1
                else:
                    reject_cnt += 1
                summary_labels.append(f"{r['ma_kh']} · {r['ho_ten']}")
                summary_rows.append(
                    {
                        "Mã KH": r["ma_kh"],
                        "Họ và tên": r["ho_ten"],
                        "Điểm tín dụng": int(r["diem_tin_dung"]),
                        "Thu nhập tháng": int(ev["income_vnd"]),
                        "Trả góp mới": int(ev["new_installment_vnd"]),
                        "Tổng DTI (%)": float(ev["combined_dti_pct"]),
                        "Sức khỏe dòng tiền": _short_cf_status(cf_ev["overall_tone"]),
                        "Kết quả sơ duyệt": _short_decision_text(ev["decision_code"]),
                        "Thao tác": ":material/open_in_new: Mở",
                    }
                )

            port_cols = st.columns(4, gap="small")
            port_cols[0].metric(
                "Tổng số hồ sơ",
                len(summary_rows),
                "Hồ sơ trong phiên",
                delta_color="gray",
                delta_arrow="off",
                icon=":material/inventory_2:",
                border=True,
                height="stretch",
            )
            port_cols[1].metric(
                "Đủ điều kiện duyệt",
                approve_cnt,
                "DTI ≤ 30% & eKYC",
                delta_color="green",
                delta_arrow="off",
                icon=":material/check_circle:",
                border=True,
                height="stretch",
            )
            port_cols[2].metric(
                "Cần rà soát kỳ hạn",
                review_cnt,
                "DTI 30%–40% / < 660đ",
                delta_color="orange",
                delta_arrow="off",
                icon=":material/schedule:",
                border=True,
                height="stretch",
            )
            port_cols[3].metric(
                "Chưa đạt / Vượt trần",
                reject_cnt,
                "DTI > 40% / thiếu eKYC",
                delta_color="red",
                delta_arrow="off",
                icon=":material/error:",
                border=True,
                height="stretch",
            )

            with st.expander("Nạp dữ liệu hồ sơ từ tệp Excel / CSV (.xlsx, .csv)", icon=":material/upload_file:"):
                uploaded_file = st.file_uploader(
                    "Chọn tệp danh sách hồ sơ (.xlsx hoặc .csv)",
                    type=["xlsx", "csv"],
                    key="upload_customers_file",
                    help="Hệ thống tự động đọc tệp .xlsx hoặc UTF-8 CSV, chuẩn hóa kiểu số nguyên VNĐ và kiểm tra các trường bắt buộc.",
                )
                if uploaded_file is not None:
                    upload_sig = f"{uploaded_file.name}:{uploaded_file.size}"
                    if st.session_state.get("last_uploaded_sig") != upload_sig:
                        try:
                            raw_data = uploaded_file.getvalue()
                            if uploaded_file.name.lower().endswith(".csv"):
                                loaded_df = normalize_customer_dataframe(pd.read_csv(io.BytesIO(raw_data)))
                            else:
                                loaded_df = xlsx_bytes_to_dataframe(raw_data)
                            st.session_state.customers_df = loaded_df
                            st.session_state.last_uploaded_sig = upload_sig
                            st.session_state.editor_rev += 1
                            st.success(f"Đã nạp thành công {len(loaded_df)} hồ sơ từ tệp '{uploaded_file.name}'.")
                            st.rerun()
                        except Exception as exc:
                            st.error(f"Không đọc được tệp tải lên: {exc}")

            with st.container(border=True):
                st.markdown("**Sổ nhập liệu hồ sơ khách hàng (Chỉnh sửa trực tiếp)**")
                edited_df = st.data_editor(
                    customers_df,
                    num_rows="dynamic",
                    width="stretch",
                    hide_index=True,
                    key=f"customers_editor_{st.session_state.editor_rev}",
                    alt="Bảng nhập liệu và chỉnh sửa trực tiếp 14 trường thông tin hồ sơ khách hàng",
                    column_config={
                        "ma_kh": st.column_config.TextColumn("Mã KH", width="small", pinned=True, required=True, help="Mã định danh hồ sơ (VD: KH-1001)."),
                        "ho_ten": st.column_config.TextColumn("Họ và tên", width="medium", required=True, help="Họ tên đầy đủ trên CCCD."),
                        "nghe_nghiep": st.column_config.TextColumn("Nghề nghiệp", width="medium", help="Công việc hoặc nguồn thu nhập chính."),
                        "ekyc_status": st.column_config.SelectboxColumn(
                            "Trạng thái eKYC",
                            options=["Đã xác thực Sinh trắc học", "Chưa đối khớp CCCD gắn chip"],
                            required=True,
                            help="Theo QĐ 2345 [KB-04], bắt buộc đối khớp CCCD gắn chip trước khi giải ngân.",
                        ),
                        "diem_tin_dung": st.column_config.NumberColumn("Điểm tín dụng", min_value=300, max_value=900, step=5, help="Điểm tín dụng nội bộ (300–900)."),
                        "thu_nhap_thang": st.column_config.NumberColumn("Thu nhập tháng (đ)", min_value=1_000_000, step=500_000, format="%,d", help="Thu nhập ròng hàng tháng (VNĐ)."),
                        "tra_gop_hien_huu": st.column_config.NumberColumn("Trả góp cũ (đ)", min_value=0, step=200_000, format="%,d", help="Nghĩa vụ trả góp hiện hữu mỗi tháng."),
                        "so_tien_vay": st.column_config.NumberColumn("Số tiền xin vay (đ)", min_value=1_000_000, step=1_000_000, format="%,d", help="Hạn mức Vay Nhanh tối đa 50.000.000 đ [KB-02]."),
                        "ky_han_thang": st.column_config.NumberColumn("Kỳ hạn (tháng)", min_value=1, max_value=36, step=1, help="Kỳ hạn hỗ trợ 3–18 tháng."),
                        "lai_suat_thang": st.column_config.NumberColumn("Lãi suất (%/tháng)", min_value=0.0, max_value=10.0, step=0.1, format="%.2f", help="Khung chuẩn 2.1%–2.9%/tháng."),
                        "chi_an_uong": st.column_config.NumberColumn("Chi ăn uống (đ)", min_value=0, step=200_000, format="%,d"),
                        "chi_tmdt": st.column_config.NumberColumn("Chi TMĐT (đ)", min_value=0, step=200_000, format="%,d"),
                        "chi_thiet_yeu": st.column_config.NumberColumn("Chi thiết yếu (đ)", min_value=0, step=200_000, format="%,d"),
                        "ghi_chu": st.column_config.TextColumn("Ghi chú thẩm định", width="large"),
                    },
                )

                normalized_edited = normalize_customer_dataframe(edited_df)
                if not normalized_edited.equals(customers_df):
                    st.session_state.customers_df = normalized_edited
                    st.rerun()

            with st.container(border=True):
                st.markdown("**Bảng tổng hợp sơ duyệt tự động toàn danh mục**")
                st.caption("Nhấn nút **Mở** tại từng dòng để chuyển nhanh hồ sơ sang phân hệ Thẩm định khoản vay.")
                if summary_rows:
                    st.dataframe(
                        pd.DataFrame(summary_rows),
                        width="stretch",
                        hide_index=True,
                        alt="Bảng tổng hợp kết quả sơ duyệt tín dụng, tỷ lệ DTI và sức khỏe dòng tiền toàn bộ danh mục hồ sơ",
                        column_config={
                            "Mã KH": st.column_config.TextColumn("Mã KH", pinned=True, width=78),
                            "Họ và tên": st.column_config.TextColumn("Họ và tên", width=155),
                            "Điểm tín dụng": st.column_config.NumberColumn("Điểm TD", format="%d", width=72),
                            "Thu nhập tháng": st.column_config.NumberColumn("Thu nhập", format="%,d đ", width=112),
                            "Trả góp mới": st.column_config.NumberColumn("Trả góp mới", format="%,d đ", width=115),
                            "Tổng DTI (%)": st.column_config.ProgressColumn(
                                "Tổng DTI (%)",
                                min_value=0.0,
                                max_value=60.0,
                                format="%.1f%%",
                                width=120,
                                help="An toàn ≤ 30% | Lưu ý 30%–40% | Vượt ngưỡng > 40%",
                            ),
                            "Sức khỏe dòng tiền": st.column_config.TextColumn("Dòng tiền", width=115),
                            "Kết quả sơ duyệt": st.column_config.TextColumn("Sơ duyệt", width=135),
                            "Thao tác": st.column_config.ButtonColumn(
                                "Thẩm định",
                                width=88,
                                type="secondary",
                                key="portfolio_open_btn",
                                on_click=_open_customer_in_loan_tab,
                                args=(summary_labels,),
                            ),
                        },
                    )
                else:
                    st.info("Chưa có hồ sơ nào trong danh mục để sơ duyệt.", icon=":material/info:")
