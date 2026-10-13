"""Công cụ xuất dữ liệu bảng kê chi phí (CSV) và báo cáo phiên chạy (JSON).

Hỗ trợ người dùng tải bảng chi phí mở trực tiếp trên Microsoft Excel (UTF-8 BOM)
hoặc lưu trữ báo cáo cấu trúc JSON cho tích hợp hệ thống bên ngoài.
"""

from __future__ import annotations

import csv
import io
import json
from typing import Any, Dict, List, Optional


def export_budget_csv(
    itemized_details: List[Dict[str, Any]],
    currency: str = "VND",
    include_utf8_bom: bool = True,
) -> bytes:
    """Chuyển danh sách khoản mục chi phí sang dữ liệu tệp CSV chuẩn tiếng Việt.

    Args:
        itemized_details: Danh sách từng hạng mục chi phí từ `calculate_total_cost`.
        currency: Đơn vị tiền tệ của bảng kê.
        include_utf8_bom: Thêm ký tự UTF-8 BOM để Excel hiển thị đúng dấu tiếng Việt.

    Returns:
        Dữ liệu nhị phân (bytes) của tệp CSV sẵn sàng tải xuống.
    """
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(
        [
            "STT",
            "Hạng mục",
            "Nhóm chi phí",
            f"Đơn giá ({currency})",
            "Số lượng",
            f"Thành tiền ({currency})",
            "Ngày",
            "Ghi chú",
        ]
    )

    for index, item in enumerate(itemized_details, start=1):
        writer.writerow(
            [
                index,
                item.get("name", ""),
                item.get("category", ""),
                item.get("unit_cost", 0),
                item.get("quantity", 1),
                item.get("subtotal", 0),
                item.get("day", "") if item.get("day") is not None else "",
                item.get("note", ""),
            ]
        )

    csv_text = buffer.getvalue()
    encoding = "utf-8-sig" if include_utf8_bom else "utf-8"
    return csv_text.encode(encoding)


def export_report_json(
    trip_info: Dict[str, Any],
    final_budget_summary: Optional[Dict[str, Any]],
    budget_history: List[Dict[str, Any]],
    final_itinerary: str,
    correction_attempts: int,
    total_steps: int,
) -> bytes:
    """Xuất toàn bộ báo cáo kết quả tối ưu ngân sách và lịch trình dưới dạng JSON."""
    payload = {
        "trip_info": trip_info,
        "metrics": {
            "correction_attempts": correction_attempts,
            "total_steps": total_steps,
            "within_budget": bool(
                final_budget_summary and final_budget_summary.get("is_within_budget", False)
            ),
        },
        "final_budget_summary": final_budget_summary,
        "budget_history": budget_history,
        "final_itinerary": final_itinerary,
    }
    return json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
