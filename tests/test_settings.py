"""Kiểm thử đơn vị cho mô-đun cấu hình config/settings.py."""

from __future__ import annotations

import unittest

from config.settings import (
    DEFAULT_DEMO_SCENARIO,
    DEFAULT_GEMINI_MODEL,
    MAX_BUDGET_CORRECTION_ATTEMPTS,
    AppSettings,
    load_settings,
)


class TestSettingsModule(unittest.TestCase):
    """Kiểm tra tải cấu hình, hằng số mặc định và xác thực khóa API."""

    def test_default_constants(self) -> None:
        """Đảm bảo hằng số mô hình Gemini và giới hạn tự điều chỉnh đúng thiết kế."""
        self.assertEqual(DEFAULT_GEMINI_MODEL, "gemini-2.5-flash")
        self.assertEqual(MAX_BUDGET_CORRECTION_ATTEMPTS, 3)
        self.assertGreater(DEFAULT_DEMO_SCENARIO["max_budget"], 0)

    def test_api_key_override_valid(self) -> None:
        """Đảm bảo khóa API truyền đè hợp lệ vượt qua bước kiểm tra."""
        settings = load_settings(api_key_override="AIzaTestKeyForUnitTest")
        self.assertTrue(settings.is_api_key_configured())
        settings.validate()

    def test_empty_or_placeholder_api_key_raises(self) -> None:
        """Đảm bảo khóa API rỗng hoặc giá trị mẫu bị từ chối khi xác thực."""
        for invalid_key in ("", "   ", "your_gemini_api_key_here"):
            settings = AppSettings(gemini_api_key=invalid_key)
            self.assertFalse(settings.is_api_key_configured())
            with self.assertRaises(ValueError):
                settings.validate()


if __name__ == "__main__":
    unittest.main()
