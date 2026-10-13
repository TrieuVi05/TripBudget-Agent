"""Kiểm thử đơn vị cho công cụ tìm kiếm web tools/search_tool.py."""

from __future__ import annotations

import unittest
from unittest.mock import MagicMock, patch

from tools.search_tool import (
    clear_search_cache,
    normalize_search_query,
    search_travel_info,
)


class TestSearchTool(unittest.TestCase):
    """Kiểm tra hành vi tìm kiếm và xử lý ngoại lệ của search_travel_info."""

    def setUp(self) -> None:
        """Xóa bộ nhớ đệm tìm kiếm trước mỗi ca kiểm thử."""
        clear_search_cache()

    def test_empty_query_returns_error(self) -> None:
        """Đảm bảo truy vấn rỗng trả về trạng thái lỗi thay vì ném ngoại lệ."""
        result = search_travel_info("   ")
        self.assertEqual(result["status"], "error")
        self.assertEqual(result["result_count"], 0)

    def test_successful_duckduckgo_query(self) -> None:
        """Mô phỏng truy vấn DuckDuckGo thành công và chuẩn hóa dữ liệu trả về."""
        mock_ddgs = MagicMock()
        mock_ddgs.__enter__.return_value = mock_ddgs
        mock_ddgs.text.return_value = [
            {
                "title": "Giá vé cáp treo Hòn Thơm Phú Quốc",
                "body": "Giá vé khứ hồi người lớn khoảng 650.000 VNĐ.",
                "href": "https://example.com/hon-thom",
            }
        ]
        mock_cls = MagicMock(return_value=mock_ddgs)

        with patch("tools.search_tool._load_ddgs_class", return_value=mock_cls):
            result = search_travel_info("giá vé cáp treo Hòn Thơm Phú Quốc", max_results=3)

        self.assertEqual(result["status"], "success")
        self.assertEqual(result["result_count"], 1)
        self.assertEqual(result["results"][0]["url"], "https://example.com/hon-thom")

    def test_network_error_handled_gracefully(self) -> None:
        """Đảm bảo lỗi mạng từ DuckDuckGo không làm sập phiên chạy của Agent."""
        mock_ddgs = MagicMock()
        mock_ddgs.__enter__.side_effect = RuntimeError("Timeout")
        mock_cls = MagicMock(return_value=mock_ddgs)

        with patch("tools.search_tool._load_ddgs_class", return_value=mock_cls):
            result = search_travel_info("khách sạn 3 sao Phú Quốc")

        self.assertEqual(result["status"], "error")
        self.assertEqual(result["results"], [])

    def test_query_normalization_and_cache_hit(self) -> None:
        """Đảm bảo chuẩn hóa truy vấn và tận dụng bộ nhớ đệm tránh gọi lặp mạng."""
        self.assertEqual(normalize_search_query("  Phú   Quốc   giá vé  "), "Phú Quốc giá vé")

        mock_ddgs = MagicMock()
        mock_ddgs.__enter__.return_value = mock_ddgs
        mock_ddgs.text.return_value = [
            {"title": "Khách sạn 3 sao Phú Quốc", "body": "700.000 VNĐ/đêm", "href": "https://example.com"}
        ]
        mock_cls = MagicMock(return_value=mock_ddgs)

        with patch("tools.search_tool._load_ddgs_class", return_value=mock_cls):
            first = search_travel_info("  khách sạn   3 sao Phú Quốc ", max_results=3)
            second = search_travel_info("Khách sạn 3 sao Phú Quốc", max_results=3)

        self.assertFalse(first["cached"])
        self.assertTrue(second["cached"])
        self.assertEqual(mock_cls.call_count, 1)


if __name__ == "__main__":
    unittest.main()
