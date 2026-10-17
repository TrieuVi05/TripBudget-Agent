# Nhật ký Thay đổi (Changelog) — TripBudget Agent

Mọi thay đổi đáng chú ý của dự án **TripBudget Agent** đều được ghi nhận tại đây theo quy ước [Conventional Commits](https://www.conventionalcommits.org/).

## [1.1.0] - 2026-12-13

### Tính năng mới (Added)
- Nâng cấp mô hình mặc định lên `gemini-3.5-flash` và bổ sung bộ chọn mô hình Gemini (`gemini-3.5-flash`, `gemini-3.5-flash-lite`, `gemini-3.8-flash`) trực tiếp trên thanh bên.
- Bổ sung bộ 4 kịch bản mẫu đa điểm đến (`DEMO_SCENARIOS`): Phú Quốc 4N3Đ, Đà Lạt 3N2Đ, Đà Nẵng - Hội An 4N3Đ và Tokyo 5N4Đ (USD).
- Bổ sung bộ nhớ đệm ngắn hạn (TTL 300 giây) và chuẩn hóa truy vấn cho `search_travel_info` nhằm hạn chế lỗi giới hạn tốc độ từ DuckDuckGo.
- Bổ sung công cụ tính mức tiết kiệm giữa các vòng kiểm toán (`compare_budget_attempts`) và chi phí bình quân theo người/ngày (`compute_cost_metrics`).
- Bổ sung mô-đun xuất báo cáo `tools/export_tool.py` hỗ trợ tải bảng kê chi phí `.csv` (UTF-8 BOM cho Excel) và báo cáo kỹ thuật `.json`.
- Bổ sung bộ lọc sự kiện trực tiếp trong khung **Nhật ký Tư duy & Thực thi Công cụ của Agent**.
- Bổ sung theo dõi thời gian thực thi (`elapsed_seconds`) và nút xóa kết quả phiên chạy hiện tại.
- Bổ sung quy trình CI tự động bằng GitHub Actions (`.github/workflows/ci.yml`) trên Python 3.10–3.12 và tệp cấu hình `pyproject.toml`.

### Tái cấu trúc (Refactored)
- Tách biệt mẫu câu lệnh tiếng Việt sang `core/prompts.py` và lược đồ công cụ Gemini sang `core/tool_schemas.py`.

### Kiểm thử (Testing)
- Mở rộng bộ kiểm thử đơn vị và tích hợp lên 7 tệp kiểm thử bao phủ đầy đủ `config`, `tools`, `core` và `ui`.

## [1.0.0] - 2026-12-13

### Phát hành ban đầu
- Khởi tạo kiến trúc mô-đun chuẩn sản xuất (`config/`, `tools/`, `core/`, `ui/`, `app.py`).
- Tích hợp Google GenAI SDK (`gemini-2.5-flash`) với Native Function Calling và vòng lặp tự điều chỉnh ngân sách tối đa 3 vòng.
- Xây dựng giao diện Streamlit bản địa hóa 100% tiếng Việt kèm tài liệu triển khai [DEPLOYMENT_GUIDE.md](DEPLOYMENT_GUIDE.md).
