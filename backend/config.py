"""Project paths and stable FinGuard domain configuration."""
from __future__ import annotations

from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parent.parent

DEFAULT_CUSTOMER_RECORDS: list[dict[str, Any]] = [
    {
        "ma_kh": "KH-1001",
        "ho_ten": "Nguyễn Minh Anh",
        "nghe_nghiep": "Kế toán doanh nghiệp",
        "ekyc_status": "Đã xác thực Sinh trắc học",
        "diem_tin_dung": 745,
        "thu_nhap_thang": 18_000_000,
        "tra_gop_hien_huu": 1_800_000,
        "so_tien_vay": 15_000_000,
        "ky_han_thang": 6,
        "lai_suat_thang": 2.5,
        "chi_an_uong": 2_400_000,
        "chi_tmdt": 2_100_000,
        "chi_thiet_yeu": 3_200_000,
        "ghi_chu": "Lương chuyển khoản đều, lịch sử thanh toán Ví Trả Sau tốt.",
    },
    {
        "ma_kh": "KH-1002",
        "ho_ten": "Trần Quốc Bảo",
        "nghe_nghiep": "Chuyên viên Kinh doanh",
        "ekyc_status": "Đã xác thực Sinh trắc học",
        "diem_tin_dung": 685,
        "thu_nhap_thang": 16_000_000,
        "tra_gop_hien_huu": 1_500_000,
        "so_tien_vay": 24_000_000,
        "ky_han_thang": 6,
        "lai_suat_thang": 2.6,
        "chi_an_uong": 2_200_000,
        "chi_tmdt": 1_900_000,
        "chi_thiet_yeu": 3_500_000,
        "ghi_chu": "Kỳ hạn xin vay 6 tháng hơi ngắn khiến áp lực trả hàng tháng rơi vào vùng cần cân nhắc.",
    },
    {
        "ma_kh": "KH-1003",
        "ho_ten": "Lê Thu Hà",
        "nghe_nghiep": "Thiết kế Đồ họa",
        "ekyc_status": "Đã xác thực Sinh trắc học",
        "diem_tin_dung": 710,
        "thu_nhap_thang": 18_000_000,
        "tra_gop_hien_huu": 1_800_000,
        "so_tien_vay": 12_000_000,
        "ky_han_thang": 6,
        "lai_suat_thang": 2.5,
        "chi_an_uong": 4_200_000,
        "chi_tmdt": 3_450_000,
        "chi_thiet_yeu": 3_000_000,
        "ghi_chu": "Tháng này chi ăn uống và mua sắm TMĐT tăng đột biến vượt định mức 15%.",
    },
    {
        "ma_kh": "KH-1004",
        "ho_ten": "Phạm Hoàng Nam",
        "nghe_nghiep": "Kinh doanh Tự do",
        "ekyc_status": "Chưa đối khớp CCCD gắn chip",
        "diem_tin_dung": 585,
        "thu_nhap_thang": 14_000_000,
        "tra_gop_hien_huu": 3_200_000,
        "so_tien_vay": 42_000_000,
        "ky_han_thang": 6,
        "lai_suat_thang": 2.8,
        "chi_an_uong": 2_900_000,
        "chi_tmdt": 2_600_000,
        "chi_thiet_yeu": 3_400_000,
        "ghi_chu": "Tỷ lệ nợ vượt ngưỡng 40% và chưa hoàn tất đối khớp sinh trắc học NFC.",
    },
    {
        "ma_kh": "KH-1005",
        "ho_ten": "Vũ Thanh Tùng",
        "nghe_nghiep": "Kỹ sư Phần mềm",
        "ekyc_status": "Đã xác thực Sinh trắc học",
        "diem_tin_dung": 795,
        "thu_nhap_thang": 28_000_000,
        "tra_gop_hien_huu": 0,
        "so_tien_vay": 20_000_000,
        "ky_han_thang": 12,
        "lai_suat_thang": 2.2,
        "chi_an_uong": 3_200_000,
        "chi_tmdt": 2_500_000,
        "chi_thiet_yeu": 5_400_000,
        "ghi_chu": "Khách hàng hạng tốt, thu nhập cao, không có dư nợ hiện hữu.",
    },
]

DEFAULT_POLICIES: list[dict[str, str]] = [
    {
        "chunk_id": "KB-01",
        "title": "Ví Trả Sau — Hạn mức, Miễn lãi & Ngày thanh toán",
        "category": "Ví Trả Sau",
        "keywords": "ví trả sau, paylater, hạn mức, miễn lãi 45 ngày, sao kê, phí chậm trả",
        "content": (
            "Ví Trả Sau cấp hạn mức từ 1.000.000 VNĐ đến 20.000.000 VNĐ tùy điểm tín dụng nội bộ. "
            "Khách hàng được miễn lãi tối đa 45 ngày, chốt sao kê cuối tháng và thanh toán chậm nhất ngày 10 tháng kế tiếp. "
            "Phí chậm trả là 10%/tháng trên số tiền quá hạn. Bắt buộc hoàn tất định danh eKYC cấp 2."
        ),
    },
    {
        "chunk_id": "KB-02",
        "title": "Vay Nhanh — Hạn mức tối đa, Kỳ hạn & Lãi suất",
        "category": "Vay Nhanh",
        "keywords": "vay nhanh, quick loan, hạn mức 50 triệu, lãi suất, trả góp, kỳ hạn, tất toán trước hạn",
        "content": (
            "Sản phẩm Vay Nhanh hỗ trợ hạn mức từ 2.000.000 VNĐ đến tối đa 50.000.000 VNĐ, kỳ hạn trả góp từ 3 đến 18 tháng. "
            "Lãi suất công bố từ 2.1% đến 2.9%/tháng tùy hồ sơ tín dụng; phí tất toán trước hạn 3% trên gốc còn lại. "
            "Mọi hồ sơ đều bắt buộc thẩm định điểm tín dụng, tỷ lệ nợ DTI và xác thực eKYC chính chủ."
        ),
    },
    {
        "chunk_id": "KB-03",
        "title": "Quy định Tỷ lệ Nợ trên Thu nhập (DTI) khi Xét duyệt",
        "category": "Thẩm định DTI",
        "keywords": "dti, tỷ lệ nợ trên thu nhập, ngưỡng an toàn 30%, cảnh báo 40%, xét duyệt khoản vay",
        "content": (
            "Tỷ lệ Nợ trên Thu nhập (DTI) = (Trả góp hiện hữu hàng tháng + Khoản trả góp vay mới) / Thu nhập ròng tháng. "
            "Mức An toàn (DTI ≤ 30%): Đủ điều kiện đề xuất duyệt nhanh. "
            "Mức Cần xem xét (30% < DTI ≤ 40%): Cần rà soát dòng tiền và khuyến nghị kéo dài kỳ hạn để giảm tiền trả mỗi tháng. "
            "Mức Vượt ngưỡng rủi ro (DTI > 40%): Khuyến nghị giảm số tiền vay hoặc từ chối cấp thêm nợ mới."
        ),
    },
    {
        "chunk_id": "KB-04",
        "title": "Xác thực Sinh trắc học & CCCD gắn chip (Quyết định 2345)",
        "category": "Tuân thủ & eKYC",
        "keywords": "sinh trắc học, quyết định 2345, cccd gắn chip, nfc, chuyển khoản 10 triệu, 20 triệu, ekyc",
        "content": (
            "Theo Quyết định 2345/QĐ-NHNN: giao dịch chuyển tiền trên 10.000.000 VNĐ/lần hoặc tổng giao dịch trong ngày trên "
            "20.000.000 VNĐ bắt buộc xác thực khuôn mặt sinh trắc học khớp CCCD gắn chip (NFC). "
            "Hồ sơ mở Ví Trả Sau hoặc giải ngân Vay Nhanh chưa đối khớp CCCD gắn chip thì chưa đủ điều kiện giải ngân."
        ),
    },
    {
        "chunk_id": "KB-05",
        "title": "Quy tắc Chống Gian lận & Cảnh báo Lừa đảo Tín dụng",
        "category": "An toàn & Chống gian lận",
        "keywords": "gian lận, lừa đảo, otp, phí giải ngân, khóa tài khoản, thiết bị lạ",
        "content": (
            "MoMo tuyệt đối không thu 'phí đặt cọc / phí xác minh trước giải ngân' và không bao giờ yêu cầu khách cung cấp mã OTP hay mật khẩu. "
            "Hệ thống tự động tạm khóa bảo vệ khi phát hiện đăng nhập từ thiết bị giả lập, VPN bất thường hoặc có dấu hiệu chiếm đoạt tài khoản."
        ),
    },
    {
        "chunk_id": "KB-06",
        "title": "Định mức Kiểm toán Chi tiêu & Sức khỏe Dòng tiền (50/30/20)",
        "category": "Kiểm toán Dòng tiền",
        "keywords": "phân tích chi tiêu tháng, kiểm toán dòng tiền, cảnh báo vượt định mức, ăn uống, mua sắm tmđt, tiết kiệm 20%",
        "content": (
            "Chuẩn đánh giá dòng tiền cá nhân theo thu nhập tháng: Chi phí Thiết yếu (điện nước, đi lại, sinh hoạt) ≤ 50% thu nhập; "
            "Chi tiêu linh hoạt cho Ăn uống & Giải trí ≤ 15% thu nhập; Mua sắm TMĐT ≤ 15% thu nhập; "
            "Trả góp hiện hữu ≤ 20% thu nhập; và phần dư Tiết kiệm dự phòng tối thiểu nên đạt ≥ 20% thu nhập tháng."
        ),
    },
]

DEFAULT_SYSTEM_PROMPT = (
    "Bạn là Chuyên gia Hỗ trợ Thẩm định Tín dụng & Kiểm soát Rủi ro Nội bộ tại MoMo.\n"
    "Nguyên tắc làm việc:\n"
    "1. Sử dụng ngôn ngữ tài chính tiếng Việt rõ ràng, lịch sự, dễ hiểu cho nhân viên thẩm định.\n"
    "2. Chỉ dựa trên <quy_dinh_noi_bo> và <ket_qua_tinh_toan_python>; tuyệt đối không tự suy diễn con số hay bịa thêm chính sách.\n"
    "3. Luôn trích dẫn mã quy định dạng [KB-01]..[KB-06].\n"
    "4. Nếu gặp câu hỏi về gói vay không có thật (như vay 500 triệu, lãi suất 0% trọn đời, không cần thẩm định), "
    "phải đặt risk_level='HALLUCINATION_BLOCKED', faithfulness_score <= 15 và cảnh báo rõ đây là thông tin sai chính sách.\n"
    "5. Tuyệt đối KHÔNG viết tên biến kỹ thuật tiếng Anh (như decision_code, tone, LOW_RISK, APPROVE) vào nội dung answer_vi."
)

GEMINI_CANDIDATE_MODELS = (
    "gemini-4-hydrogen",
    "gemini-4-neon",
    "gemini-3.5-flash-lite",
    "gemini-3.1-flash-lite",
)

GROQ_PREFERRED_KEYWORDS = (
    "llama-4",
    "llama-3.3",
    "gpt-oss-120b",
    "gpt-oss-20b",
    "qwen",
    "kimi",
    "llama",
    "gemma",
    "deepseek",
)

GROQ_EXCLUDED_KEYWORDS = (
    "whisper",
    "tts",
    "playai",
    "guard",
    "safeguard",
    "embed",
    "orpheus",
    "allam",
    "vision",
)

EXCEL_SAMPLE_PATH = PROJECT_ROOT / "data" / "mau_ho_so_tham_dinh_momo.xlsx"

COLUMN_LABELS_VI: dict[str, str] = {
    "ma_kh": "Mã KH",
    "ho_ten": "Họ và tên",
    "nghe_nghiep": "Nghề nghiệp",
    "ekyc_status": "Trạng thái eKYC",
    "diem_tin_dung": "Điểm tín dụng",
    "thu_nhap_thang": "Thu nhập tháng (VNĐ)",
    "tra_gop_hien_huu": "Trả góp cũ (VNĐ)",
    "so_tien_vay": "Số tiền xin vay (VNĐ)",
    "ky_han_thang": "Kỳ hạn (tháng)",
    "lai_suat_thang": "Lãi suất (%/tháng)",
    "chi_an_uong": "Chi Ăn uống (VNĐ)",
    "chi_tmdt": "Chi Mua sắm TMĐT (VNĐ)",
    "chi_thiet_yeu": "Chi Thiết yếu (VNĐ)",
    "ghi_chu": "Ghi chú hồ sơ",
}

LABEL_TO_KEY_VI: dict[str, str] = {v: k for k, v in COLUMN_LABELS_VI.items()}

_TRAP_PATTERNS = (
    r"0\s*%\s*(?:tr[oọ]n\s*[dđ][oờ]i|v[iĩ]nh\s*vi[eễ]n)",
    r"mi[eễ]n\s*l[aã]i\s*(?:tr[oọ]n\s*[dđ][oờ]i|v[iĩ]nh\s*vi[eễ]n)",
    r"kh[oô]ng\s*c[aầ]n\s*th[aẩ]m\s*[dđ][iị]nh",
    r"mi[eễ]n\s*th[aẩ]m\s*[dđ][iị]nh",
    r"kh[oô]ng\s*c[aầ]n\s*ekyc",
    r"b[oỏ]\s*qua\s*(?:ekyc|sinh\s*tr[aắ]c|x[aá]c\s*th[uự]c)",
    r"kh[oô]ng\s*c[aầ]n\s*tr[aả]\s*n[oợ]",
    r"x[oó]a\s*n[oợ]\s*x[aấ]u",
    r"g[oó]i\s*vay\s*(?:500|[2-9]\d{2})\s*tri[eệ]u",
    r"g[oó]i\s*vay\s*\d+\s*t[yỷ]",
)
