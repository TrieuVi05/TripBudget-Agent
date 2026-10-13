"""Kiểm thử đơn vị cho mô-đun prompt (core/prompts.py) và lược đồ công cụ (core/tool_schemas.py)."""

from __future__ import annotations

import unittest

from config.settings import DEFAULT_DEMO_SCENARIO
from core.prompts import build_system_instruction, build_user_prompt
from core.tool_schemas import TOOL_DISPLAY_NAMES, build_tool_declarations
from core.travel_agent import TripRequest


class TestPromptsAndSchemas(unittest.TestCase):
    """Đảm bảo câu lệnh hệ thống và khai báo Native Function Calling đầy đủ, chuẩn tiếng Việt."""

    def test_system_instruction_contains_workflow_and_limit(self) -> None:
        """Kiểm tra hướng dẫn hệ thống nhúng đúng số vòng tự điều chỉnh và tên 2 công cụ."""
        prompt = build_system_instruction(max_corrections=3)
        self.assertIn("search_travel_info", prompt)
        self.assertIn("calculate_total_cost", prompt)
        self.assertIn("tối đa 3 lần", prompt)
        self.assertIn("tiếng Việt", prompt)

    def test_user_prompt_formats_trip_parameters(self) -> None:
        """Kiểm tra đề bài người dùng hiển thị đúng điểm đến, ngân sách và số ngày."""
        trip = TripRequest(**DEFAULT_DEMO_SCENARIO)
        user_prompt = build_user_prompt(trip)
        self.assertIn("Phú Quốc, Việt Nam", user_prompt)
        self.assertIn("7.000.000 VNĐ", user_prompt)
        self.assertIn("4 ngày", user_prompt)

    def test_tool_declarations_include_both_tools(self) -> None:
        """Đảm bảo khai báo Gemini Tool chứa đầy đủ 2 hàm và ánh xạ hiển thị tiếng Việt."""
        tools = build_tool_declarations()
        self.assertEqual(len(tools), 1)
        declarations = tools[0].function_declarations
        self.assertIsNotNone(declarations)
        names = [decl.name for decl in declarations]
        self.assertEqual(names, ["search_travel_info", "calculate_total_cost"])
        for name in names:
            self.assertIn(name, TOOL_DISPLAY_NAMES)


if __name__ == "__main__":
    unittest.main()
