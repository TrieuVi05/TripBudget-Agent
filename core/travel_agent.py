"""Động cơ Agent tự hành sử dụng Google GenAI SDK với Native Function Calling.

Thực thi vòng lặp tự chủ:
Lập kế hoạch (Planning) -> Thực thi công cụ (Tool Execution) ->
Tự điều chỉnh ngân sách (Budget Self-Correction Loop tối đa 3 lần khi vượt ngân sách).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
import time
from typing import Any, Callable, Dict, List, Optional

from google import genai
from google.genai import types

from config.settings import AppSettings
from core.prompts import build_system_instruction, build_user_prompt
from core.tool_schemas import TOOL_DISPLAY_NAMES, build_tool_declarations
from tools.calculator_tool import (
    calculate_total_cost,
    compare_budget_attempts,
    format_currency,
)
from tools.search_tool import search_travel_info


@dataclass
class TripRequest:
    """Thông số đầu vào của yêu cầu lập kế hoạch du lịch từ người dùng."""

    destination: str
    duration_days: int
    num_travelers: int
    max_budget: float
    currency: str = "VND"
    preferences: str = ""
    special_requirements: str = ""

    def validate(self) -> None:
        """Kiểm tra tính hợp lệ của thông số chuyến đi."""
        if not self.destination or not self.destination.strip():
            raise ValueError("Vui lòng nhập điểm đến du lịch.")
        if self.duration_days < 1 or self.duration_days > 30:
            raise ValueError("Số ngày du lịch phải nằm trong khoảng từ 1 đến 30 ngày.")
        if self.num_travelers < 1 or self.num_travelers > 50:
            raise ValueError("Số lượng hành khách phải nằm trong khoảng từ 1 đến 50 người.")
        if self.max_budget <= 0:
            raise ValueError("Ngân sách tối đa phải lớn hơn 0.")


@dataclass
class AgentLogEntry:
    """Bản ghi một sự kiện trong tiến trình tư duy và gọi công cụ của Agent."""

    step: int
    timestamp: str
    event_type: str  # plan | thought | tool_call | tool_result | budget_alert | budget_ok | final | error
    title: str
    detail: str
    payload: Optional[Dict[str, Any]] = None


@dataclass
class AgentRunResult:
    """Kết quả tổng hợp sau khi kết thúc phiên chạy của TripBudget Agent."""

    success: bool
    final_itinerary: str
    logs: List[AgentLogEntry] = field(default_factory=list)
    budget_history: List[Dict[str, Any]] = field(default_factory=list)
    final_budget_summary: Optional[Dict[str, Any]] = None
    correction_attempts: int = 0
    total_steps: int = 0
    within_budget: bool = False
    elapsed_seconds: float = 0.0
    savings_summary: Optional[Dict[str, Any]] = None
    error_message: Optional[str] = None


def _build_function_response_part(
    name: str,
    response: Dict[str, Any],
    call_id: Optional[str] = None,
) -> types.Part:
    """Tạo Part phản hồi công cụ tương thích trên nhiều phiên bản google-genai."""
    if call_id:
        try:
            return types.Part.from_function_response(
                name=name,
                response=response,
                id=call_id,
            )
        except TypeError:
            pass
    return types.Part.from_function_response(name=name, response=response)


def _extract_visible_text(content: Optional[types.Content]) -> str:
    """Trích xuất nội dung văn bản lập luận hoặc câu trả lời từ Content của mô hình."""
    if not content or not content.parts:
        return ""
    text_chunks: List[str] = []
    for part in content.parts:
        text_val = getattr(part, "text", None)
        if text_val and not getattr(part, "thought", False):
            cleaned = text_val.strip()
            if cleaned:
                text_chunks.append(cleaned)
    return "\n\n".join(text_chunks)


def _extract_function_calls(content: Optional[types.Content]) -> List[Any]:
    """Trích xuất danh sách lệnh gọi công cụ từ lượt phản hồi của mô hình."""
    if not content or not content.parts:
        return []
    calls: List[Any] = []
    for part in content.parts:
        fn_call = getattr(part, "function_call", None)
        if fn_call is not None:
            calls.append(fn_call)
    return calls


class TravelBudgetAgent:
    """Tác nhân lập kế hoạch du lịch và tự động tối ưu ngân sách dựa trên Gemini."""

    def __init__(self, settings: AppSettings) -> None:
        """Khởi tạo Agent với đối tượng cấu hình và client Google GenAI."""
        self.settings = settings
        self.settings.validate()
        self.client = genai.Client(api_key=self.settings.gemini_api_key)
        self.tools = build_tool_declarations()

    def _create_log(
        self,
        logs: List[AgentLogEntry],
        step: int,
        event_type: str,
        title: str,
        detail: str,
        payload: Optional[Dict[str, Any]] = None,
        on_log: Optional[Callable[[AgentLogEntry], None]] = None,
    ) -> AgentLogEntry:
        """Ghi nhận một bản ghi nhật ký mới và phát sự kiện tới callback giao diện."""
        entry = AgentLogEntry(
            step=step,
            timestamp=datetime.now().strftime("%H:%M:%S"),
            event_type=event_type,
            title=title,
            detail=detail,
            payload=payload,
        )
        logs.append(entry)
        if on_log is not None:
            try:
                on_log(entry)
            except Exception:
                # Không để lỗi hiển thị giao diện làm gián đoạn động cơ Agent
                pass
        return entry

    def _execute_tool(
        self,
        tool_name: str,
        tool_args: Dict[str, Any],
        trip: TripRequest,
    ) -> Dict[str, Any]:
        """Điều phối thực thi công cụ thực tế tương ứng với tên hàm Gemini gọi."""
        if tool_name == "search_travel_info":
            query = str(tool_args.get("query", "")).strip()
            max_results = int(
                tool_args.get("max_results") or self.settings.max_search_results
            )
            return search_travel_info(query=query, max_results=max_results)

        if tool_name == "calculate_total_cost":
            expenses = tool_args.get("expenses", [])
            # Luôn ưu tiên đối chiếu với ngân sách tối đa thực tế của người dùng
            # để đảm bảo kiểm toán chặt chẽ, tránh sai lệch tham số từ mô hình
            max_budget = trip.max_budget
            currency = str(tool_args.get("currency") or trip.currency)
            return calculate_total_cost(
                expenses=expenses,
                max_budget=max_budget,
                currency=currency,
            )

        return {
            "status": "error",
            "message": f"Công cụ '{tool_name}' không tồn tại trong hệ thống.",
        }

    def run(
        self,
        trip: TripRequest,
        on_log: Optional[Callable[[AgentLogEntry], None]] = None,
    ) -> AgentRunResult:
        """Thực thi toàn bộ vòng đời tự hành của TripBudget Agent cho một chuyến đi.

        Args:
            trip: Thông số chuyến đi cần lập kế hoạch và tối ưu chi phí.
            on_log: Hàm callback tùy chọn nhận từng AgentLogEntry theo thời gian thực.

        Returns:
            AgentRunResult chứa lịch trình cuối cùng, nhật ký tư duy/công cụ và lịch sử ngân sách.
        """
        trip.validate()
        started_at = time.monotonic()

        logs: List[AgentLogEntry] = []
        budget_history: List[Dict[str, Any]] = []
        correction_attempts = 0
        pending_correction = False
        has_calculated_budget = False
        last_budget_result: Optional[Dict[str, Any]] = None
        max_corrections = self.settings.max_budget_correction_attempts

        self._create_log(
            logs=logs,
            step=0,
            event_type="plan",
            title="Khởi tạo phiên làm việc TripBudget Agent",
            detail=(
                f"Tiếp nhận yêu cầu du lịch tới {trip.destination} trong {trip.duration_days} ngày "
                f"cho {trip.num_travelers} người với ngân sách tối đa "
                f"{format_currency(trip.max_budget, trip.currency)}. "
                f"Mô hình: {self.settings.gemini_model} | Giới hạn tự điều chỉnh: {max_corrections} vòng."
            ),
            on_log=on_log,
        )

        # Khởi tạo lịch sử hội thoại theo chuẩn google-genai
        contents: List[types.Content] = [
            types.Content(
                role="user",
                parts=[types.Part.from_text(text=build_user_prompt(trip))],
            )
        ]

        generate_config = types.GenerateContentConfig(
            system_instruction=build_system_instruction(max_corrections),
            tools=self.tools,
            temperature=self.settings.temperature,
            # Tắt gọi hàm tự động của SDK để toàn quyền kiểm soát nhật ký và vòng tự điều chỉnh
            automatic_function_calling=types.AutomaticFunctionCallingConfig(
                disable=True
            ),
        )

        final_itinerary = ""
        total_steps = 0

        for step in range(1, self.settings.max_agent_steps + 1):
            total_steps = step
            try:
                response = self.client.models.generate_content(
                    model=self.settings.gemini_model,
                    contents=contents,
                    config=generate_config,
                )
            except Exception as exc:
                error_msg = (
                    f"Lỗi khi gọi Gemini API ({self.settings.gemini_model}): "
                    f"{type(exc).__name__}: {exc}"
                )
                self._create_log(
                    logs=logs,
                    step=step,
                    event_type="error",
                    title="Lỗi kết nối mô hình Gemini",
                    detail=error_msg,
                    on_log=on_log,
                )
                return AgentRunResult(
                    success=False,
                    final_itinerary="",
                    logs=logs,
                    budget_history=budget_history,
                    final_budget_summary=last_budget_result,
                    correction_attempts=correction_attempts,
                    total_steps=total_steps,
                    within_budget=bool(
                        last_budget_result and last_budget_result.get("is_within_budget")
                    ),
                    elapsed_seconds=round(time.monotonic() - started_at, 2),
                    savings_summary=compare_budget_attempts(budget_history),
                    error_message=error_msg,
                )

            if not response.candidates or response.candidates[0].content is None:
                error_msg = "Mô hình Gemini không trả về nội dung phản hồi hợp lệ."
                self._create_log(
                    logs=logs,
                    step=step,
                    event_type="error",
                    title="Phản hồi rỗng từ mô hình",
                    detail=error_msg,
                    on_log=on_log,
                )
                return AgentRunResult(
                    success=False,
                    final_itinerary="",
                    logs=logs,
                    budget_history=budget_history,
                    final_budget_summary=last_budget_result,
                    correction_attempts=correction_attempts,
                    total_steps=total_steps,
                    within_budget=bool(
                        last_budget_result and last_budget_result.get("is_within_budget")
                    ),
                    elapsed_seconds=round(time.monotonic() - started_at, 2),
                    savings_summary=compare_budget_attempts(budget_history),
                    error_message=error_msg,
                )

            model_content = response.candidates[0].content
            # Bảo toàn nguyên vẹn đối tượng Content trả về từ mô hình (bao gồm thought_signature)
            contents.append(model_content)

            visible_text = _extract_visible_text(model_content)
            function_calls = _extract_function_calls(model_content)

            if function_calls:
                if visible_text:
                    self._create_log(
                        logs=logs,
                        step=step,
                        event_type="thought",
                        title=f"Bước {step} — Suy luận & Kế hoạch của Agent",
                        detail=visible_text,
                        on_log=on_log,
                    )

                function_response_parts: List[types.Part] = []

                for fn_call in function_calls:
                    tool_name = str(fn_call.name)
                    tool_args = dict(fn_call.args) if fn_call.args else {}
                    call_id = getattr(fn_call, "id", None)
                    friendly_name = TOOL_DISPLAY_NAMES.get(tool_name, tool_name)

                    if tool_name == "search_travel_info":
                        call_summary = (
                            f"Truy vấn: \"{tool_args.get('query', '')}\" "
                            f"(tối đa {tool_args.get('max_results', self.settings.max_search_results)} kết quả)"
                        )
                    elif tool_name == "calculate_total_cost":
                        item_count = len(tool_args.get("expenses", []))
                        call_summary = (
                            f"Kiểm toán tổng chi phí cho {item_count} hạng mục so với "
                            f"ngân sách tối đa {format_currency(trip.max_budget, trip.currency)}"
                        )
                    else:
                        call_summary = f"Tham số đầu vào: {tool_args}"

                    self._create_log(
                        logs=logs,
                        step=step,
                        event_type="tool_call",
                        title=f"Gọi công cụ: {friendly_name}",
                        detail=call_summary,
                        payload={"tool_name": tool_name, "arguments": tool_args},
                        on_log=on_log,
                    )

                    # Thực thi công cụ và nhận kết quả tất định
                    tool_result = self._execute_tool(tool_name, tool_args, trip)

                    # Xử lý logic kiểm soát vòng lặp tự điều chỉnh ngân sách cho calculate_total_cost
                    if tool_name == "calculate_total_cost" and tool_result.get("status") == "success":
                        has_calculated_budget = True
                        last_budget_result = tool_result

                        attempt_index = len(budget_history) + 1
                        snapshot = {
                            "attempt": attempt_index,
                            "total_cost": tool_result["total_cost"],
                            "max_budget": tool_result["max_budget"],
                            "remaining_budget": tool_result["remaining_budget"],
                            "overrun_amount": tool_result["overrun_amount"],
                            "is_within_budget": tool_result["is_within_budget"],
                            "budget_utilization_percent": tool_result["budget_utilization_percent"],
                            "currency": tool_result["currency"],
                            "category_breakdown": tool_result["category_breakdown"],
                            "itemized_details": tool_result["itemized_details"],
                        }
                        budget_history.append(snapshot)

                        if tool_result["is_within_budget"]:
                            pending_correction = False
                            tool_result["agent_directive"] = (
                                "Ngân sách đã hợp lệ (tổng chi phí <= ngân sách tối đa). "
                                "Bạn có thể hoàn thiện và xuất lịch trình chi tiết cuối cùng "
                                "bằng tiếng Việt khớp chính xác các khoản chi phí này."
                            )
                            self._create_log(
                                logs=logs,
                                step=step,
                                event_type="budget_ok",
                                title=f"Kiểm toán lần {attempt_index} — Đạt ngân sách",
                                detail=tool_result["message"],
                                payload=tool_result,
                                on_log=on_log,
                            )
                        else:
                            if correction_attempts < max_corrections:
                                correction_attempts += 1
                                pending_correction = True
                                tool_result["self_correction_round"] = correction_attempts
                                tool_result["max_correction_rounds"] = max_corrections
                                tool_result["agent_directive"] = (
                                    f"KÍCH HOẠT VÒNG TỰ ĐIỀU CHỈNH NGÂN SÁCH ({correction_attempts}/{max_corrections}): "
                                    f"Tổng chi phí đang vượt {format_currency(tool_result['overrun_amount'], trip.currency)}. "
                                    f"Hãy rà soát các hạng mục đắt đỏ nhất trong `top_expensive_items`, "
                                    f"tìm phương án thay thế tiết kiệm hơn (có thể gọi `search_travel_info`), "
                                    f"cập nhật danh sách `expenses` và BẮT BUỘC gọi lại `calculate_total_cost`."
                                )
                                self._create_log(
                                    logs=logs,
                                    step=step,
                                    event_type="budget_alert",
                                    title=(
                                        f"Phát hiện vượt ngân sách — Tự điều chỉnh vòng "
                                        f"{correction_attempts}/{max_corrections}"
                                    ),
                                    detail=tool_result["message"],
                                    payload=tool_result,
                                    on_log=on_log,
                                )
                            else:
                                pending_correction = False
                                tool_result["self_correction_round"] = correction_attempts
                                tool_result["max_correction_rounds"] = max_corrections
                                tool_result["agent_directive"] = (
                                    f"Đã hoàn tất tối đa {max_corrections} vòng tự điều chỉnh ngân sách. "
                                    "Hãy trình bày lịch trình tối ưu nhất hiện tại bằng tiếng Việt và nêu rõ "
                                    "các gợi ý cắt giảm thêm để người dùng cân nhắc."
                                )
                                self._create_log(
                                    logs=logs,
                                    step=step,
                                    event_type="budget_alert",
                                    title=f"Đã chạm giới hạn {max_corrections} vòng tự điều chỉnh",
                                    detail=tool_result["message"],
                                    payload=tool_result,
                                    on_log=on_log,
                                )
                    else:
                        # Ghi nhật ký kết quả cho search_travel_info hoặc trường hợp lỗi công cụ
                        self._create_log(
                            logs=logs,
                            step=step,
                            event_type="tool_result",
                            title=f"Kết quả công cụ: {friendly_name}",
                            detail=str(tool_result.get("message", "Đã nhận kết quả từ công cụ.")),
                            payload=tool_result,
                            on_log=on_log,
                        )

                    function_response_parts.append(
                        _build_function_response_part(
                            name=tool_name,
                            response=tool_result,
                            call_id=call_id,
                        )
                    )

                # Gửi toàn bộ kết quả thực thi công cụ trở lại mô hình cho bước suy luận tiếp theo
                contents.append(
                    types.Content(role="user", parts=function_response_parts)
                )
                continue

            # Trường hợp mô hình không gọi công cụ mà muốn kết thúc câu trả lời:
            # Kiểm tra ràng buộc bắt buộc đã gọi calculate_total_cost chưa
            if not has_calculated_budget and step < self.settings.max_agent_steps:
                self._create_log(
                    logs=logs,
                    step=step,
                    event_type="thought",
                    title=f"Bước {step} — Nhắc nhở kiểm toán ngân sách bắt buộc",
                    detail=(
                        "Agent chưa thực hiện kiểm toán ngân sách bằng công cụ `calculate_total_cost`. "
                        "Hệ thống yêu cầu gọi công cụ tính toán trước khi xuất lịch trình cuối cùng."
                    ),
                    on_log=on_log,
                )
                contents.append(
                    types.Content(
                        role="user",
                        parts=[
                            types.Part.from_text(
                                text=(
                                    "Bạn chưa gọi công cụ `calculate_total_cost` để xác minh tổng chi phí. "
                                    "Hãy liệt kê đầy đủ từng khoản chi phí và BẮT BUỘC gọi `calculate_total_cost` "
                                    "ngay bây giờ trước khi trình bày lịch trình cuối cùng."
                                )
                            )
                        ],
                    )
                )
                continue

            # Nếu đang ở giữa vòng tự điều chỉnh ngân sách mà mô hình chưa gọi lại công cụ tính toán
            if (
                pending_correction
                and last_budget_result is not None
                and step < self.settings.max_agent_steps - 1
            ):
                overrun_text = format_currency(
                    last_budget_result.get("overrun_amount", 0), trip.currency
                )
                self._create_log(
                    logs=logs,
                    step=step,
                    event_type="budget_alert",
                    title=f"Bước {step} — Yêu cầu tiếp tục tối ưu ngân sách",
                    detail=(
                        f"Phương án gần nhất vẫn vượt ngân sách {overrun_text}. "
                        "Hệ thống yêu cầu Agent thay thế các hạng mục đắt đỏ và gọi lại `calculate_total_cost`."
                    ),
                    on_log=on_log,
                )
                contents.append(
                    types.Content(
                        role="user",
                        parts=[
                            types.Part.from_text(
                                text=(
                                    f"Tổng chi phí vẫn đang vượt ngân sách {overrun_text} và bạn vẫn còn lượt "
                                    f"tự điều chỉnh ({correction_attempts}/{max_corrections}). Hãy thay thế thêm "
                                    "các hạng mục chi phí cao bằng lựa chọn tiết kiệm hơn và BẮT BUỘC gọi lại "
                                    "`calculate_total_cost` để xác nhận tổng chi phí <= ngân sách tối đa."
                                )
                            )
                        ],
                    )
                )
                continue

            # Hoàn tất lịch trình cuối cùng
            final_itinerary = visible_text
            self._create_log(
                logs=logs,
                step=step,
                event_type="final",
                title="Hoàn tất lập kế hoạch & tối ưu ngân sách",
                detail=(
                    f"TripBudget Agent đã hoàn thành lịch trình sau {step} bước xử lý "
                    f"với {correction_attempts} lần tự điều chỉnh ngân sách."
                ),
                on_log=on_log,
            )
            break

        if not final_itinerary:
            final_itinerary = (
                "Hệ thống đã đạt giới hạn số bước xử lý tối đa trước khi hoàn tất bản trình bày cuối cùng. "
                "Vui lòng xem chi tiết bảng chi phí ở phần tổng quan ngân sách hoặc thử chạy lại."
            )

        within_budget = bool(
            last_budget_result and last_budget_result.get("is_within_budget", False)
        )

        return AgentRunResult(
            success=True,
            final_itinerary=final_itinerary,
            logs=logs,
            budget_history=budget_history,
            final_budget_summary=last_budget_result,
            correction_attempts=correction_attempts,
            total_steps=total_steps,
            within_budget=within_budget,
            elapsed_seconds=round(time.monotonic() - started_at, 2),
            savings_summary=compare_budget_attempts(budget_history),
        )
