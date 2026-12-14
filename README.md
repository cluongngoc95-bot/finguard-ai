---
title: FinGuard Governance AI
emoji: 🏦
colorFrom: blue
colorTo: indigo
sdk: docker
app_port: 7860
pinned: false
short_description: Hệ thống Thẩm định Tín dụng & Kiểm soát Tuân thủ AI
---

# FinGuard Governance — Hệ thống Thẩm định Tín dụng & Kiểm soát Tuân thủ Nội bộ

Ứng dụng quản trị rủi ro tín dụng & tuân thủ nội bộ xây dựng trên **Python + Streamlit**, kết hợp **Tìm kiếm lai (TF-IDF Cosine + Okapi BM25)** với **Live AI (Google Gemini / Groq)** và **Bộ máy Quy tắc Nội bộ (Offline Fallback)**.

## Các phân hệ chính

1. **Danh mục hồ sơ (`Portfolio`):** Quản lý hồ sơ khách hàng, chỉnh sửa trực tiếp trên bảng, nhập/xuất file `.xlsx` chuẩn OpenXML.
2. **Thẩm định khoản vay (`Loan Appraisal`):** Chấm điểm tín dụng, tính tỷ lệ nợ trên thu nhập (`DTI`), kiểm tra định danh `eKYC` và xuất báo cáo thẩm định AI.
3. **Kiểm toán dòng tiền (`Cashflow Audit`):** Phân tích cơ cấu chi tiêu, cảnh báo vượt định mức bằng biểu đồ Apache ECharts.
4. **Tra cứu quy chế & Hỏi đáp (`Policy Q&A`):** Truy xuất quy chế tín dụng bằng Hybrid Retrieval (`TF-IDF + BM25`) kết hợp lớp chặn câu hỏi bẫy ảo giác (`Hallucination Guardrail`).
5. **Quản trị hệ thống (`Admin`):** Cấu hình khóa API trực tiếp, kiểm thử kết nối Live AI, tùy chỉnh System Prompt và kho quy chế.

---

## Triển khai lên Hugging Face Spaces (Docker SDK — Free 2 vCPU / 16 GB RAM)

### Bước 1: Tạo Space mới trên Hugging Face
1. Đăng nhập [Hugging Face Spaces](https://huggingface.co/spaces) → bấm **New Space**.
2. Điền thông tin:
   - **Space name:** `finguard-ai` (hoặc tên tùy chọn)
   - **Select the Space SDK:** chọn **Docker** → chọn mẫu **Blank**
   - **Space hardware:** `CPU basic · 2 vCPU · 16 GB · FREE`
   - **Visibility:** chọn **Public** hoặc **Private** tùy nhu cầu
3. Bấm **Create Space**.

### Bước 2: Cấu hình API Key (Tùy chọn — không có vẫn chạy được chế độ Offline)
1. Trong trang Space vừa tạo, vào tab **Settings** → mục **Variables and secrets**.
2. Bấm **New secret** và thêm **một trong hai** khóa:
   - `GEMINI_API_KEY` = `<khóa Google AI Studio của bạn>`
   - hoặc `GROQ_API_KEY` = `<khóa Groq gsk_... của bạn>`

### Bước 3: Đẩy mã nguồn từ máy lên Hugging Face Space
Tạo một **User Access Token** có quyền **Write** tại `https://huggingface.co/settings/tokens`, sau đó chạy tại thư mục dự án:

```bash
# 1. Trỏ remote tới Space mới tạo (thay <HF_USERNAME> và <SPACE_NAME>)
git remote add space https://huggingface.co/spaces/<HF_USERNAME>/<SPACE_NAME>

# 2. Đẩy mã nguồn lên Space (ghi đè README mẫu ban đầu của Space trống)
git push -u --force space main
```

> Khi Git hỏi tài khoản: **Username** là tên tài khoản Hugging Face của bạn, **Password** là **Access Token (`hf_...`)** vừa tạo.

### Bước 4: Truy cập bản Full-screen chuyên nghiệp
- Xem trạng thái build tại tab **Logs** của Space (~1–2 phút).
- Khi hiện huy hiệu **Running**:
  - Link nhúng trên Hugging Face: `https://huggingface.co/spaces/<HF_USERNAME>/<SPACE_NAME>`
  - **Link Web độc lập Full-screen (không viền Hugging Face):** `https://<hf-username>-<space-name>.hf.space`

---

## Chạy thử tại máy Local

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
./run.sh
```
