# TripBudget Agent — Trợ lý AI Tối ưu Du lịch & Ngân sách Tự hành

**TripBudget Agent** là ứng dụng Agentic AI kiến trúc mô-đun sử dụng **Google Gemini (`gemini-2.5-flash`)** kết hợp **DuckDuckGo Search**, bộ tính toán tất định bằng **Python (`Decimal`)** và giao diện **Streamlit** hoàn toàn bằng tiếng Việt.

## Tính năng nổi bật

- **Tra cứu giá thực tế trực tuyến:** Tự động tìm kiếm giá phòng, vé tham quan, ẩm thực và di chuyển qua `duckduckgo-search`.
- **Kiểm toán ngân sách tất định:** Công cụ `calculate_total_cost` tính chính xác tổng chi phí, số tiền còn dư hoặc vượt ngân sách và phân bổ theo hạng mục.
- **Vòng lặp tự điều chỉnh ngân sách (tối đa 3 lần):** Khi phát hiện `total_cost > max_budget`, Agent tự thay thế các khoản đắt đỏ bằng lựa chọn tiết kiệm và tính toán lại cho đến khi đạt mục tiêu.
- **Minh bạch hoàn toàn:** Giao diện hiển thị trực tiếp tiến trình, biểu đồ so sánh ngân sách qua từng vòng và mục mở rộng **Nhật ký Tư duy & Thực thi Công cụ của Agent**.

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

Xem chi tiết kiến trúc mô-đun, sơ đồ vòng lặp tự điều chỉnh, đặc tả công cụ và kịch bản kiểm chứng tại [DEPLOYMENT_GUIDE.md](DEPLOYMENT_GUIDE.md).
