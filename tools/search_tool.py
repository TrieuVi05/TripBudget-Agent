"""Công cụ tìm kiếm thông tin du lịch trực tuyến bằng DuckDuckGo.

Đóng gói thư viện duckduckgo-search để tra cứu dữ liệu thực tế về điểm tham quan,
giá vé, chi phí ăn uống và giá lưu trú tại điểm đến.
"""

from __future__ import annotations

from typing import Any, Dict, List

from config.settings import MAX_SEARCH_RESULTS, SEARCH_TIMEOUT_SECONDS


def _load_ddgs_class() -> Any:
    """Tải lớp DDGS từ duckduckgo_search (hỗ trợ dự phòng gói ddgs mới)."""
    try:
        from duckduckgo_search import DDGS  # type: ignore

        return DDGS
    except ImportError:
        try:
            from ddgs import DDGS  # type: ignore

            return DDGS
        except ImportError as exc:
            raise ImportError(
                "Chưa cài đặt thư viện 'duckduckgo-search'. "
                "Vui lòng chạy lệnh: pip install duckduckgo-search"
            ) from exc


def search_travel_info(
    query: str,
    max_results: int = MAX_SEARCH_RESULTS,
    region: str = "vn-vi",
) -> Dict[str, Any]:
    """Tìm kiếm thông tin thực tế về điểm đến, giá vé, ăn uống và khách sạn.

    Args:
        query: Chuỗi truy vấn tìm kiếm (nên cụ thể về địa điểm, hạng mục và giá).
        max_results: Số lượng kết quả tối đa cần trả về (từ 1 đến 10).
        region: Mã khu vực tìm kiếm ưu tiên của DuckDuckGo (mặc định 'vn-vi').

    Returns:
        Từ điển chuẩn hóa chứa trạng thái thực thi, danh sách kết quả tìm kiếm
        và bản tóm tắt ngắn gọn để Agent sử dụng trong quá trình lập kế hoạch.
    """
    cleaned_query = (query or "").strip()
    if not cleaned_query:
        return {
            "status": "error",
            "query": "",
            "result_count": 0,
            "results": [],
            "message": "Truy vấn tìm kiếm không được để trống.",
        }

    bounded_results = max(1, min(int(max_results or MAX_SEARCH_RESULTS), 10))

    try:
        ddgs_cls = _load_ddgs_class()
    except ImportError as exc:
        return {
            "status": "error",
            "query": cleaned_query,
            "result_count": 0,
            "results": [],
            "message": str(exc),
        }

    try:
        raw_results: List[Dict[str, Any]] = []
        # Sử dụng context manager để giải phóng phiên kết nối sau khi tra cứu
        with ddgs_cls(timeout=SEARCH_TIMEOUT_SECONDS) as ddgs:
            text_results = ddgs.text(
                cleaned_query,
                region=region,
                safesearch="moderate",
                max_results=bounded_results,
            )
            if text_results:
                raw_results = list(text_results)

        formatted_results: List[Dict[str, str]] = []
        for item in raw_results:
            formatted_results.append(
                {
                    "title": str(item.get("title", "")).strip(),
                    "snippet": str(item.get("body", item.get("snippet", ""))).strip(),
                    "url": str(item.get("href", item.get("url", ""))).strip(),
                }
            )

        if not formatted_results:
            return {
                "status": "empty",
                "query": cleaned_query,
                "result_count": 0,
                "results": [],
                "message": (
                    f"Không tìm thấy kết quả trực tiếp cho truy vấn '{cleaned_query}'. "
                    "Hãy thử từ khóa ngắn gọn hơn hoặc sử dụng mức giá thị trường tham khảo hợp lý."
                ),
            }

        return {
            "status": "success",
            "query": cleaned_query,
            "result_count": len(formatted_results),
            "results": formatted_results,
            "message": (
                f"Đã tìm thấy {len(formatted_results)} kết quả thực tế cho truy vấn '{cleaned_query}'."
            ),
        }
    except Exception as exc:
        # Không làm gián đoạn vòng lặp Agent nếu gặp giới hạn tốc độ hoặc lỗi mạng tạm thời
        return {
            "status": "error",
            "query": cleaned_query,
            "result_count": 0,
            "results": [],
            "message": (
                f"Không thể hoàn tất tìm kiếm DuckDuckGo cho '{cleaned_query}' do lỗi kết nối "
                f"hoặc giới hạn truy vấn ({type(exc).__name__}: {exc}). "
                "Agent có thể thử lại với truy vấn khác hoặc ước tính theo mặt bằng giá thực tế."
            ),
        }
