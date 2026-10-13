"""Kiểm thử tích hợp cho vòng lặp tự điều chỉnh ngân sách trong core/travel_agent.py."""

from __future__ import annotations

import unittest
from unittest.mock import MagicMock, patch

from google.genai import types

from config.settings import DEFAULT_DEMO_SCENARIO, AppSettings
from core.travel_agent import TravelBudgetAgent, TripRequest


def _mock_gemini_response(parts: list[types.Part]) -> types.GenerateContentResponse:
    """Tạo phản hồi GenerateContentResponse giả lập chuẩn Google GenAI SDK."""
    return types.GenerateContentResponse(
        candidates=[
            types.Candidate(
                content=types.Content(role="model", parts=parts)
            )
        ]
    )


class TestTravelBudgetAgent(unittest.TestCase):
    """Kiểm chứng vòng lặp Lập kế hoạch -> Thực thi công cụ -> Tự điều chỉnh ngân sách."""

    def test_self_correction_converges_within_budget(self) -> None:
        """Xác minh Agent phát hiện vượt ngân sách, tự điều chỉnh 2 lần và hội tụ dưới mức tối đa."""
        trip = TripRequest(**DEFAULT_DEMO_SCENARIO)
        settings = AppSettings(gemini_api_key="AIzaMockKey", max_budget_correction_attempts=3)

        responses = [
            _mock_gemini_response([
                types.Part.from_text(text="Bắt đầu tra cứu giá thực tế tại Phú Quốc."),
                types.Part(
                    function_call=types.FunctionCall(
                        name="search_travel_info",
                        args={"query": "giá resort 5 sao Phú Quốc", "max_results": 3},
                    )
                ),
            ]),
            _mock_gemini_response([
                types.Part(
                    function_call=types.FunctionCall(
                        name="calculate_total_cost",
                        args={
                            "max_budget": 7_000_000,
                            "currency": "VND",
                            "expenses": [
                                {"name": "Resort 5 sao", "category": "Lưu trú", "unit_cost": 3_000_000, "quantity": 3},
                                {"name": "Combo vé vui chơi", "category": "Vé tham quan", "unit_cost": 1_500_000, "quantity": 2},
                            ],
                        },
                    )
                )
            ]),
            _mock_gemini_response([
                types.Part(
                    function_call=types.FunctionCall(
                        name="calculate_total_cost",
                        args={
                            "max_budget": 7_000_000,
                            "currency": "VND",
                            "expenses": [
                                {"name": "Khách sạn 4 sao", "category": "Lưu trú", "unit_cost": 1_800_000, "quantity": 3},
                                {"name": "Ẩm thực & vé", "category": "Ẩm thực", "unit_cost": 2_200_000, "quantity": 1},
                            ],
                        },
                    )
                )
            ]),
            _mock_gemini_response([
                types.Part(
                    function_call=types.FunctionCall(
                        name="calculate_total_cost",
                        args={
                            "max_budget": 7_000_000,
                            "currency": "VND",
                            "expenses": [
                                {"name": "Khách sạn 3 sao gần biển", "category": "Lưu trú", "unit_cost": 800_000, "quantity": 3},
                                {"name": "Cáp treo Hòn Thơm", "category": "Vé tham quan", "unit_cost": 650_000, "quantity": 2},
                                {"name": "Ẩm thực địa phương", "category": "Ẩm thực", "unit_cost": 2_000_000, "quantity": 1},
                                {"name": "Thuê xe máy", "category": "Di chuyển", "unit_cost": 200_000, "quantity": 4},
                            ],
                        },
                    )
                )
            ]),
            _mock_gemini_response([
                types.Part.from_text(text="## Lịch trình Phú Quốc 4 Ngày 3 Đêm\nTổng chi phí: 6.500.000 VNĐ."),
            ]),
        ]

        mock_client = MagicMock()
        mock_client.models.generate_content.side_effect = responses
        fake_search = {
            "status": "success",
            "query": "giá resort 5 sao Phú Quốc",
            "result_count": 1,
            "results": [{"title": "Resort Phú Quốc", "snippet": "3 triệu/đêm", "url": "https://example.com"}],
            "message": "Đã tìm thấy 1 kết quả.",
        }

        with patch("core.travel_agent.genai.Client", return_value=mock_client), patch(
            "core.travel_agent.search_travel_info", return_value=fake_search
        ):
            agent = TravelBudgetAgent(settings=settings)
            result = agent.run(trip=trip)

        self.assertTrue(result.success)
        self.assertTrue(result.within_budget)
        self.assertEqual(result.correction_attempts, 2)
        self.assertEqual(len(result.budget_history), 3)
        self.assertEqual(result.final_budget_summary["total_cost"], 6_500_000.0)

    def test_self_correction_respects_max_three_rounds(self) -> None:
        """Xác minh Agent dừng đúng giới hạn tối đa 3 vòng tự điều chỉnh."""
        trip = TripRequest(**DEFAULT_DEMO_SCENARIO)
        settings = AppSettings(gemini_api_key="AIzaMockKey", max_budget_correction_attempts=3)

        def _overrun_call(amount: float) -> types.GenerateContentResponse:
            return _mock_gemini_response([
                types.Part(
                    function_call=types.FunctionCall(
                        name="calculate_total_cost",
                        args={
                            "max_budget": 7_000_000,
                            "currency": "VND",
                            "expenses": [{"name": "Gói chi phí", "category": "Khác", "unit_cost": amount, "quantity": 1}],
                        },
                    )
                )
            ])

        mock_client = MagicMock()
        mock_client.models.generate_content.side_effect = [
            _overrun_call(12_000_000),
            _overrun_call(10_000_000),
            _overrun_call(8_500_000),
            _overrun_call(7_400_000),
            _mock_gemini_response([types.Part.from_text(text="Phương án tối ưu nhất hiện tại: 7.400.000 VNĐ.")]),
        ]

        with patch("core.travel_agent.genai.Client", return_value=mock_client):
            agent = TravelBudgetAgent(settings=settings)
            result = agent.run(trip=trip)

        self.assertTrue(result.success)
        self.assertFalse(result.within_budget)
        self.assertEqual(result.correction_attempts, 3)
        self.assertEqual(len(result.budget_history), 4)
        self.assertGreaterEqual(result.elapsed_seconds, 0.0)
        self.assertIsNotNone(result.savings_summary)
        self.assertEqual(result.savings_summary["saved_amount"], 4_600_000.0)

    def test_guardrail_enforces_calculator_before_finalizing(self) -> None:
        """Đảm bảo Agent bị nhắc gọi calculate_total_cost nếu cố kết thúc mà chưa kiểm toán."""
        trip = TripRequest(**DEFAULT_DEMO_SCENARIO)
        settings = AppSettings(gemini_api_key="AIzaMockKey", max_budget_correction_attempts=3)

        mock_client = MagicMock()
        mock_client.models.generate_content.side_effect = [
            # Mô hình thử trả lời luôn không gọi công cụ tính toán
            _mock_gemini_response([types.Part.from_text(text="Đây là lịch trình ước tính nhẩm.")]),
            # Sau khi bị nhắc nhở, mô hình gọi calculate_total_cost hợp lệ
            _mock_gemini_response([
                types.Part(
                    function_call=types.FunctionCall(
                        name="calculate_total_cost",
                        args={
                            "max_budget": 7_000_000,
                            "currency": "VND",
                            "expenses": [
                                {"name": "Khách sạn 3 sao", "category": "Lưu trú", "unit_cost": 700_000, "quantity": 3},
                                {"name": "Ăn uống & di chuyển", "category": "Ẩm thực", "unit_cost": 3_500_000, "quantity": 1},
                            ],
                        },
                    )
                )
            ]),
            # Cuối cùng xuất lịch trình chính thức
            _mock_gemini_response([types.Part.from_text(text="## Lịch trình đã kiểm toán 5.600.000 VNĐ")]),
        ]

        with patch("core.travel_agent.genai.Client", return_value=mock_client):
            agent = TravelBudgetAgent(settings=settings)
            result = agent.run(trip=trip)

        self.assertTrue(result.success)
        self.assertTrue(result.within_budget)
        self.assertEqual(len(result.budget_history), 1)
        self.assertIn("5.600.000", result.final_itinerary)


if __name__ == "__main__":
    unittest.main()
