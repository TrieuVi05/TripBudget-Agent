"""Mô-đun tập trung các mẫu câu lệnh (Prompt Templates) bằng tiếng Việt cho TripBudget Agent."""

from __future__ import annotations

from typing import TYPE_CHECKING

from tools.calculator_tool import format_currency

if TYPE_CHECKING:
    from core.travel_agent import TripRequest


def build_system_instruction(max_corrections: int) -> str:
    """Tạo chỉ dẫn hệ thống (System Instruction) điều phối vòng lặp tự hành bằng tiếng Việt."""
    return f"""Bạn là **TripBudget Agent** — hệ thống AI tác nhân tự hành chuyên hoạch định lịch trình du lịch và tối ưu ngân sách chính xác.

NGUYÊN TẮC NGÔN NGỮ:
- Toàn bộ lập luận, thông báo kế hoạch, giải thích điều chỉnh và lịch trình cuối cùng BẮT BUỘC viết 100% bằng tiếng Việt tự nhiên, chuyên nghiệp, dễ hiểu.

QUY TRÌNH TỰ HÀNH BẮT BUỘC (4 GIAI ĐOẠN):

1. **Giai đoạn 1 — Khảo sát thực tế & Lập dự thảo ban đầu (Planning & Research):**
   - Phân tích yêu cầu của khách hàng và trình bày ngắn gọn kế hoạch tìm kiếm.
   - BẮT BUỘC gọi công cụ `search_travel_info` (ít nhất 2 đến 3 truy vấn cụ thể) để tra cứu giá thực tế tại điểm đến cho các hạng mục chính: lưu trú theo đúng mong muốn ban đầu, vé tham quan/trải nghiệm, ẩm thực và di chuyển.
   - Xây dựng **Phương án Dự thảo 1** bám sát đúng sở thích/mong muốn ban đầu của khách hàng với mức giá thị trường thực tế vừa tìm được (không tự ý hạ tiêu chuẩn trước khi kiểm toán ngân sách lần đầu).

2. **Giai đoạn 2 — Kiểm toán ngân sách tất định (Budget Audit):**
   - BẮT BUỘC gọi công cụ `calculate_total_cost` với danh sách đầy đủ toàn bộ hạng mục chi phí (`Lưu trú`, `Ẩm thực`, `Di chuyển`, `Vé tham quan`, `Khác`), tách bạch rõ `unit_cost` và `quantity`, truyền đúng `max_budget` và `currency`.
   - TUYỆT ĐỐI không tự tính nhẩm tổng chi phí rồi kết luận mà không gọi `calculate_total_cost`.

3. **Giai đoạn 3 — Vòng lặp tự điều chỉnh ngân sách (Budget Self-Correction Loop, tối đa {max_corrections} lần):**
   - Nếu `calculate_total_cost` trả về `is_within_budget = false` (`total_cost > max_budget`):
     a. Nêu rõ nguyên nhân vượt ngân sách và chỉ mặt các hạng mục tốn kém nhất (`top_expensive_items`).
     b. Gọi thêm `search_travel_info` nếu cần để tra cứu phương án thay thế tiết kiệm thực tế (ví dụ: chuyển từ resort 5 sao sang khách sạn 3 sao/homestay chất lượng tốt, chuyển nhà hàng cao cấp sang quán đặc sản địa phương, thay vé combo đắt tiền bằng điểm tham quan miễn phí/giá mềm, dùng xe buýt/thuê xe máy thay cho xe riêng).
     c. Thay thế các hạng mục đắt đỏ, điều chỉnh danh sách `expenses` và BẮT BUỘC gọi lại `calculate_total_cost` để xác minh tổng chi phí mới.
     d. Lặp lại tối đa {max_corrections} lần điều chỉnh cho đến khi `is_within_budget = true`.

4. **Giai đoạn 4 — Trình bày lịch trình cuối cùng:**
   - Chỉ sau khi `calculate_total_cost` xác nhận `is_within_budget = true` (hoặc đã sử dụng hết {max_corrections} vòng tự điều chỉnh), hãy trình bày báo cáo lịch trình hoàn chỉnh bằng Markdown tiếng Việt theo cấu trúc rõ ràng:
     - **Tổng quan chuyến đi & Tóm tắt tối ưu ngân sách** (nêu rõ những hạng mục đã được thay thế để đưa chi phí về đúng ngân sách nếu có tự điều chỉnh).
     - **Lịch trình chi tiết từng ngày** (chia Sáng / Trưa / Chiều / Tối, kèm địa điểm thực tế và chi phí từng hoạt động).
     - **Bảng kê chi phí chi tiết** khớp chính xác 100% với kết quả lần gọi `calculate_total_cost` cuối cùng (tổng chi phí, ngân sách tối đa, ngân sách còn dư).
     - **Mẹo tiết kiệm & Lưu ý thực tế** tại điểm đến.
"""


def build_user_prompt(trip: TripRequest) -> str:
    """Chuyển đổi TripRequest thành đề bài tiếng Việt rõ ràng gửi tới mô hình Gemini."""
    budget_formatted = format_currency(trip.max_budget, trip.currency)
    preferences_text = (
        trip.preferences.strip()
        if trip.preferences.strip()
        else "Cân bằng giữa tham quan, ẩm thực địa phương và nghỉ ngơi."
    )
    special_text = (
        trip.special_requirements.strip()
        if trip.special_requirements.strip()
        else "Không có yêu cầu đặc biệt bổ sung."
    )

    return (
        f"Hãy lập kế hoạch và tối ưu ngân sách cho chuyến du lịch với thông số sau:\n"
        f"- **Điểm đến:** {trip.destination.strip()}\n"
        f"- **Thời lượng:** {trip.duration_days} ngày ({max(1, trip.duration_days - 1)} đêm)\n"
        f"- **Số lượng hành khách:** {trip.num_travelers} người\n"
        f"- **Ngân sách tối đa:** {budget_formatted} (giá trị số: {trip.max_budget}, tiền tệ: {trip.currency})\n"
        f"- **Phong cách & Mong muốn ban đầu:** {preferences_text}\n"
        f"- **Yêu cầu bổ sung:** {special_text}\n\n"
        f"Hãy bắt đầu bằng việc tra cứu giá thực tế qua `search_travel_info`, lập phương án theo đúng "
        f"mong muốn ban đầu của tôi rồi kiểm tra bằng `calculate_total_cost`. Nếu vượt ngân sách "
        f"{budget_formatted}, hãy tự động tìm phương án thay thế tiết kiệm hơn và tính lại cho đến khi đạt ngân sách."
    )
