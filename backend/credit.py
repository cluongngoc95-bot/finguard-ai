"""Credit appraisal and cashflow domain calculations."""
from __future__ import annotations

from typing import Any


def _fmt_vnd(amount: float | int) -> str:
    return f"{int(round(amount)):,}".replace(",", ".") + " đ"


def appraise_customer_loan(
    record: dict[str, Any],
    override_amount: int | None = None,
    override_months: int | None = None,
    override_rate: float | None = None,
) -> dict[str, Any]:
    """Tính toán chính xác nghĩa vụ trả góp, tỷ lệ nợ DTI và phân loại điều kiện duyệt."""
    income = max(1, int(record["thu_nhap_thang"]))
    existing_debt = max(0, int(record["tra_gop_hien_huu"]))
    principal = int(override_amount if override_amount is not None else record["so_tien_vay"])
    months = max(1, int(override_months if override_months is not None else record["ky_han_thang"]))
    rate_pct = float(override_rate if override_rate is not None else record["lai_suat_thang"])

    monthly_principal = round(principal / months)
    monthly_interest = round(principal * (rate_pct / 100.0))
    new_installment = monthly_principal + monthly_interest
    total_repayable = principal + monthly_interest * months
    total_interest = monthly_interest * months

    combined_debt = existing_debt + new_installment
    loan_only_dti = round((new_installment / income) * 100.0, 2)
    combined_dti = round((combined_debt / income) * 100.0, 2)

    ekyc_ok = "đã xác thực" in str(record.get("ekyc_status", "")).lower()
    credit_score = int(record.get("diem_tin_dung", 700))
    over_cap = principal > 50_000_000

    reasons: list[str] = []
    if over_cap:
        reasons.append("Số tiền vay vượt trần 50.000.000 đ của sản phẩm Vay Nhanh [KB-02]")
    if not ekyc_ok:
        reasons.append("Chưa hoàn tất đối khớp CCCD gắn chip / Sinh trắc học [KB-04]")
    if credit_score < 600:
        reasons.append(f"Điểm tín dụng nội bộ thấp ({credit_score} < 600)")

    if over_cap or not ekyc_ok or combined_dti > 40.0 or credit_score < 600:
        decision_code = "REJECT_OR_REDUCE"
        decision_label = "Chưa đủ điều kiện / Cần giảm mức vay"
        badge_tone = "red"
        if combined_dti > 40.0:
            reasons.append(f"Tổng tỷ lệ nợ DTI ({combined_dti}%) vượt ngưỡng rủi ro tối đa 40% [KB-03]")
    elif combined_dti > 30.0 or credit_score < 660:
        decision_code = "REVIEW_TERM"
        decision_label = "Cần xem xét thêm / Nên tăng kỳ hạn"
        badge_tone = "amber"
        reasons.append(
            f"Tổng tỷ lệ nợ DTI ({combined_dti}%) nằm trong vùng lưu ý 30%–40% [KB-03]"
        )
    else:
        decision_code = "APPROVE"
        decision_label = "Đủ điều kiện đề xuất duyệt"
        badge_tone = "green"
        reasons.append(
            f"Tổng tỷ lệ nợ DTI ({combined_dti}%) nằm trong ngưỡng an toàn ≤ 30%, eKYC hợp lệ [KB-02][KB-03][KB-04]"
        )

    # Gợi ý kỳ hạn tối ưu để đưa DTI về <= 30% nếu có thể
    suggested_months: int | None = None
    if combined_dti > 30.0 and not over_cap:
        for candidate_m in (9, 12, 15, 18):
            if candidate_m > months:
                cand_pay = round(principal / candidate_m) + monthly_interest
                cand_dti = ((existing_debt + cand_pay) / income) * 100.0
                if cand_dti <= 30.0:
                    suggested_months = candidate_m
                    break

    return {
        "ma_kh": record["ma_kh"],
        "ho_ten": record["ho_ten"],
        "income_vnd": income,
        "existing_debt_vnd": existing_debt,
        "principal_vnd": principal,
        "months": months,
        "rate_pct": rate_pct,
        "monthly_principal_vnd": monthly_principal,
        "monthly_interest_vnd": monthly_interest,
        "new_installment_vnd": new_installment,
        "total_interest_vnd": total_interest,
        "total_repayable_vnd": total_repayable,
        "combined_debt_vnd": combined_debt,
        "loan_only_dti_pct": loan_only_dti,
        "combined_dti_pct": combined_dti,
        "ekyc_ok": ekyc_ok,
        "credit_score": credit_score,
        "over_cap": over_cap,
        "decision_code": decision_code,
        "decision_label": decision_label,
        "badge_tone": badge_tone,
        "reasons": reasons,
        "suggested_months": suggested_months,
    }


def audit_customer_cashflow(record: dict[str, Any]) -> dict[str, Any]:
    """Kiểm toán cơ cấu chi tiêu tháng của khách hàng dựa trên định mức an toàn [KB-06]."""
    income = max(1, int(record["thu_nhap_thang"]))
    items_spec = [
        ("Ăn uống & Giải trí", int(record["chi_an_uong"]), 0.15, "Chi tiêu linh hoạt"),
        ("Mua sắm TMĐT", int(record["chi_tmdt"]), 0.15, "Chi tiêu linh hoạt"),
        ("Trả góp hiện hữu", int(record["tra_gop_hien_huu"]), 0.20, "Nghĩa vụ trả nợ"),
        ("Chi phí Thiết yếu (điện nước, đi lại)", int(record["chi_thiet_yeu"]), 0.50, "Thiết yếu"),
    ]

    rows: list[dict[str, Any]] = []
    warnings_list: list[dict[str, Any]] = []
    total_spent = 0

    for label, amount, limit_ratio, group_name in items_spec:
        total_spent += amount
        limit_vnd = round(income * limit_ratio)
        share_pct = round((amount / income) * 100.0, 1)
        limit_pct = round(limit_ratio * 100.0, 1)
        over_vnd = max(0, amount - limit_vnd)

        if amount > limit_vnd * 1.25:
            status_vi = "Vượt cao"
            tone = "red"
        elif amount > limit_vnd:
            status_vi = "Vượt nhẹ"
            tone = "amber"
        else:
            status_vi = "Trong định mức"
            tone = "green"

        row_info = {
            "label": label,
            "group": group_name,
            "amount_vnd": amount,
            "limit_vnd": limit_vnd,
            "share_pct": share_pct,
            "limit_pct": limit_pct,
            "over_vnd": over_vnd,
            "status_vi": status_vi,
            "tone": tone,
        }
        rows.append(row_info)
        if over_vnd > 0:
            warnings_list.append(row_info)

    net_surplus = income - total_spent
    surplus_pct = round((net_surplus / income) * 100.0, 1)
    spent_pct = round((total_spent / income) * 100.0, 1)

    if net_surplus < round(income * 0.20) or len(warnings_list) >= 2:
        overall_label = "Cần điều chỉnh chi tiêu linh hoạt"
        overall_tone = "amber" if net_surplus >= 0 else "red"
    elif len(warnings_list) == 1:
        overall_label = "Khá ổn định (Lưu ý 1 hạng mục vượt nhẹ)"
        overall_tone = "amber"
    else:
        overall_label = "Dòng tiền lành mạnh, dư địa trả nợ tốt"
        overall_tone = "green"

    return {
        "income_vnd": income,
        "total_spent_vnd": total_spent,
        "spent_pct": spent_pct,
        "net_surplus_vnd": net_surplus,
        "surplus_pct": surplus_pct,
        "rows": rows,
        "warnings": warnings_list,
        "overall_label": overall_label,
        "overall_tone": overall_tone,
    }
