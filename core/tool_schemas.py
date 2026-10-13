"""Mô-đun khai báo lược đồ công cụ (Native Function Calling Schemas) cho Google GenAI SDK."""

from __future__ import annotations

from typing import Dict, List

from google.genai import types

# Ánh xạ tên công cụ kỹ thuật sang tên hiển thị tiếng Việt trong nhật ký Agent
TOOL_DISPLAY_NAMES: Dict[str, str] = {
    "search_travel_info": "Tìm kiếm thông tin du lịch (DuckDuckGo)",
    "calculate_total_cost": "Tính toán & kiểm toán ngân sách (Python Calculator)",
}


def build_tool_declarations() -> List[types.Tool]:
    """Khai báo schema công cụ chuẩn Native Function Calling cho Google GenAI SDK."""
    search_declaration = types.FunctionDeclaration(
        name="search_travel_info",
        description=(
            "Tra cứu trực tuyến thông tin thực tế về điểm tham quan, giá vé, chi phí "
            "ăn uống, phương tiện di chuyển và giá khách sạn/resort/homestay tại điểm đến."
        ),
        parameters=types.Schema(
            type=types.Type.OBJECT,
            properties={
                "query": types.Schema(
                    type=types.Type.STRING,
                    description=(
                        "Từ khóa tìm kiếm cụ thể bằng tiếng Việt hoặc tiếng Anh, "
                        "ví dụ: 'giá vé cáp treo Hòn Thơm Phú Quốc 2025' hoặc 'khách sạn 3 sao Phú Quốc giá rẻ'."
                    ),
                ),
                "max_results": types.Schema(
                    type=types.Type.INTEGER,
                    description="Số lượng kết quả tối đa cần lấy (mặc định 5, tối đa 8).",
                ),
            },
            required=["query"],
        ),
    )

    expense_item_schema = types.Schema(
        type=types.Type.OBJECT,
        properties={
            "name": types.Schema(
                type=types.Type.STRING,
                description="Tên cụ thể của hạng mục chi phí (ví dụ: 'Resort 5 sao gần biển').",
            ),
            "category": types.Schema(
                type=types.Type.STRING,
                description=(
                    "Nhóm chi phí bằng tiếng Việt: 'Lưu trú', 'Ẩm thực', "
                    "'Di chuyển', 'Vé tham quan', hoặc 'Khác'."
                ),
            ),
            "unit_cost": types.Schema(
                type=types.Type.NUMBER,
                description="Đơn giá của hạng mục theo đúng đơn vị tiền tệ chuyến đi.",
            ),
            "quantity": types.Schema(
                type=types.Type.NUMBER,
                description="Số lượng (số đêm, số vé, số bữa ăn, số ngày thuê xe...). Mặc định là 1.",
            ),
            "day": types.Schema(
                type=types.Type.INTEGER,
                description="Ngày thứ mấy trong lịch trình (tùy chọn).",
            ),
            "note": types.Schema(
                type=types.Type.STRING,
                description="Ghi chú ngắn gọn bằng tiếng Việt (tùy chọn).",
            ),
        },
        required=["name", "category", "unit_cost"],
    )

    calculator_declaration = types.FunctionDeclaration(
        name="calculate_total_cost",
        description=(
            "Công cụ tính toán tất định bằng Python để cộng tổng toàn bộ chi phí dự kiến "
            "theo từng hạng mục, đối chiếu với ngân sách tối đa và xác định số tiền còn dư "
            "hoặc vượt ngân sách. Bắt buộc gọi trước khi hoàn thiện lịch trình và sau mỗi lần cắt giảm chi phí."
        ),
        parameters=types.Schema(
            type=types.Type.OBJECT,
            properties={
                "expenses": types.Schema(
                    type=types.Type.ARRAY,
                    items=expense_item_schema,
                    description="Danh sách đầy đủ tất cả các khoản mục chi phí của toàn bộ chuyến đi.",
                ),
                "max_budget": types.Schema(
                    type=types.Type.NUMBER,
                    description="Ngân sách tối đa cho phép của chuyến đi.",
                ),
                "currency": types.Schema(
                    type=types.Type.STRING,
                    description="Đơn vị tiền tệ (ví dụ: 'VND', 'USD').",
                ),
            },
            required=["expenses", "max_budget"],
        ),
    )

    return [
        types.Tool(
            function_declarations=[search_declaration, calculator_declaration]
        )
    ]
