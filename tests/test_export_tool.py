"""Kiểm thử đơn vị cho công cụ xuất báo cáo tools/export_tool.py."""

from __future__ import annotations

import json
import unittest

from tools.export_tool import export_budget_csv, export_report_json


class TestExportTool(unittest.TestCase):
    """Kiểm tra xuất bảng kê CSV tiếng Việt (UTF-8 BOM) và báo cáo JSON."""

    def test_export_budget_csv_utf8_bom(self) -> None:
        """Đảm bảo tệp CSV có BOM UTF-8 và đầy đủ cột tiếng Việt."""
        items = [
            {
                "name": "Khách sạn 3 sao Dương Đông",
                "category": "Lưu trú",
                "unit_cost": 750_000.0,
                "quantity": 3.0,
                "subtotal": 2_250_000.0,
                "day": 1,
                "note": "Gần chợ đêm",
            }
        ]
        raw_bytes = export_budget_csv(items, currency="VND", include_utf8_bom=True)
        self.assertTrue(raw_bytes.startswith(b"\xef\xbb\xbf"))
        decoded = raw_bytes.decode("utf-8-sig")
        self.assertIn("Hạng mục", decoded)
        self.assertIn("Khách sạn 3 sao Dương Đông", decoded)
        self.assertIn("2250000.0", decoded)

    def test_export_report_json(self) -> None:
        """Đảm bảo xuất báo cáo JSON giữ nguyên tiếng Việt không escape ASCII."""
        raw_bytes = export_report_json(
            trip_info={"destination": "Phú Quốc, Việt Nam", "duration_days": 4},
            final_budget_summary={"total_cost": 6_500_000.0, "is_within_budget": True},
            budget_history=[{"attempt": 1, "total_cost": 12_000_000.0}],
            final_itinerary="## Lịch trình Phú Quốc",
            correction_attempts=1,
            total_steps=4,
        )
        text = raw_bytes.decode("utf-8")
        self.assertIn("Phú Quốc", text)
        parsed = json.loads(text)
        self.assertTrue(parsed["metrics"]["within_budget"])
        self.assertEqual(parsed["metrics"]["correction_attempts"], 1)


if __name__ == "__main__":
    unittest.main()
