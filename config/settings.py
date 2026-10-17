"""Mô-đun quản lý cấu hình và biến môi trường cho TripBudget Agent.

Tải khóa API từ tệp .env bằng python-dotenv, đồng thời tập trung toàn bộ
hằng số cấu hình mô hình Gemini và giới hạn vòng lặp tự điều chỉnh ngân sách.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Optional

from dotenv import load_dotenv

# Xác định thư mục gốc của dự án để luôn tìm thấy tệp .env chính xác
PROJECT_ROOT = Path(__file__).resolve().parent.parent
ENV_FILE_PATH = PROJECT_ROOT / ".env"

# Hằng số mặc định cho mô hình Gemini và công cụ
DEFAULT_GEMINI_MODEL: str = "gemini-3.5-flash"
SUPPORTED_GEMINI_MODELS: tuple[str, ...] = (
    "gemini-3.5-flash",
    "gemini-3.5-flash-lite",
    "gemini-3.8-flash",
    "gemini-2.5-flash",
)
DEFAULT_TEMPERATURE: float = 0.4
DEFAULT_CURRENCY: str = "VND"

# Danh sách tiền tệ hỗ trợ cùng thông tin hiển thị cho giao diện
SUPPORTED_CURRENCIES: Dict[str, Dict[str, Any]] = {
    "VND": {"label": "Việt Nam Đồng (VNĐ)", "step": 500_000.0, "min_budget": 500_000.0},
    "USD": {"label": "Đô la Mỹ (USD)", "step": 50.0, "min_budget": 100.0},
}


def validate_currency(currency: str) -> str:
    """Chuẩn hóa và xác thực mã tiền tệ được hệ thống hỗ trợ."""
    normalized = (currency or DEFAULT_CURRENCY).upper().strip()
    if normalized not in SUPPORTED_CURRENCIES:
        supported_list = ", ".join(SUPPORTED_CURRENCIES.keys())
        raise ValueError(
            f"Đơn vị tiền tệ '{currency}' chưa được hỗ trợ. Vui lòng chọn: {supported_list}."
        )
    return normalized

# Hằng số giới hạn vòng lặp tác nhân và tự điều chỉnh ngân sách
MAX_BUDGET_CORRECTION_ATTEMPTS: int = 3
MAX_AGENT_STEPS: int = 15
MAX_SEARCH_RESULTS: int = 5
SEARCH_TIMEOUT_SECONDS: int = 15

# Kịch bản mẫu mặc định được thiết kế có chủ đích để kích hoạt tình huống
# vượt ngân sách ở phương án ban đầu và buộc Agent tự động tối ưu lại chi phí
DEFAULT_DEMO_SCENARIO: Dict[str, Any] = {
    "destination": "Phú Quốc, Việt Nam",
    "duration_days": 4,
    "num_travelers": 2,
    "max_budget": 7_000_000,
    "currency": "VND",
    "preferences": (
        "Nghỉ dưỡng resort 5 sao sát biển, thưởng thức hải sản cao cấp mỗi tối, "
        "trải nghiệm cáp treo Hòn Thơm, vui chơi VinWonders và Vinpearl Safari, "
        "thuê xe riêng đưa đón sân bay."
    ),
    "special_requirements": (
        "Ưu tiên lịch trình cân bằng giữa nghỉ dưỡng và tham quan. Nếu tổng chi phí "
        "vượt ngân sách tối đa, hãy chủ động thay thế các hạng mục đắt đỏ bằng lựa chọn "
        "tiết kiệm hợp lý mà vẫn đảm bảo trải nghiệm đáng nhớ."
    ),
}

# Bộ kịch bản mẫu đa điểm đến phục vụ thử nghiệm nhanh trên thanh bên giao diện
DEMO_SCENARIOS: Dict[str, Dict[str, Any]] = {
    "Phú Quốc 4N3Đ (Kiểm chứng vượt ngân sách)": DEFAULT_DEMO_SCENARIO,
    "Đà Lạt 3N2Đ (Nghỉ dưỡng & Săn mây)": {
        "destination": "Đà Lạt, Việt Nam",
        "duration_days": 3,
        "num_travelers": 2,
        "max_budget": 4_500_000,
        "currency": "VND",
        "preferences": (
            "Ở villa rừng thông view đồi sang trọng, đi cà phê săn mây Cầu Đất, "
            "ăn lẩu gà lá é, nướng ngói cao cấp và thuê xe ô tô tự lái đi ngoại ô."
        ),
        "special_requirements": (
            "Ưu tiên không gian yên tĩnh, chụp ảnh đẹp và tối ưu chi phí nếu vượt 4,5 triệu."
        ),
    },
    "Đà Nẵng - Hội An 4N3Đ (Nhóm bạn 4 người)": {
        "destination": "Đà Nẵng - Hội An, Việt Nam",
        "duration_days": 4,
        "num_travelers": 4,
        "max_budget": 10_000_000,
        "currency": "VND",
        "preferences": (
            "Khách sạn 4 sao gần biển Mỹ Khê, đi Bà Nà Hills trọn gói buffet, "
            "dạo phố cổ Hội An thả đèn hoa đăng, thưởng thức hải sản tươi sống."
        ),
        "special_requirements": (
            "Lịch trình năng động cho nhóm 4 người, cân đối ngân sách trung bình 2,5 triệu/người."
        ),
    },
    "Tokyo 5N4Đ (Quốc tế - Ngân sách USD)": {
        "destination": "Tokyo, Nhật Bản",
        "duration_days": 5,
        "num_travelers": 2,
        "max_budget": 1_200,
        "currency": "USD",
        "preferences": (
            "Khách sạn trung tâm Shinjuku, thưởng thức sushi omakase cao cấp, "
            "tham quan teamLab Planets, Tokyo Skytree và DisneySea."
        ),
        "special_requirements": (
            "Tận dụng tàu điện công cộng và tự động thay thế nhà hàng/khách sạn nếu vượt 1.200 USD."
        ),
    },
}


@dataclass(frozen=True)
class AppSettings:
    """Cấu trúc dữ liệu bất biến lưu trữ cấu hình vận hành của ứng dụng."""

    gemini_api_key: str
    gemini_model: str = DEFAULT_GEMINI_MODEL
    temperature: float = DEFAULT_TEMPERATURE
    max_budget_correction_attempts: int = MAX_BUDGET_CORRECTION_ATTEMPTS
    max_agent_steps: int = MAX_AGENT_STEPS
    max_search_results: int = MAX_SEARCH_RESULTS

    def is_api_key_configured(self) -> bool:
        """Kiểm tra khóa API Gemini đã được thiết lập hợp lệ hay chưa."""
        key = self.gemini_api_key.strip()
        return bool(key) and key != "your_gemini_api_key_here"

    def validate(self) -> None:
        """Kiểm tra tính hợp lệ của cấu hình trước khi khởi chạy Agent."""
        if not self.is_api_key_configured():
            raise ValueError(
                "Chưa cấu hình GEMINI_API_KEY hợp lệ. Vui lòng thiết lập khóa API "
                "trong tệp .env hoặc nhập trực tiếp tại thanh bên (Sidebar)."
            )
        if self.max_budget_correction_attempts < 1:
            raise ValueError("Số lần tự điều chỉnh ngân sách tối đa phải lớn hơn hoặc bằng 1.")
        if self.max_agent_steps < 3:
            raise ValueError("Số bước tối đa của Agent phải lớn hơn hoặc bằng 3.")


def _parse_int_env(var_name: str, default: int, min_value: int = 1) -> int:
    """Đọc biến môi trường kiểu số nguyên với cơ chế dự phòng an toàn."""
    raw_value = os.getenv(var_name)
    if raw_value is None or not raw_value.strip():
        return default
    try:
        parsed = int(raw_value.strip())
        return max(parsed, min_value)
    except ValueError:
        return default


def _parse_float_env(var_name: str, default: float) -> float:
    """Đọc biến môi trường kiểu số thực với cơ chế dự phòng an toàn."""
    raw_value = os.getenv(var_name)
    if raw_value is None or not raw_value.strip():
        return default
    try:
        return float(raw_value.strip())
    except ValueError:
        return default


def load_settings(api_key_override: Optional[str] = None) -> AppSettings:
    """Tải cấu hình từ tệp .env và biến môi trường hệ thống.

    Args:
        api_key_override: Khóa API tùy chọn do người dùng nhập trên giao diện
            để ghi đè tạm thời khóa trong biến môi trường.

    Returns:
        Đối tượng AppSettings đã được nạp đầy đủ thông số.
    """
    # Nạp biến môi trường từ tệp .env (không ghi đè biến đã có sẵn trong OS)
    load_dotenv(dotenv_path=ENV_FILE_PATH, override=False)

    resolved_api_key = (
        api_key_override.strip()
        if api_key_override and api_key_override.strip()
        else os.getenv("GEMINI_API_KEY", "").strip()
    )
    resolved_model = os.getenv("GEMINI_MODEL", DEFAULT_GEMINI_MODEL).strip() or DEFAULT_GEMINI_MODEL

    return AppSettings(
        gemini_api_key=resolved_api_key,
        gemini_model=resolved_model,
        temperature=_parse_float_env("GEMINI_TEMPERATURE", DEFAULT_TEMPERATURE),
        max_budget_correction_attempts=_parse_int_env(
            "MAX_BUDGET_CORRECTION_ATTEMPTS",
            MAX_BUDGET_CORRECTION_ATTEMPTS,
            min_value=1,
        ),
        max_agent_steps=_parse_int_env(
            "MAX_AGENT_STEPS",
            MAX_AGENT_STEPS,
            min_value=3,
        ),
        max_search_results=_parse_int_env(
            "MAX_SEARCH_RESULTS",
            MAX_SEARCH_RESULTS,
            min_value=1,
        ),
    )
