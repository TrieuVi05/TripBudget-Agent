"""Công cụ tính toán ngân sách tất định (Deterministic Budget Calculator).

Thực hiện cộng tổng các khoản mục chi phí bằng logic Python chính xác (Decimal),
tính phần ngân sách còn lại hoặc mức vượt ngân sách để phục vụ vòng lặp tự điều chỉnh.
"""

from __future__ import annotations

import re
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from typing import Any, Dict, List, Optional


def _to_decimal(value: Any, field_name: str) -> Decimal:
    """Chuyển đổi an toàn giá trị số (kể cả chuỗi có dấu phẩy) sang Decimal."""
    if isinstance(value, bool):
        raise ValueError(f"Trường '{field_name}' không thể là giá trị boolean.")
    if isinstance(value, Decimal):
        return value
    if isinstance(value, (int, float)):
        return Decimal(str(value))
    if isinstance(value, str):
        # Loại bỏ khoảng trắng và ký hiệu tiền tệ thường gặp nếu mô hình truyền chuỗi
        cleaned = re.sub(r"[^\d.,\-]", "", value.strip())
        if not cleaned:
            raise ValueError(f"Trường '{field_name}' không chứa giá trị số hợp lệ: '{value}'.")
        # Xử lý dấu phân cách hàng nghìn (ví dụ: 1,500,000 hoặc 1.500.000)
        if "," in cleaned and "." not in cleaned:
            parts = cleaned.split(",")
            if all(len(part) == 3 for part in parts[1:]):
                cleaned = "".join(parts)
            else:
                cleaned = cleaned.replace(",", ".")
        elif "." in cleaned and "," not in cleaned:
            parts = cleaned.split(".")
            if len(parts) > 2 or (len(parts) == 2 and len(parts[1]) == 3 and len(parts[0]) >= 1):
                cleaned = "".join(parts)
        elif "," in cleaned and "." in cleaned:
            # Nếu dấu phẩy đứng trước dấu chấm (1,500.50) thì xóa dấu phẩy
            if cleaned.rfind(",") < cleaned.rfind("."):
                cleaned = cleaned.replace(",", "")
            else:
                # Định dạng Việt Nam (1.500,50)
                cleaned = cleaned.replace(".", "").replace(",", ".")
        try:
            return Decimal(cleaned)
        except InvalidOperation as exc:
            raise ValueError(f"Không thể chuyển đổi '{field_name}' sang số: '{value}'.") from exc
    raise ValueError(f"Kiểu dữ liệu không hợp lệ cho trường '{field_name}': {type(value).__name__}.")


def _round_money(amount: Decimal, currency: str) -> float:
    """Làm tròn số tiền phù hợp theo loại tiền tệ."""
    normalized_currency = (currency or "VND").upper().strip()
    if normalized_currency in {"VND", "JPY", "KRW"}:
        quantized = amount.quantize(Decimal("1"), rounding=ROUND_HALF_UP)
        return float(quantized)
    quantized = amount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return float(quantized)


def format_currency(amount: float, currency: str = "VND") -> str:
    """Định dạng số tiền dễ đọc theo chuẩn tiếng Việt."""
    normalized_currency = (currency or "VND").upper().strip()
    if normalized_currency == "VND":
        return f"{round(amount):,.0f} VNĐ".replace(",", ".")
    if normalized_currency == "USD":
        return f"{amount:,.2f} USD"
    return f"{amount:,.2f} {normalized_currency}"


def format_compact_currency(amount: float, currency: str = "VND") -> str:
    """Định dạng rút gọn số tiền (ví dụ: 7,0 triệu VNĐ) phục vụ hiển thị tóm tắt."""
    normalized_currency = (currency or "VND").upper().strip()
    if normalized_currency == "VND" and abs(amount) >= 1_000_000:
        millions = amount / 1_000_000
        return f"{millions:,.2f} triệu VNĐ".replace(".", ",")
    return format_currency(amount, normalized_currency)


def compute_cost_metrics(
    total_cost: float,
    num_travelers: int,
    duration_days: int,
    currency: str = "VND",
) -> Dict[str, Any]:
    """Tính chi phí bình quân theo từng hành khách và theo từng ngày du lịch."""
    safe_travelers = max(1, int(num_travelers))
    safe_days = max(1, int(duration_days))
    total_dec = _to_decimal(total_cost, "total_cost")

    cost_per_person = _round_money(total_dec / Decimal(safe_travelers), currency)
    cost_per_day = _round_money(total_dec / Decimal(safe_days), currency)
    cost_per_person_per_day = _round_money(
        total_dec / Decimal(safe_travelers * safe_days), currency
    )

    return {
        "cost_per_person": cost_per_person,
        "cost_per_day": cost_per_day,
        "cost_per_person_per_day": cost_per_person_per_day,
        "currency": (currency or "VND").upper().strip(),
    }


def calculate_total_cost(
    expenses: List[Dict[str, Any]],
    max_budget: float,
    currency: str = "VND",
) -> Dict[str, Any]:
    """Tính tổng chi phí du lịch theo từng hạng mục và đối chiếu với ngân sách tối đa.

    Args:
        expenses: Danh sách các khoản chi phí. Mỗi phần tử gồm:
            - name (str): Tên hạng mục chi phí (ví dụ: "Khách sạn 3 sao gần biển").
            - category (str): Phân loại (Lưu trú, Ẩm thực, Di chuyển, Vé tham quan, Khác).
            - unit_cost (float): Đơn giá của hạng mục.
            - quantity (float, tùy chọn): Số lượng (số đêm, số vé, số bữa...), mặc định 1.
            - day (int, tùy chọn): Ngày áp dụng trong lịch trình.
            - note (str, tùy chọn): Ghi chú chi tiết.
        max_budget: Ngân sách tối đa cho toàn bộ chuyến đi.
        currency: Đơn vị tiền tệ (mặc định "VND").

    Returns:
        Từ điển kết quả tất định chứa tổng chi phí, số tiền còn lại/vượt ngân sách,
        cờ trạng thái hợp lệ, phân bổ theo hạng mục và thông điệp bằng tiếng Việt.
    """
    normalized_currency = (currency or "VND").upper().strip()

    try:
        budget_dec = _to_decimal(max_budget, "max_budget")
    except ValueError as exc:
        return {
            "status": "error",
            "message": str(exc),
        }

    if budget_dec <= Decimal("0"):
        return {
            "status": "error",
            "message": "Ngân sách tối đa (max_budget) phải lớn hơn 0.",
        }

    if not isinstance(expenses, list) or len(expenses) == 0:
        return {
            "status": "error",
            "message": "Danh sách chi phí (expenses) phải là một mảng có ít nhất 1 hạng mục.",
        }

    total_dec = Decimal("0")
    category_totals_dec: Dict[str, Decimal] = {}
    itemized_details: List[Dict[str, Any]] = []

    for index, raw_item in enumerate(expenses, start=1):
        if not isinstance(raw_item, dict):
            return {
                "status": "error",
                "message": f"Khoản mục thứ {index} không đúng định dạng đối tượng từ điển.",
            }

        item_name = str(
            raw_item.get("name")
            or raw_item.get("item_name")
            or raw_item.get("description")
            or f"Hạng mục #{index}"
        ).strip()
        category = str(raw_item.get("category") or "Khác").strip() or "Khác"

        raw_unit_cost = raw_item.get("unit_cost")
        if raw_unit_cost is None:
            raw_unit_cost = raw_item.get("cost", raw_item.get("amount"))
        if raw_unit_cost is None:
            return {
                "status": "error",
                "message": f"Khoản mục '{item_name}' thiếu trường đơn giá (unit_cost).",
            }

        raw_quantity = raw_item.get("quantity", 1)
        if raw_quantity is None:
            raw_quantity = 1

        try:
            unit_cost_dec = _to_decimal(raw_unit_cost, f"expenses[{index}].unit_cost")
            quantity_dec = _to_decimal(raw_quantity, f"expenses[{index}].quantity")
        except ValueError as exc:
            return {
                "status": "error",
                "message": str(exc),
            }

        if unit_cost_dec < Decimal("0") or quantity_dec < Decimal("0"):
            return {
                "status": "error",
                "message": f"Đơn giá và số lượng của '{item_name}' không được âm.",
            }

        subtotal_dec = unit_cost_dec * quantity_dec
        total_dec += subtotal_dec
        category_totals_dec[category] = category_totals_dec.get(category, Decimal("0")) + subtotal_dec

        day_value: Optional[Any] = raw_item.get("day")
        note_value = str(raw_item.get("note", "")).strip()

        itemized_details.append(
            {
                "name": item_name,
                "category": category,
                "unit_cost": _round_money(unit_cost_dec, normalized_currency),
                "quantity": float(quantity_dec),
                "subtotal": _round_money(subtotal_dec, normalized_currency),
                "day": day_value,
                "note": note_value,
            }
        )

    remaining_dec = budget_dec - total_dec
    overrun_dec = max(Decimal("0"), total_dec - budget_dec)
    is_within_budget = total_dec <= budget_dec
    utilization_pct = float(
        ((total_dec / budget_dec) * Decimal("100")).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
    )

    total_cost = _round_money(total_dec, normalized_currency)
    max_budget_rounded = _round_money(budget_dec, normalized_currency)
    remaining_budget = _round_money(remaining_dec, normalized_currency)
    overrun_amount = _round_money(overrun_dec, normalized_currency)

    category_breakdown = {
        cat: _round_money(cat_total, normalized_currency)
        for cat, cat_total in sorted(
            category_totals_dec.items(), key=lambda pair: pair[1], reverse=True
        )
    }

    # Xác định các hạng mục tốn kém nhất để gợi ý cho vòng tự điều chỉnh ngân sách
    top_expensive_items = sorted(
        itemized_details, key=lambda entry: entry["subtotal"], reverse=True
    )[:3]

    if is_within_budget:
        status_message = (
            f"ĐẠT NGÂN SÁCH: Tổng chi phí là {format_currency(total_cost, normalized_currency)} "
            f"({utilization_pct:.1f}% ngân sách tối đa {format_currency(max_budget_rounded, normalized_currency)}). "
            f"Còn dư {format_currency(remaining_budget, normalized_currency)}."
        )
    else:
        status_message = (
            f"VƯỢT NGÂN SÁCH: Tổng chi phí là {format_currency(total_cost, normalized_currency)}, "
            f"vượt mức tối đa {format_currency(max_budget_rounded, normalized_currency)} "
            f"số tiền {format_currency(overrun_amount, normalized_currency)} ({utilization_pct:.1f}% ngân sách). "
            "Cần cắt giảm hoặc thay thế các hạng mục đắt đỏ và tính toán lại."
        )

    return {
        "status": "success",
        "currency": normalized_currency,
        "item_count": len(itemized_details),
        "total_cost": total_cost,
        "max_budget": max_budget_rounded,
        "remaining_budget": remaining_budget,
        "overrun_amount": overrun_amount,
        "is_within_budget": is_within_budget,
        "budget_utilization_percent": utilization_pct,
        "category_breakdown": category_breakdown,
        "top_expensive_items": top_expensive_items,
        "itemized_details": itemized_details,
        "message": status_message,
    }


def compare_budget_attempts(budget_history: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    """So sánh chi phí giữa phương án kiểm toán đầu tiên và phương án cuối cùng.

    Args:
        budget_history: Danh sách ảnh chụp ngân sách theo thứ tự các lần kiểm toán.

    Returns:
        Từ điển tóm tắt mức tiết kiệm (số tiền và phần trăm giảm) hoặc None nếu ít hơn 2 lần.
    """
    if len(budget_history) < 2:
        return None

    initial = budget_history[0]
    final = budget_history[-1]
    currency = str(final.get("currency") or initial.get("currency") or "VND").upper()

    initial_cost = _to_decimal(initial.get("total_cost", 0), "initial_cost")
    final_cost = _to_decimal(final.get("total_cost", 0), "final_cost")
    saved_dec = initial_cost - final_cost

    if initial_cost > Decimal("0"):
        reduction_pct = float(
            ((saved_dec / initial_cost) * Decimal("100")).quantize(
                Decimal("0.01"), rounding=ROUND_HALF_UP
            )
        )
    else:
        reduction_pct = 0.0

    saved_amount = _round_money(saved_dec, currency)
    return {
        "currency": currency,
        "initial_cost": _round_money(initial_cost, currency),
        "final_cost": _round_money(final_cost, currency),
        "saved_amount": saved_amount,
        "reduction_percent": reduction_pct,
        "audit_rounds": len(budget_history),
    }
