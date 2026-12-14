"""Excel import/export and customer-record normalization."""
from __future__ import annotations

import io
import xml.etree.ElementTree as ET
import zipfile
from typing import Any
from xml.sax.saxutils import escape as xml_escape

import numpy as np
import pandas as pd

from .config import COLUMN_LABELS_VI, DEFAULT_CUSTOMER_RECORDS, EXCEL_SAMPLE_PATH, LABEL_TO_KEY_VI


def _col_letter(col_idx: int) -> str:
    """Chuyển chỉ số cột 0-based thành chữ cái cột Excel (A, B, ..., Z, AA...)."""
    result = ""
    n = col_idx + 1
    while n > 0:
        n, rem = divmod(n - 1, 26)
        result = chr(65 + rem) + result
    return result


def dataframe_to_xlsx_bytes(df: pd.DataFrame, sheet_name: str = "HoSoThamDinh") -> bytes:
    """Xuất DataFrame ra định dạng chuẩn OpenXML .xlsx mở được trực tiếp bằng Excel."""
    export_df = df.rename(columns=COLUMN_LABELS_VI)
    headers = [str(col) for col in export_df.columns]
    rows_data: list[list[Any]] = [headers] + export_df.fillna("").values.tolist()

    sheet_rows_xml: list[str] = []
    for r_idx, row_vals in enumerate(rows_data, start=1):
        cells_xml: list[str] = []
        for c_idx, val in enumerate(row_vals):
            ref = f"{_col_letter(c_idx)}{r_idx}"
            if r_idx > 1 and isinstance(val, (int, float, np.integer, np.floating)) and not isinstance(val, bool):
                cells_xml.append(f'<c r="{ref}"><v>{val}</v></c>')
            else:
                safe_txt = xml_escape(str(val))
                cells_xml.append(
                    f'<c r="{ref}" t="inlineStr"><is><t xml:space="preserve">{safe_txt}</t></is></c>'
                )
        sheet_rows_xml.append(f'<row r="{r_idx}">{"".join(cells_xml)}</row>')

    worksheet_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        f'<sheetData>{"".join(sheet_rows_xml)}</sheetData>'
        "</worksheet>"
    )
    content_types_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
        '<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        "</Types>"
    )
    rels_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
        "</Relationships>"
    )
    safe_sheet = xml_escape(sheet_name[:31] or "HoSo")
    workbook_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        f'<sheets><sheet name="{safe_sheet}" sheetId="1" r:id="rId1"/></sheets>'
        "</workbook>"
    )
    wb_rels_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>'
        "</Relationships>"
    )

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types_xml)
        zf.writestr("_rels/.rels", rels_xml)
        zf.writestr("xl/workbook.xml", workbook_xml)
        zf.writestr("xl/_rels/workbook.xml.rels", wb_rels_xml)
        zf.writestr("xl/worksheets/sheet1.xml", worksheet_xml)
    return buf.getvalue()


def _col_letters_to_idx(cell_ref: str) -> int:
    letters = "".join(ch for ch in cell_ref if ch.isalpha()).upper()
    idx = 0
    for ch in letters:
        idx = idx * 26 + (ord(ch) - 64)
    return max(0, idx - 1)


def xlsx_bytes_to_dataframe(raw_bytes: bytes) -> pd.DataFrame:
    """Đọc file .xlsx tải lên thành DataFrame (hỗ trợ cả sharedStrings lẫn inlineStr)."""
    ns = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    with zipfile.ZipFile(io.BytesIO(raw_bytes), mode="r") as zf:
        shared_strings: list[str] = []
        if "xl/sharedStrings.xml" in zf.namelist():
            ss_root = ET.fromstring(zf.read("xl/sharedStrings.xml"))
            for si in ss_root.findall("m:si", ns):
                texts = [t.text or "" for t in si.findall(".//m:t", ns)]
                shared_strings.append("".join(texts))

        sheet_path = next(
            (name for name in sorted(zf.namelist()) if name.startswith("xl/worksheets/sheet") and name.endswith(".xml")),
            None,
        )
        if not sheet_path:
            raise ValueError("File Excel không chứa trang tính hợp lệ.")

        ws_root = ET.fromstring(zf.read(sheet_path))
        parsed_rows: list[list[Any]] = []
        for row_el in ws_root.findall(".//m:sheetData/m:row", ns):
            row_dict: dict[int, Any] = {}
            max_col = -1
            for c_el in row_el.findall("m:c", ns):
                ref = c_el.attrib.get("r", "A1")
                c_idx = _col_letters_to_idx(ref)
                max_col = max(max_col, c_idx)
                c_type = c_el.attrib.get("t", "")
                if c_type == "inlineStr":
                    val = "".join(t.text or "" for t in c_el.findall(".//m:t", ns))
                elif c_type == "s":
                    v_el = c_el.find("m:v", ns)
                    s_idx = int(v_el.text) if (v_el is not None and v_el.text) else 0
                    val = shared_strings[s_idx] if 0 <= s_idx < len(shared_strings) else ""
                else:
                    v_el = c_el.find("m:v", ns)
                    raw_v = v_el.text if (v_el is not None and v_el.text is not None) else ""
                    if raw_v == "":
                        val = ""
                    else:
                        try:
                            num = float(raw_v)
                            val = int(num) if num.is_integer() else num
                        except ValueError:
                            val = raw_v
                row_dict[c_idx] = val
            if max_col >= 0:
                parsed_rows.append([row_dict.get(i, "") for i in range(max_col + 1)])

    if len(parsed_rows) < 2:
        raise ValueError("File Excel cần có dòng tiêu đề và ít nhất 1 dòng hồ sơ khách hàng.")

    raw_headers = [str(h).strip() for h in parsed_rows[0]]
    mapped_headers = [LABEL_TO_KEY_VI.get(h, h) for h in raw_headers]
    df = pd.DataFrame(parsed_rows[1:], columns=mapped_headers)
    return normalize_customer_dataframe(df)


def normalize_customer_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """Đảm bảo bảng dữ liệu khách hàng có đủ các cột chuẩn và đúng kiểu số liệu."""
    renamed = df.rename(columns=LABEL_TO_KEY_VI).copy()
    defaults: dict[str, Any] = {
        "ma_kh": "KH-NEW",
        "ho_ten": "Khách hàng mới",
        "nghe_nghiep": "Nhân viên văn phòng",
        "ekyc_status": "Đã xác thực Sinh trắc học",
        "diem_tin_dung": 700,
        "thu_nhap_thang": 15_000_000,
        "tra_gop_hien_huu": 0,
        "so_tien_vay": 10_000_000,
        "ky_han_thang": 6,
        "lai_suat_thang": 2.5,
        "chi_an_uong": 2_000_000,
        "chi_tmdt": 1_500_000,
        "chi_thiet_yeu": 3_000_000,
        "ghi_chu": "",
    }
    for col, default_val in defaults.items():
        if col not in renamed.columns:
            renamed[col] = default_val

    int_cols = [
        "diem_tin_dung",
        "thu_nhap_thang",
        "tra_gop_hien_huu",
        "so_tien_vay",
        "ky_han_thang",
        "chi_an_uong",
        "chi_tmdt",
        "chi_thiet_yeu",
    ]
    for col in int_cols:
        renamed[col] = pd.to_numeric(renamed[col], errors="coerce").fillna(defaults[col]).astype(int)
    renamed["ky_han_thang"] = renamed["ky_han_thang"].clip(lower=1, upper=60)
    renamed["thu_nhap_thang"] = renamed["thu_nhap_thang"].clip(lower=1_000_000)
    renamed["lai_suat_thang"] = (
        pd.to_numeric(renamed["lai_suat_thang"], errors="coerce").fillna(2.5).astype(float)
    )
    for str_col in ("ma_kh", "ho_ten", "nghe_nghiep", "ekyc_status", "ghi_chu"):
        renamed[str_col] = renamed[str_col].fillna(defaults[str_col]).astype(str)

    ordered_cols = list(COLUMN_LABELS_VI.keys())
    return renamed[ordered_cols].reset_index(drop=True)


def ensure_sample_excel_on_disk() -> None:
    """Tự động tạo sẵn file Excel mẫu trong thư mục data/ khi khởi chạy ứng dụng."""
    try:
        EXCEL_SAMPLE_PATH.parent.mkdir(parents=True, exist_ok=True)
        if not EXCEL_SAMPLE_PATH.is_file():
            sample_df = pd.DataFrame(DEFAULT_CUSTOMER_RECORDS)
            EXCEL_SAMPLE_PATH.write_bytes(dataframe_to_xlsx_bytes(sample_df))
    except OSError:
        pass
