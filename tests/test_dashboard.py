"""Kiểm thử đơn vị cho các thành phần giao diện Streamlit (ui/dashboard.py)."""

from __future__ import annotations

import importlib
import sys
import types as pytypes
import unittest
from unittest.mock import MagicMock, patch

from config.settings import DEFAULT_DEMO_SCENARIO
from core.travel_agent import AgentLogEntry, AgentRunResult, TripRequest


def _build_mock_streamlit() -> pytypes.ModuleType:
    """Tạo mô-đun streamlit giả lập để kiểm thử logic UI không cần trình duyệt."""
    fake_st = pytypes.ModuleType("streamlit")

    def _columns(spec):
        count = spec if isinstance(spec, int) else len(spec)
        return [MagicMock() for _ in range(count)]

    for attr in [
        "markdown",
        "sidebar",
        "header",
        "success",
        "warning",
        "text_input",
        "subheader",
        "info",
        "slider",
        "caption",
        "button",
        "rerun",
        "container",
        "form",
        "number_input",
        "selectbox",
        "text_area",
        "form_submit_button",
        "metric",
        "write",
        "dataframe",
        "bar_chart",
        "expander",
        "error",
        "code",
        "divider",
        "download_button",
        "set_page_config",
        "status",
    ]:
        setattr(fake_st, attr, MagicMock())

    fake_st.columns = MagicMock(side_effect=_columns)
    fake_st.selectbox = MagicMock(return_value="Tất cả sự kiện")
    fake_st.session_state = {}
    return fake_st


class TestDashboardUI(unittest.TestCase):
    """Kiểm tra hiển thị bảng tổng quan ngân sách, nhật ký và nút xuất tệp."""

    def test_render_budget_overview_and_exports(self) -> None:
        """Đảm bảo các hàm render chính chạy sạch và kích hoạt đủ nút tải tệp."""
        fake_st = _build_mock_streamlit()
        with patch.dict(sys.modules, {"streamlit": fake_st}):
            import ui.dashboard as dashboard

            importlib.reload(dashboard)

            trip = TripRequest(**DEFAULT_DEMO_SCENARIO)
            result = AgentRunResult(
                success=True,
                final_itinerary="## Lịch trình Phú Quốc tối ưu",
                logs=[
                    AgentLogEntry(
                        step=1,
                        timestamp="10:00:00",
                        event_type="budget_ok",
                        title="Đạt ngân sách",
                        detail="Tổng chi phí hợp lệ.",
                    )
                ],
                budget_history=[
                    {
                        "attempt": 1,
                        "total_cost": 12_000_000.0,
                        "max_budget": 7_000_000.0,
                        "remaining_budget": -5_000_000.0,
                        "overrun_amount": 5_000_000.0,
                        "is_within_budget": False,
                        "budget_utilization_percent": 171.43,
                        "currency": "VND",
                    },
                    {
                        "attempt": 2,
                        "total_cost": 6_500_000.0,
                        "max_budget": 7_000_000.0,
                        "remaining_budget": 500_000.0,
                        "overrun_amount": 0.0,
                        "is_within_budget": True,
                        "budget_utilization_percent": 92.86,
                        "currency": "VND",
                    },
                ],
                final_budget_summary={
                    "currency": "VND",
                    "total_cost": 6_500_000.0,
                    "max_budget": 7_000_000.0,
                    "remaining_budget": 500_000.0,
                    "overrun_amount": 0.0,
                    "is_within_budget": True,
                    "budget_utilization_percent": 92.86,
                    "category_breakdown": {"Lưu trú": 2_400_000.0, "Ẩm thực": 4_100_000.0},
                    "itemized_details": [
                        {
                            "name": "Khách sạn 3 sao",
                            "category": "Lưu trú",
                            "unit_cost": 800_000.0,
                            "quantity": 3,
                            "subtotal": 2_400_000.0,
                        }
                    ],
                },
                correction_attempts=1,
                total_steps=4,
                within_budget=True,
                elapsed_seconds=3.45,
                savings_summary={
                    "currency": "VND",
                    "initial_cost": 12_000_000.0,
                    "final_cost": 6_500_000.0,
                    "saved_amount": 5_500_000.0,
                    "reduction_percent": 45.83,
                    "audit_rounds": 2,
                },
            )

            dashboard.render_budget_overview(result, trip=trip)
            dashboard.render_agent_logs(result.logs, expanded=True)
            dashboard.render_final_itinerary(result, trip=trip)

            # Đảm bảo xuất đủ 3 nút tải: Markdown, CSV và JSON
            self.assertEqual(fake_st.download_button.call_count, 3)
            self.assertTrue(fake_st.success.called)


if __name__ == "__main__":
    unittest.main()
