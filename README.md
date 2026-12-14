# FinGuard Governance — Hệ thống Thẩm định Tín dụng & Kiểm soát Tuân thủ Nội bộ
Link trực tiếp: https://demo-finance-guard-management-ai.streamlit.app/

Ứng dụng quản trị rủi ro tín dụng & tuân thủ nội bộ xây dựng trên **Python + Streamlit**, kết hợp **Tìm kiếm lai (TF-IDF Cosine + Okapi BM25)** với **Live AI (Google Gemini / Groq)** và **Bộ máy Quy tắc Nội bộ (Offline Fallback)**.

## Các phân hệ chính

1. **Danh mục hồ sơ (`Portfolio`):** Quản lý hồ sơ khách hàng, chỉnh sửa trực tiếp trên bảng, nhập/xuất file `.xlsx` chuẩn OpenXML.
2. **Thẩm định khoản vay (`Loan Appraisal`):** Chấm điểm tín dụng, tính tỷ lệ nợ trên thu nhập (`DTI`), kiểm tra định danh `eKYC` và xuất báo cáo thẩm định AI.
3. **Kiểm toán dòng tiền (`Cashflow Audit`):** Phân tích cơ cấu chi tiêu, cảnh báo vượt định mức bằng biểu đồ Apache ECharts.
4. **Tra cứu quy chế & Hỏi đáp (`Policy Q&A`):** Truy xuất quy chế tín dụng bằng Hybrid Retrieval (`TF-IDF + BM25`) kết hợp lớp chặn câu hỏi bẫy ảo giác (`Hallucination Guardrail`).
5. **Quản trị hệ thống (`Admin`):** Cấu hình khóa API trực tiếp, kiểm thử kết nối Live AI, tùy chỉnh System Prompt và kho quy chế.

---

## Triển khai miễn phí lên Streamlit Community Cloud

1. Đẩy mã nguồn lên GitHub repository (`main` branch).
2. Truy cập [share.streamlit.io](https://share.streamlit.io) (đăng nhập bằng tài khoản GitHub) → bấm **Create app**:
   - **Repository:** `cluongngoc95-bot/finguard-ai`
   - **Branch:** `main`
   - **Main file path:** `app.py`
3. *(Tùy chọn)* Mở **Advanced settings...** → ô **Secrets**, thêm một trong hai khóa API theo định dạng TOML (nếu để trống ứng dụng vẫn chạy đầy đủ ở **Chế độ Quy tắc Nội bộ Offline**):
   ```toml
   GEMINI_API_KEY = "AIza..."
   # hoặc:
   # GROQ_API_KEY = "gsk_..."
   ```
4. Bấm **Deploy!**.

---

## Chạy thử tại máy Local

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
./run.sh
```
