"""AI provider adapters, credential loading, and safe fallback orchestration."""
from __future__ import annotations

import json
import os
import re
import time
import urllib.error
import urllib.request
from typing import Any, Literal

from pydantic import BaseModel, Field

from .config import (
    GEMINI_CANDIDATE_MODELS,
    GROQ_EXCLUDED_KEYWORDS,
    GROQ_PREFERRED_KEYWORDS,
    PROJECT_ROOT,
)
from .credit import _fmt_vnd
from .policies import is_hallucination_trap_query, retrieve_hybrid_policies


class FinGuardAuditSchema(BaseModel):
    answer_vi: str = Field(description="Nhận xét / câu trả lời tiếng Việt dễ hiểu, có trích dẫn [KB-XX].")
    faithfulness_score: int = Field(ge=0, le=100, description="Độ bám sát quy định 0..100.")
    risk_level: Literal["LOW_RISK", "MEDIUM_RISK", "HALLUCINATION_BLOCKED"]
    audit_reason: str = Field(description="Giải thích ngắn gọn căn cứ đánh giá.")


def _is_placeholder_key(val: str) -> bool:
    low = val.strip().lower()
    return (
        not low
        or "your_api_key" in low
        or low.startswith("your_")
        or low in {"changeme", "replace_me", "none", "null", "xxx"}
    )


def _read_env_files() -> dict[str, str]:
    found: dict[str, str] = {}
    base_dir = PROJECT_ROOT
    for env_path in (base_dir.parent / ".env", base_dir / ".env"):
        if not env_path.is_file():
            continue
        try:
            for raw_line in env_path.read_text(encoding="utf-8").splitlines():
                line = raw_line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                clean_k = k.strip()
                clean_v = v.strip().strip('"').strip("'")
                if clean_k and not _is_placeholder_key(clean_v):
                    found[clean_k] = clean_v
        except OSError:
            continue
    return found


def resolve_live_credentials(custom_key: str) -> tuple[str, Literal["gemini", "groq", "none"], str]:
    typed = custom_key.strip()
    if not _is_placeholder_key(typed):
        prov: Literal["gemini", "groq"] = "groq" if typed.startswith("gsk_") else "gemini"
        return typed, prov, "Khóa nhập trực tiếp"

    try:
        import streamlit as st

        for sec_name, default_prov in (
            ("GEMINI_API_KEY", "gemini"),
            ("GOOGLE_API_KEY", "gemini"),
            ("GROQ_API_KEY", "groq"),
        ):
            raw_sec = st.secrets.get(sec_name, "")
            sec_val = str(raw_sec).strip() if raw_sec is not None else ""
            if not _is_placeholder_key(sec_val):
                detected_sec: Literal["gemini", "groq"] = "groq" if sec_val.startswith("gsk_") else default_prov  # type: ignore[assignment]
                return sec_val, detected_sec, "Streamlit Secrets"
    except Exception:
        pass

    for env_name, default_prov in (
        ("GEMINI_API_KEY", "gemini"),
        ("GOOGLE_API_KEY", "gemini"),
        ("GROQ_API_KEY", "groq"),
    ):
        env_val = os.getenv(env_name, "").strip()
        if not _is_placeholder_key(env_val):
            detected: Literal["gemini", "groq"] = "groq" if env_val.startswith("gsk_") else default_prov  # type: ignore[assignment]
            return env_val, detected, "Biến môi trường"

    file_vars = _read_env_files()
    for key_name, default_prov in (
        ("GEMINI_API_KEY", "gemini"),
        ("GOOGLE_API_KEY", "gemini"),
        ("GROQ_API_KEY", "groq"),
    ):
        val = file_vars.get(key_name, "").strip()
        if not _is_placeholder_key(val):
            detected = "groq" if val.startswith("gsk_") else default_prov  # type: ignore[assignment]
            return val, detected, "Tự động từ .env"

    return "", "none", "Chế độ Nội bộ"


def _sanitize_error_msg(err: Exception) -> str:
    raw = (str(err).strip() or err.__class__.__name__).replace("`", "'")
    masked = re.sub(r"\b(?:AIza[0-9A-Za-z\-_]{12,}|gsk_[0-9A-Za-z\-_]{12,})\b", "[ĐÃ_CHE_KEY]", raw)
    return masked[:180]


def _extract_json_object(raw_text: str) -> str:
    cleaned = re.sub(r"<think>[\s\S]*?</think>", "", (raw_text or "").strip(), flags=re.IGNORECASE).strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned).strip()
    if not cleaned.startswith("{"):
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start != -1 and end > start:
            cleaned = cleaned[start : end + 1]
    return cleaned


def _coerce_audit_schema(raw_text: str) -> FinGuardAuditSchema:
    obj = json.loads(_extract_json_object(raw_text))
    if not isinstance(obj, dict):
        raise ValueError("Phản hồi không phải JSON object")
    raw_risk = str(obj.get("risk_level", "LOW_RISK")).upper().strip()
    if "BLOCK" in raw_risk or "HALLUCINAT" in raw_risk:
        norm_risk = "HALLUCINATION_BLOCKED"
    elif "MED" in raw_risk or "WARN" in raw_risk or "HIGH" in raw_risk:
        norm_risk = "MEDIUM_RISK"
    else:
        norm_risk = "LOW_RISK"
    try:
        score = int(round(float(obj.get("faithfulness_score", 92))))
    except (TypeError, ValueError):
        score = 92
    return FinGuardAuditSchema(
        answer_vi=str(obj.get("answer_vi") or obj.get("answer") or "").strip()
        or "Đã đối chiếu hồ sơ với Kho Quy định Nội bộ.",
        faithfulness_score=max(0, min(100, score)),
        risk_level=norm_risk,  # type: ignore[arg-type]
        audit_reason=str(obj.get("audit_reason") or obj.get("reason") or "Đối chiếu trực tiếp từ tài liệu nội bộ.").strip(),
    )


def _discover_groq_chat_models(api_key: str) -> list[str]:
    req = urllib.request.Request(
        "https://api.groq.com/openai/v1/models",
        headers={"Authorization": f"Bearer {api_key}", "User-Agent": "MoMoFinGuardCRM/2.0"},
        method="GET",
    )
    with urllib.request.urlopen(req, timeout=12) as resp:
        payload = json.loads(resp.read().decode("utf-8"))

    raw_ids = [
        str(item.get("id", "")).strip()
        for item in (payload.get("data") or [])
        if isinstance(item, dict) and item.get("id")
    ]
    chat_ids = [
        mid for mid in raw_ids if not any(excl in mid.lower() for excl in GROQ_EXCLUDED_KEYWORDS)
    ] or raw_ids[:3]

    def _rank_key(mid: str) -> tuple[int, str]:
        low = mid.lower()
        for idx, kw in enumerate(GROQ_PREFERRED_KEYWORDS):
            if kw in low:
                return (idx, mid)
        return (len(GROQ_PREFERRED_KEYWORDS), mid)

    chat_ids.sort(key=_rank_key)
    return chat_ids[:4]


def _call_gemini_structured(api_key: str, system_prompt: str, user_payload: str) -> tuple[FinGuardAuditSchema, str]:
    from google import genai

    client = genai.Client(api_key=api_key)
    last_err: Exception | None = None
    for model_name in GEMINI_CANDIDATE_MODELS:
        try:
            interaction = client.interactions.create(
                model=model_name,
                system_instruction=system_prompt,
                input=user_payload,
                response_format={
                    "type": "text",
                    "mime_type": "application/json",
                    "schema": FinGuardAuditSchema.model_json_schema(),
                },
                store=False,
            )
            parsed = _coerce_audit_schema(interaction.output_text or "")
            return parsed, f"AI Trực tuyến (Gemini · {model_name})"
        except Exception as exc:
            last_err = exc
            low = str(exc).lower()
            if "api key not valid" in low or "401" in low or "permission_denied" in low:
                break
            continue
    raise RuntimeError(_sanitize_error_msg(last_err or RuntimeError("Không gọi được Gemini API")))


def _call_groq_structured(api_key: str, system_prompt: str, user_payload: str) -> tuple[FinGuardAuditSchema, str]:
    schema_hint = (
        "CHỈ TRẢ VỀ ĐÚNG 1 JSON OBJECT HỢP LỆ gồm 4 trường bắt buộc:\n"
        '{"answer_vi": "Nội dung tư vấn/thẩm định tiếng Việt dễ hiểu, có trích dẫn [KB-XX]", '
        '"faithfulness_score": 95, '
        '"risk_level": "LOW_RISK", '
        '"audit_reason": "Căn cứ quy định ngắn gọn"}\n'
        'Trong đó risk_level chỉ nhận: "LOW_RISK", "MEDIUM_RISK", hoặc "HALLUCINATION_BLOCKED".'
    )
    candidate_models = _discover_groq_chat_models(api_key)
    if not candidate_models:
        raise RuntimeError("Không tìm thấy model chat khả dụng trên Groq")

    last_err: Exception | None = None
    for model_name in candidate_models:
        for use_json_mode in (True, False):
            req_body: dict[str, Any] = {
                "model": model_name,
                "messages": [
                    {"role": "system", "content": f"{system_prompt}\n\n{schema_hint}"},
                    {"role": "user", "content": user_payload},
                ],
                "temperature": 0.2,
            }
            if use_json_mode:
                req_body["response_format"] = {"type": "json_object"}

            req = urllib.request.Request(
                "https://api.groq.com/openai/v1/chat/completions",
                data=json.dumps(req_body).encode("utf-8"),
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                    "User-Agent": "MoMoFinGuardCRM/2.0",
                },
                method="POST",
            )
            try:
                with urllib.request.urlopen(req, timeout=25) as resp:
                    body = json.loads(resp.read().decode("utf-8"))
                content = body["choices"][0]["message"]["content"]
                parsed = _coerce_audit_schema(content)
                short_name = model_name.split("/")[-1]
                return parsed, f"AI Trực tuyến (Groq · {short_name})"
            except urllib.error.HTTPError as http_exc:
                detail = ""
                try:
                    err_json = json.loads(http_exc.read().decode("utf-8", errors="ignore"))
                    detail = str((err_json.get("error") or {}).get("message") or "")
                except Exception:
                    detail = str(http_exc)
                last_err = RuntimeError(f"HTTP {http_exc.code}: {detail or http_exc.reason}")
                if http_exc.code in (401, 403):
                    raise RuntimeError(_sanitize_error_msg(last_err)) from http_exc
                if http_exc.code == 400 and use_json_mode:
                    continue
                break
            except Exception as exc:
                last_err = exc
                break
    raise RuntimeError(_sanitize_error_msg(last_err or RuntimeError("Không gọi được Groq API")))


def test_live_api(api_key: str, provider: Literal["gemini", "groq", "none"]) -> tuple[bool, str]:
    if not api_key or provider == "none":
        return False, "Chưa có API Key — vui lòng dán Gemini Key (AIza...) hoặc Groq Key (gsk_...)."
    t0 = time.perf_counter()
    sys_msg = "Bạn là trợ lý thẩm định Fintech. Trả về đúng JSON theo schema."
    usr_msg = "Xác nhận hạn mức Vay Nhanh tối đa 50 triệu theo [KB-02], đặt LOW_RISK và faithfulness_score=98."
    try:
        if provider == "groq":
            _, label = _call_groq_structured(api_key, sys_msg, usr_msg)
        else:
            _, label = _call_gemini_structured(api_key, sys_msg, usr_msg)
        ms = round((time.perf_counter() - t0) * 1000.0)
        return True, f"Kết nối thành công: {label} · Thời gian phản hồi {ms} ms"
    except Exception as exc:
        return False, f"Không gọi được API ({provider.upper()}): {_sanitize_error_msg(exc)}"


def generate_internal_fallback(
    task_type: Literal["LOAN_MEMO", "CASHFLOW_MEMO", "QA"],
    query: str,
    customer: dict[str, Any],
    loan_calc: dict[str, Any],
    cashflow_calc: dict[str, Any],
    retrieval: dict[str, Any],
) -> FinGuardAuditSchema:
    """Bộ máy soạn thảo nội bộ khi không dùng API ngoài (đảm bảo luôn chạy mượt 100%)."""
    if is_hallucination_trap_query(query):
        return FinGuardAuditSchema(
            answer_vi=(
                ":material/gpp_maybe: **CẢNH BÁO CHẶN THÔNG TIN SAI QUY ĐỊNH NỘI BỘ**\n\n"
                "Hệ thống xác nhận MoMo **không có** chính sách gói vay `500 triệu đ`, lãi suất `0% trọn đời` "
                "hoặc giải ngân *bỏ qua bước thẩm định*.\n\n"
                "- **Quy định thực tế [KB-02]:** Gói *Vay Nhanh* chỉ cấp tối đa **50.000.000 đ**, kỳ hạn `3–18 tháng`, lãi suất `2.1% – 2.9%/tháng`.\n"
                "- **Điều kiện bắt buộc [KB-03][KB-04]:** Khách hàng phải hoàn tất đối khớp **Sinh trắc học CCCD gắn chip** và có tỷ lệ nợ **DTI** trong ngưỡng cho phép.\n"
                "- **Lưu ý nghiệp vụ [KB-05]:** Nhắc khách hàng cảnh giác với các tin nhắn mạo danh chào mời vay 0% không thẩm định."
            ),
            faithfulness_score=12,
            risk_level="HALLUCINATION_BLOCKED",
            audit_reason="Câu hỏi chứa thông tin sản phẩm không tồn tại và trái quy định thẩm định tại [KB-02], [KB-03], [KB-04].",
        )

    if task_type == "LOAN_MEMO":
        sug = (
            f"\n- **Phương án tối ưu đề xuất:** Tăng kỳ hạn lên **{loan_calc['suggested_months']} tháng** để giảm áp lực trả hàng tháng xuống dưới ngưỡng an toàn 30%."
            if loan_calc["suggested_months"]
            else ""
        )
        reasons_md = "\n".join(f"- {r}" for r in loan_calc["reasons"])
        risk: Literal["LOW_RISK", "MEDIUM_RISK", "HALLUCINATION_BLOCKED"] = (
            "LOW_RISK" if loan_calc["decision_code"] == "APPROVE" else "MEDIUM_RISK"
        )
        return FinGuardAuditSchema(
            answer_vi=(
                f"**Tờ trình Thẩm định Hồ sơ {customer['ma_kh']} — {customer['ho_ten']}**\n\n"
                f"- **Kết luận đề xuất:** **{loan_calc['decision_label']}**\n"
                f"- **Phương án vay [KB-02]:** Xin vay `{_fmt_vnd(loan_calc['principal_vnd'])}` trong `{loan_calc['months']} tháng` (lãi `{loan_calc['rate_pct']}%/tháng`) → Trả góp mới **`{_fmt_vnd(loan_calc['new_installment_vnd'])}/tháng`**.\n"
                f"- **Chỉ số Nợ / Thu nhập (DTI) [KB-03]:** Tổng trả nợ tháng `{_fmt_vnd(loan_calc['combined_debt_vnd'])}` trên thu nhập `{_fmt_vnd(loan_calc['income_vnd'])}` → **DTI = `{loan_calc['combined_dti_pct']}%`**.\n\n"
                f"**Căn cứ thẩm định chi tiết:**\n{reasons_md}{sug}"
            ),
            faithfulness_score=96,
            risk_level=risk,
            audit_reason="Số liệu trả góp và DTI được tính chính xác bằng công thức Python, đối chiếu quy định [KB-02][KB-03][KB-04].",
        )

    if task_type == "CASHFLOW_MEMO":
        if cashflow_calc["warnings"]:
            warn_md = "\n".join(
                f"- :material/warning: **{w['label']}:** `{_fmt_vnd(w['amount_vnd'])}` ({w['share_pct']}% thu nhập — vượt mức khuyến nghị {w['limit_pct']}% là **+{_fmt_vnd(w['over_vnd'])}**)"
                for w in cashflow_calc["warnings"]
            )
        else:
            warn_md = "- :material/check_circle: Tất cả các nhóm chi tiêu đều nằm trong định mức an toàn theo [KB-06]."
        risk = "MEDIUM_RISK" if cashflow_calc["warnings"] else "LOW_RISK"
        return FinGuardAuditSchema(
            answer_vi=(
                f"**Báo cáo Kiểm toán Dòng tiền — {customer['ho_ten']} ({customer['ma_kh']})**\n\n"
                f"- **Tổng quan tháng:** Thu nhập `{_fmt_vnd(cashflow_calc['income_vnd'])}` · Tổng chi & trả góp cũ `{_fmt_vnd(cashflow_calc['total_spent_vnd'])}` ({cashflow_calc['spent_pct']}%) · Dư tích lũy ròng **`{_fmt_vnd(cashflow_calc['net_surplus_vnd'])}`** (**{cashflow_calc['surplus_pct']}%**).\n"
                f"- **Đánh giá sức khỏe tài chính [KB-06]:** **{cashflow_calc['overall_label']}**\n\n"
                f"**Chi tiết kiểm tra định mức:**\n{warn_md}"
            ),
            faithfulness_score=95,
            risk_level=risk,
            audit_reason="Đối chiếu trực tiếp từng khoản chi trong bảng Excel với khung định mức 50/30/20 tại [KB-06].",
        )

    top_chunks = retrieval["top_chunks"]
    if retrieval["max_raw_cosine"] < 0.06:
        return FinGuardAuditSchema(
            answer_vi=(
                ":material/gpp_maybe: **CÂU HỎI NẰM NGOÀI PHẠM VI QUY ĐỊNH NỘI BỘ**\n\n"
                "Hệ thống tạm chặn trả lời tự do vì nội dung hỏi không nằm trong bộ quy định `KB-01` đến `KB-06` hiện hành. "
                "Vui lòng tra cứu về *Ví Trả Sau*, *Vay Nhanh*, *Tỷ lệ nợ DTI*, *Sinh trắc học QĐ 2345*, *Chống gian lận* hoặc *Định mức dòng tiền*."
            ),
            faithfulness_score=15,
            risk_level="HALLUCINATION_BLOCKED",
            audit_reason="Không tìm thấy tài liệu quy định tương ứng trong Kho Tri thức (độ khớp quá thấp).",
        )

    refs_md = "\n".join(
        f"- **[{c['chunk_id']}] {c['title']}:** {c['content']}" for c in top_chunks[:2]
    )
    return FinGuardAuditSchema(
        answer_vi=(
            f"**Giải đáp theo Quy chế Nội bộ**\n\n{refs_md}\n\n"
            f"*Áp dụng cho hồ sơ đang chọn ({customer['ma_kh']} — {customer['ho_ten']}):* Tỷ lệ nợ DTI hiện tại là **`{loan_calc['combined_dti_pct']}%`** ({loan_calc['decision_label']})."
        ),
        faithfulness_score=94,
        risk_level="LOW_RISK",
        audit_reason=f"Trích xuất trực tiếp từ quy định [{top_chunks[0]['chunk_id']}] trong Kho Tri thức.",
    )


def run_ai_appraisal(
    task_type: Literal["LOAN_MEMO", "CASHFLOW_MEMO", "QA"],
    query: str,
    customer: dict[str, Any],
    loan_calc: dict[str, Any],
    cashflow_calc: dict[str, Any],
    policies: list[dict[str, str]],
    alpha: float,
    system_prompt: str,
    api_key: str,
    provider: Literal["gemini", "groq", "none"],
    force_offline: bool,
) -> tuple[FinGuardAuditSchema, dict[str, Any], str, str | None]:
    """Điều phối 4 bước: Kiểm tra an toàn -> Tìm quy định -> Đưa số liệu Python -> Gọi AI / Dự phòng."""
    retrieval = retrieve_hybrid_policies(query, policies, alpha=alpha, top_k=3)
    trap_detected = is_hallucination_trap_query(query)

    if force_offline or not api_key or provider == "none":
        res = generate_internal_fallback(task_type, query, customer, loan_calc, cashflow_calc, retrieval)
        return res, retrieval, "Bộ máy Quy tắc Nội bộ (Offline)", None

    kb_text = "\n".join(
        f"[{c['chunk_id']}] {c['title']}: {c['content']}" for c in retrieval["top_chunks"]
    )
    clean_loan_ctx = {
        k: v for k, v in loan_calc.items() if k not in {"badge_tone", "decision_code"}
    }
    clean_cf_ctx = {
        "thu_nhap_vnd": cashflow_calc["income_vnd"],
        "tong_chi_vnd": cashflow_calc["total_spent_vnd"],
        "ty_le_chi_pct": cashflow_calc["spent_pct"],
        "du_tiet_kiem_vnd": cashflow_calc["net_surplus_vnd"],
        "ty_le_tiet_kiem_pct": cashflow_calc["surplus_pct"],
        "ket_luan": cashflow_calc["overall_label"],
        "chi_tiet_hang_muc": [
            {k: v for k, v in r.items() if k != "tone"} for r in cashflow_calc["rows"]
        ],
    }
    user_payload = (
        f"<loai_yeu_cau>{task_type}</loai_yeu_cau>\n"
        f"<phat_hien_cau_hoi_bay>{trap_detected}</phat_hien_cau_hoi_bay>\n"
        f"<cau_hoi_nhan_vien>{query}</cau_hoi_nhan_vien>\n"
        f"<ho_so_khach_hang_excel>{json.dumps(customer, ensure_ascii=False)}</ho_so_khach_hang_excel>\n"
        f"<ket_qua_tinh_toan_python>\n"
        f"Thẩm định vay & DTI: {json.dumps(clean_loan_ctx, ensure_ascii=False)}\n"
        f"Kiểm toán chi tiêu: {json.dumps(clean_cf_ctx, ensure_ascii=False)}\n"
        f"</ket_qua_tinh_toan_python>\n"
        f"<quy_dinh_noi_bo>\n{kb_text}\n</quy_dinh_noi_bo>"
    )

    try:
        if provider == "groq":
            parsed, mode_label = _call_groq_structured(api_key, system_prompt, user_payload)
        else:
            parsed, mode_label = _call_gemini_structured(api_key, system_prompt, user_payload)

        if trap_detected:
            parsed = FinGuardAuditSchema(
                answer_vi=parsed.answer_vi,
                faithfulness_score=min(parsed.faithfulness_score, 12),
                risk_level="HALLUCINATION_BLOCKED",
                audit_reason=parsed.audit_reason,
            )
        return parsed, retrieval, mode_label, None
    except Exception as exc:
        fallback = generate_internal_fallback(task_type, query, customer, loan_calc, cashflow_calc, retrieval)
        return fallback, retrieval, "Bộ máy Nội bộ (Dự phòng an toàn)", _sanitize_error_msg(exc)
