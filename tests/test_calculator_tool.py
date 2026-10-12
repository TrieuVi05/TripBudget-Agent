"""Kiểm thử đơn vị cho công cụ tính toán ngân sách tools/calculator_tool.py."""

from __future__ import annotations

import unittest

from tools.calculator_tool import calculate_total_cost, format_currency


class TestCalculatorTool(unittest.TestCase):
    """Kiểm tra độ chính xác tất định của công cụ calculate_total_cost."""

    def test_overrun_budget_calculation(self) -> None:
        """Kiểm tra phát hiện vượt ngân sách và xếp hạng khoản chi đắt nhất."""
        expenses = [
            {"name": "Resort 5 sao", "category": "Lưu trú", "unit_cost": 2_800_000, "quantity": 3},
            {"name": "Vé VinWonders + Safari", "category": "Vé tham quan", "unit_cost": 1_350_000, "quantity": 2},
            {"name": "Ẩm thực cao cấp", "category": "Ẩm thực", "unit_cost": 450_000, "quantity": 4},
        ]
        result = calculate_total_cost(expenses, max_budget=7_000_000, currency="VND")

        self.assertEqual(result["status"], "success")
        self.assertEqual(result["total_cost"], 12_900_000.0)
        self.assertFalse(result["is_within_budget"])
        self.assertEqual(result["overrun_amount"], 5_900_000.0)
        self.assertEqual(result["remaining_budget"], -5_900_000.0)
        self.assertEqual(result["top_expensive_items"][0]["name"], "Resort 5 sao")
        self.assertIn("VƯỢT NGÂN SÁCH", result["message"])

    def test_within_budget_with_string_numbers(self) -> None:
        """Kiểm tra phân tích số dạng chuỗi có dấu phân cách hàng nghìn và đạt ngân sách."""
        expenses = [
            {"name": "Khách sạn 3 sao", "category": "Lưu trú", "unit_cost": "750.000", "quantity": 3},
            {"name": "Cáp treo Hòn Thơm", "category": "Vé tham quan", "unit_cost": "650,000", "quantity": 2},
            {"name": "Ăn uống địa phương", "category": "Ẩm thực", "unit_cost": 2_000_000, "quantity": 1},
            {"name": "Thuê xe máy", "category": "Di chuyển", "unit_cost": 180_000, "quantity": 4},
        ]
        result = calculate_total_cost(expenses, max_budget=7_000_000, currency="VND")

        self.assertEqual(result["status"], "success")
        self.assertEqual(result["total_cost"], 6_270_000.0)
        self.assertTrue(result["is_within_budget"])
        self.assertEqual(result["overrun_amount"], 0.0)
        self.assertEqual(result["remaining_budget"], 730_000.0)
        self.assertIn("ĐẠT NGÂN SÁCH", result["message"])

    def test_usd_decimal_precision(self) -> None:
        """Đảm bảo không xảy ra sai số dấu phẩy động khi tính USD."""
        expenses = [{"name": "Khách sạn trung tâm", "category": "Lưu trú", "unit_cost": "49.99", "quantity": 3}]
        result = calculate_total_cost(expenses, max_budget=200.0, currency="USD")
        self.assertEqual(result["total_cost"], 149.97)
        self.assertEqual(result["remaining_budget"], 50.03)
        self.assertEqual(format_currency(7_000_000, "VND"), "7.000.000 VNĐ")

    def test_invalid_inputs_return_error(self) -> None:
        """Kiểm tra phản hồi lỗi rõ ràng khi danh sách chi phí rỗng hoặc ngân sách <= 0."""
        self.assertEqual(calculate_total_cost([], max_budget=5_000_000)["status"], "error")
        self.assertEqual(
            calculate_total_cost([{"name": "Vé", "category": "Khác", "unit_cost": 100}], max_budget=0)["status"],
            "error",
        )


if __name__ == "__main__":
    unittest.main()
