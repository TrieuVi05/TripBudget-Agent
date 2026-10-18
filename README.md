## TripBudget Agent — Trợ lý AI Tối ưu Du lịch & Ngân sách Tự hành

**TripBudget Agent** là ứng dụng Agentic AI kiến trúc mô-đun sử dụng **Google Gemini (`gemini-3.5-flash-lite`)** kết hợp **DuckDuckGo Search**, bộ tính toán tất định bằng **Python (`Decimal`)** và giao diện **Streamlit** hoàn toàn bằng tiếng Việt.

## Tính năng nổi bật

- **Tra cứu giá thực tế trực tuyến kèm bộ nhớ đệm TTL:** Tự động tìm kiếm giá phòng, vé tham quan, ẩm thực và di chuyển qua `duckduckgo-search` với bộ nhớ đệm ngắn hạn giảm giới hạn tốc độ.
- **Kiểm toán ngân sách tất định:** Công cụ `calculate_total_cost` tính chính xác tổng chi phí, số tiền còn dư/vượt ngân sách, chi phí bình quân theo người/ngày và mức tiết kiệm đạt được.
- **Vòng lặp tự điều chỉnh ngân sách (tối đa 3 lần):** Khi phát hiện `total_cost > max_budget`, Agent tự thay thế các khoản đắt đỏ bằng lựa chọn tiết kiệm và tính toán lại cho đến khi đạt mục tiêu.
- **4 kịch bản mẫu đa điểm đến:** Nạp nhanh kịch bản Phú Quốc (kiểm chứng vượt ngân sách), Đà Lạt, Đà Nẵng - Hội An và Tokyo (USD) ngay từ thanh bên.
- **Minh bạch & Xuất báo cáo đa định dạng:** Hiển thị biểu đồ so sánh ngân sách qua từng vòng, bộ lọc **Nhật ký Tư duy & Thực thi Công cụ của Agent**, cùng nút tải lịch trình `.md`, bảng kê `.csv` (UTF-8 BOM cho Excel) và báo cáo `.json`.

## Khởi chạy nhanh

```powershell
# 1. Tạo và kích hoạt môi trường ảo
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2. Cài đặt thư viện
pip install -r requirements.txt

# 3. Cấu hình API Key
Copy-Item .env.example .env
# Mở tệp .env và điền GEMINI_API_KEY từ https://aistudio.google.com/apikey

# 4. Chạy ứng dụng Streamlit
streamlit run app.py
```

## Chạy kiểm thử tự động

```powershell
python -m unittest discover -s tests -v
```

## Tài liệu đầy đủ

- Kiến trúc mô-đun, sơ đồ vòng lặp tự điều chỉnh, đặc tả công cụ và kịch bản kiểm chứng: [DEPLOYMENT_GUIDE.md](DEPLOYMENT_GUIDE.md)
- Nhật ký phiên bản: [CHANGELOG.md](CHANGELOG.md)
- Quy ước đóng góp mã nguồn: [CONTRIBUTING.md](CONTRIBUTING.md)
