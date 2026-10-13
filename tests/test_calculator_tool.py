"""Kiểm thử đơn vị cho công cụ tính toán ngân sách tools/calculator_tool.py."""

from __future__ import annotations

import unittest

from tools.calculator_tool import (
    calculate_total_cost,
    compare_budget_attempts,
    compute_cost_metrics,
    format_compact_currency,
    format_currency,
)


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

    def test_compact_currency_and_cost_metrics(self) -> None:
        """Kiểm tra định dạng tiền rút gọn và tính chi phí bình quân theo người/ngày."""
        self.assertEqual(format_compact_currency(7_500_000, "VND"), "7,50 triệu VNĐ")
        self.assertEqual(format_compact_currency(500_000, "VND"), "500.000 VNĐ")

        metrics = compute_cost_metrics(6_400_000, num_travelers=2, duration_days=4, currency="VND")
        self.assertEqual(metrics["cost_per_person"], 3_200_000.0)
        self.assertEqual(metrics["cost_per_day"], 1_600_000.0)
        self.assertEqual(metrics["cost_per_person_per_day"], 800_000.0)

    def test_compare_budget_attempts(self) -> None:
        """Kiểm tra tính toán mức tiết kiệm giữa lần kiểm toán đầu và cuối."""
        self.assertIsNone(compare_budget_attempts([{"total_cost": 7_000_000, "currency": "VND"}]))

        history = [
            {"total_cost": 12_000_000, "currency": "VND"},
            {"total_cost": 8_000_000, "currency": "VND"},
            {"total_cost": 6_000_000, "currency": "VND"},
        ]
        summary = compare_budget_attempts(history)
        self.assertIsNotNone(summary)
        self.assertEqual(summary["saved_amount"], 6_000_000.0)
        self.assertEqual(summary["reduction_percent"], 50.0)
        self.assertEqual(summary["audit_rounds"], 3)


if __name__ == "__main__":
    unittest.main()
