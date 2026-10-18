"""Mô-đun thành phần giao diện Streamlit cho TripBudget Agent.

Toàn bộ nhãn hiển thị, thông báo trạng thái, nhật ký tư duy và bảng tổng hợp
đều được bản địa hóa 100% sang tiếng Việt tự nhiên, chuyên nghiệp.
"""

from __future__ import annotations

import json
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd
import streamlit as st

from config.settings import (
    AppSettings,
    DEFAULT_DEMO_SCENARIO,
    DEMO_SCENARIOS,
)
from core.travel_agent import AgentLogEntry, AgentRunResult, TripRequest
from tools.calculator_tool import compute_cost_metrics, format_currency
from tools.export_tool import export_budget_csv, export_report_json

# Ánh xạ loại sự kiện nhật ký sang biểu tượng và nhãn tiếng Việt trực quan
LOG_EVENT_METADATA: Dict[str, Tuple[str, str]] = {
    "plan": ("[KẾ HOẠCH]", "Khởi tạo & Lập kế hoạch"),
    "thought": ("[SUY LUẬN]", "Suy luận của Agent"),
    "tool_call": ("[CÔNG CỤ]", "Thực thi công cụ"),
    "tool_result": ("[KẾT QUẢ]", "Kết quả công cụ"),
    "budget_alert": ("[CẢNH BÁO]", "Cảnh báo vượt ngân sách & Tự điều chỉnh"),
    "budget_ok": ("[ĐẠT MỨC]", "Kiểm toán đạt ngân sách"),
    "final": ("[HOÀN TẤT]", "Hoàn tất lịch trình"),
    "error": ("[LỖI]", "Lỗi hệ thống"),
}


def inject_custom_styles() -> None:
    """Chèn CSS tùy chỉnh để nâng cao tính thẩm mỹ và độ rõ ràng của bảng điều khiển."""
    st.markdown(
        """
        <style>
        .hero-banner {
            background: linear-gradient(135deg, #0f172a 0%, #1d4ed8 55%, #0ea5e9 100%);
            color: #ffffff;
            padding: 1.5rem 1.8rem;
            border-radius: 14px;
            margin-bottom: 1.25rem;
            box-shadow: 0 8px 24px rgba(15, 23, 42, 0.14);
        }
        .hero-banner h1 {
            margin: 0 0 0.4rem 0;
            font-size: 1.9rem;
            font-weight: 700;
            color: #ffffff;
        }
        .hero-banner p {
            margin: 0;
            font-size: 0.98rem;
            opacity: 0.93;
            line-height: 1.5;
        }
        .status-pill-ok {
            display: inline-block;
            background-color: #dcfce7;
            color: #166534;
            border: 1px solid #86efac;
            padding: 0.25rem 0.75rem;
            border-radius: 999px;
            font-weight: 600;
            font-size: 0.88rem;
        }
        .status-pill-warn {
            display: inline-block;
            background-color: #fef3c7;
            color: #92400e;
            border: 1px solid #fcd34d;
            padding: 0.25rem 0.75rem;
            border-radius: 999px;
            font-weight: 600;
            font-size: 0.88rem;
        }
        .workflow-card {
            background-color: #f8fafc;
            border: 1px solid #e2e8f0;
            border-radius: 12px;
            padding: 1rem 1.15rem;
            height: 100%;
        }
        .workflow-card h4 {
            margin-top: 0;
            margin-bottom: 0.4rem;
            color: #0f172a;
        }
        .workflow-card p {
            margin: 0;
            color: #475569;
            font-size: 0.92rem;
            line-height: 1.45;
        }
        .online-status-row {
            display: flex;
            align-items: center;
            gap: 0.5rem;
            padding: 0.45rem 0.75rem;
            border-radius: 8px;
            background-color: #f0fdf4;
            border: 1px solid #bbf7d0;
            color: #166534;
            font-weight: 600;
            font-size: 0.92rem;
            margin-bottom: 0.75rem;
        }
        .online-dot {
            width: 10px;
            height: 10px;
            border-radius: 50%;
            background-color: #22c55e;
            display: inline-block;
            flex-shrink: 0;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_header() -> None:
    """Hiển thị phần đầu trang giới thiệu TripBudget Agent."""
    st.markdown(
        """
        <div class="hero-banner">
            <h1>TripBudget Agent — Trợ lý AI Tối ưu Du lịch & Ngân sách</h1>
            <p>
                Hệ thống Agentic AI tự hành sử dụng <strong>Gemini 3.5 Flash Lite</strong> kết hợp tra cứu dữ liệu thực tế
                và công cụ tính toán tất định bằng Python. Tự động phát hiện vượt ngân sách và kích hoạt vòng lặp
                thay thế phương án tiết kiệm tối đa 3 lần cho đến khi chi phí phù hợp mục tiêu.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_sidebar_settings(base_settings: AppSettings) -> Tuple[str, int]:
    """Hiển thị thanh bên cấu hình API Key, trạng thái trực tuyến và nút nạp kịch bản mẫu.

    Args:
        base_settings: Cấu hình nền được đọc từ biến môi trường / tệp .env.

    Returns:
        Bộ (api_key_override, max_correction_attempts) do người dùng chọn.
    """
    with st.sidebar:
        st.header("Cấu hình Hệ thống")

        if base_settings.is_api_key_configured():
            st.success("Đã phát hiện `GEMINI_API_KEY` từ tệp `.env` / môi trường.")
        else:
            st.warning(
                "Chưa thấy `GEMINI_API_KEY` trong tệp `.env`. "
                "Bạn có thể nhập tạm khóa API bên dưới để chạy thử ngay."
            )

        api_key_override = st.text_input(
            "Khóa API Gemini (tùy chọn ghi đè)",
            type="password",
            placeholder="AIza...",
            help="Để trống nếu đã cấu hình GEMINI_API_KEY trong tệp .env.",
        )

        st.markdown("---")
        st.subheader("Trạng thái Tác nhân AI")
        st.markdown(
            '<div class="online-status-row"><span class="online-dot"></span><span>Trực tuyến</span></div>',
            unsafe_allow_html=True,
        )

        max_corrections = st.slider(
            "Số vòng tự điều chỉnh ngân sách tối đa",
            min_value=1,
            max_value=5,
            value=min(max(base_settings.max_budget_correction_attempts, 1), 5),
            step=1,
            help=(
                "Số lần tối đa Agent tự động cắt giảm/thay thế các hạng mục đắt đỏ "
                "và tính lại ngân sách khi phát hiện tổng chi phí vượt mức cho phép."
            ),
        )

        st.markdown("---")
        st.subheader("Kịch bản Kiểm chứng Nhanh")
        selected_preset = st.selectbox(
            "Chọn kịch bản mẫu",
            options=list(DEMO_SCENARIOS.keys()),
            help="Chọn nhanh một trong các kịch bản du lịch mẫu để kiểm thử cơ chế tối ưu ngân sách.",
        )
        if st.button("Nạp kịch bản đã chọn", use_container_width=True):
            _apply_scenario_to_session(DEMO_SCENARIOS[selected_preset])
            st.rerun()

        if st.button("Khôi phục kịch bản Phú Quốc mặc định", use_container_width=True):
            _reset_demo_session_inputs()
            st.rerun()

    return api_key_override, max_corrections


def _init_form_session_state() -> None:
    """Khởi tạo giá trị mặc định cho biểu mẫu chuyến đi bằng kịch bản mẫu."""
    defaults = {
        "input_destination": DEFAULT_DEMO_SCENARIO["destination"],
        "input_duration_days": int(DEFAULT_DEMO_SCENARIO["duration_days"]),
        "input_num_travelers": int(DEFAULT_DEMO_SCENARIO["num_travelers"]),
        "input_max_budget": float(DEFAULT_DEMO_SCENARIO["max_budget"]),
        "input_currency": DEFAULT_DEMO_SCENARIO["currency"],
        "input_preferences": DEFAULT_DEMO_SCENARIO["preferences"],
        "input_special_requirements": DEFAULT_DEMO_SCENARIO["special_requirements"],
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def _apply_scenario_to_session(scenario: Dict[str, Any]) -> None:
    """Nạp toàn bộ thông số từ một kịch bản mẫu vào trạng thái phiên của biểu mẫu."""
    st.session_state["input_destination"] = scenario["destination"]
    st.session_state["input_duration_days"] = int(scenario["duration_days"])
    st.session_state["input_num_travelers"] = int(scenario["num_travelers"])
    st.session_state["input_max_budget"] = float(scenario["max_budget"])
    st.session_state["input_currency"] = scenario["currency"]
    st.session_state["input_preferences"] = scenario["preferences"]
    st.session_state["input_special_requirements"] = scenario.get("special_requirements", "")


def _reset_demo_session_inputs() -> None:
    """Đưa toàn bộ ô nhập liệu về đúng kịch bản mẫu vượt ngân sách ban đầu."""
    _apply_scenario_to_session(DEFAULT_DEMO_SCENARIO)


def render_trip_input_form() -> Tuple[bool, TripRequest]:
    """Hiển thị biểu mẫu thông số chuyến đi đã điền sẵn kịch bản mẫu.

    Returns:
        Bộ (submitted, trip_request) cho biết người dùng đã bấm nút khởi chạy hay chưa.
    """
    _init_form_session_state()

    with st.container(border=True):
        st.subheader("Thiết lập Thông số Chuyến đi")
        st.caption(
            "Mẹo: Biểu mẫu đã điền sẵn kịch bản **Phú Quốc 4 ngày 2 người (ngân sách 7.000.000 VNĐ)** "
            "với kỳ vọng ban đầu cao cấp để bạn quan sát trực tiếp cơ chế phát hiện vượt ngân sách và tự tối ưu của Agent."
        )

        with st.form("trip_planner_form"):
            col1, col2, col3 = st.columns([2.2, 1, 1])
            with col1:
                destination = st.text_input(
                    "Điểm đến du lịch",
                    key="input_destination",
                    placeholder="Ví dụ: Phú Quốc, Đà Lạt, Đà Nẵng, Tokyo...",
                )
            with col2:
                duration_days = st.number_input(
                    "Số ngày",
                    min_value=1,
                    max_value=30,
                    step=1,
                    key="input_duration_days",
                )
            with col3:
                num_travelers = st.number_input(
                    "Số người",
                    min_value=1,
                    max_value=50,
                    step=1,
                    key="input_num_travelers",
                )

            col4, col5 = st.columns([2, 1])
            with col4:
                max_budget = st.number_input(
                    "Ngân sách tối đa",
                    min_value=100.0,
                    step=500_000.0 if st.session_state.get("input_currency", "VND") == "VND" else 50.0,
                    format="%.0f" if st.session_state.get("input_currency", "VND") == "VND" else "%.2f",
                    key="input_max_budget",
                )
            with col5:
                currency = st.selectbox(
                    "Đơn vị tiền tệ",
                    options=["VND", "USD"],
                    key="input_currency",
                )

            preferences = st.text_area(
                "Phong cách du lịch & Mong muốn ban đầu",
                height=90,
                key="input_preferences",
                placeholder="Mô tả loại hình lưu trú, ăn uống, hoạt động vui chơi mong muốn...",
            )

            special_requirements = st.text_area(
                "Ghi chú & Yêu cầu bổ sung",
                height=75,
                key="input_special_requirements",
                placeholder="Ví dụ: Đi cùng trẻ nhỏ, ưu tiên đồ ăn địa phương, tránh di chuyển quá dày...",
            )

            submitted = st.form_submit_button(
                "Khởi chạy TripBudget Agent",
                type="primary",
                use_container_width=True,
            )

    trip_request = TripRequest(
        destination=str(destination).strip(),
        duration_days=int(duration_days),
        num_travelers=int(num_travelers),
        max_budget=float(max_budget),
        currency=str(currency),
        preferences=str(preferences).strip(),
        special_requirements=str(special_requirements).strip(),
    )
    return submitted, trip_request


def render_empty_state() -> None:
    """Hiển thị sơ đồ giới thiệu quy trình tự hành trước khi chạy phiên đầu tiên."""
    st.markdown("### Cơ chế Vận hành Tự hành của TripBudget Agent")
    col1, col2, col3 = st.columns(3)
    with col1:
        st.markdown(
            """
            <div class="workflow-card">
                <h4>1. Lập kế hoạch & Tra cứu thực tế</h4>
                <p>
                    Agent phân tích yêu cầu chuyến đi và dùng <strong>DuckDuckGo Search</strong>
                    để tra cứu giá phòng, vé tham quan, ẩm thực và di chuyển thực tế tại điểm đến.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with col2:
        st.markdown(
            """
            <div class="workflow-card">
                <h4>2. Kiểm toán ngân sách tất định</h4>
                <p>
                    Công cụ Python <code>calculate_total_cost</code> cộng chính xác toàn bộ hạng mục
                    chi phí, xác định số tiền còn dư hoặc mức vượt ngân sách không sai số.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with col3:
        st.markdown(
            """
            <div class="workflow-card">
                <h4>3. Vòng lặp tự điều chỉnh (Tối đa 3 lần)</h4>
                <p>
                    Nếu tổng chi phí vượt mức cho phép, Agent tự tìm lựa chọn tiết kiệm thay thế
                    các khoản đắt đỏ và tính toán lại cho đến khi khớp ngân sách mục tiêu.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )


def render_budget_overview(
    result: AgentRunResult,
    trip: Optional[TripRequest] = None,
) -> None:
    """Hiển thị bảng tổng quan tài chính, mức tiết kiệm, lịch sử tự điều chỉnh và phân bổ chi phí."""
    summary = result.final_budget_summary
    if not summary:
        st.info("Chưa có dữ liệu kiểm toán ngân sách từ công cụ `calculate_total_cost`.")
        return

    currency = summary.get("currency", "VND")
    total_cost = float(summary.get("total_cost", 0))
    max_budget = float(summary.get("max_budget", 0))
    remaining_budget = float(summary.get("remaining_budget", 0))
    overrun_amount = float(summary.get("overrun_amount", 0))
    is_within_budget = bool(summary.get("is_within_budget", False))
    utilization_pct = float(summary.get("budget_utilization_percent", 0))

    st.markdown("### Tổng quan Tối ưu Ngân sách")

    if is_within_budget:
        st.markdown(
            '<span class="status-pill-ok">Đạt mục tiêu ngân sách — Lịch trình khả thi</span>',
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            '<span class="status-pill-warn">Vẫn vượt ngân sách sau số vòng tự điều chỉnh tối đa</span>',
            unsafe_allow_html=True,
        )

    # Hiển thị thông báo mức tiết kiệm nếu Agent đã thực hiện tự điều chỉnh giảm chi phí
    if result.savings_summary and result.savings_summary.get("saved_amount", 0) > 0:
        saved_fmt = format_currency(result.savings_summary["saved_amount"], currency)
        pct_fmt = f"{result.savings_summary['reduction_percent']:.1f}%"
        st.success(
            f"**Hiệu quả tự tối ưu ngân sách:** Agent đã giúp cắt giảm **{saved_fmt}** "
            f"(-{pct_fmt}) so với phương án dự thảo ban đầu!"
        )

    st.write("")
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Ngân sách tối đa", format_currency(max_budget, currency))
    m2.metric(
        "Tổng chi phí cuối cùng",
        format_currency(total_cost, currency),
        delta=f"{utilization_pct:.1f}% ngân sách",
        delta_color="normal" if is_within_budget else "inverse",
    )
    if is_within_budget:
        m3.metric("Ngân sách còn dư", format_currency(remaining_budget, currency))
    else:
        m3.metric(
            "Mức vượt ngân sách",
            format_currency(overrun_amount, currency),
            delta="Cần cắt giảm thêm",
            delta_color="inverse",
        )
    m4.metric(
        "Số vòng tự điều chỉnh",
        f"{result.correction_attempts} vòng",
        delta=f"{len(result.budget_history)} lần kiểm toán | {result.elapsed_seconds:.1f}s",
        delta_color="off",
    )

    # Hiển thị chỉ số chi phí bình quân theo hành khách và theo ngày nếu có TripRequest
    if trip is not None:
        unit_metrics = compute_cost_metrics(
            total_cost=total_cost,
            num_travelers=trip.num_travelers,
            duration_days=trip.duration_days,
            currency=currency,
        )
        p1, p2, p3 = st.columns(3)
        p1.metric(
            "Bình quân / người",
            format_currency(unit_metrics["cost_per_person"], currency),
        )
        p2.metric(
            "Bình quân / ngày (cả đoàn)",
            format_currency(unit_metrics["cost_per_day"], currency),
        )
        p3.metric(
            "Bình quân / người / ngày",
            format_currency(unit_metrics["cost_per_person_per_day"], currency),
        )

    # Hiển thị lịch sử tối ưu ngân sách qua các lần gọi calculate_total_cost
    if len(result.budget_history) >= 1:
        st.markdown("#### Tiến trình Kiểm toán & Tự điều chỉnh Ngân sách")
        history_rows: List[Dict[str, Any]] = []
        for item in result.budget_history:
            status_label = "Đạt ngân sách" if item["is_within_budget"] else "Vượt ngân sách"
            diff_val = (
                f"Dư {format_currency(item['remaining_budget'], currency)}"
                if item["is_within_budget"]
                else f"Vượt {format_currency(item['overrun_amount'], currency)}"
            )
            history_rows.append(
                {
                    "Lần kiểm toán": f"Lần {item['attempt']}",
                    "Tổng chi phí": format_currency(item["total_cost"], currency),
                    "Ngân sách tối đa": format_currency(item["max_budget"], currency),
                    "Chênh lệch": diff_val,
                    "Tỷ lệ sử dụng": f"{item['budget_utilization_percent']:.1f}%",
                    "Trạng thái": status_label,
                }
            )
        st.dataframe(pd.DataFrame(history_rows), use_container_width=True, hide_index=True)

        if len(result.budget_history) > 1:
            chart_df = pd.DataFrame(
                {
                    "Tổng chi phí": [item["total_cost"] for item in result.budget_history],
                    "Ngân sách tối đa": [item["max_budget"] for item in result.budget_history],
                },
                index=[f"Lần {item['attempt']}" for item in result.budget_history],
            )
            st.bar_chart(chart_df)

    # Hiển thị phân bổ theo nhóm hạng mục và bảng chi tiết từng khoản chi
    col_cat, col_items = st.columns([1, 1.6])
    with col_cat:
        st.markdown("#### Phân bổ theo Hạng mục")
        breakdown = summary.get("category_breakdown", {})
        if breakdown:
            cat_rows = [
                {
                    "Hạng mục": cat,
                    "Chi phí": format_currency(val, currency),
                    "Tỷ trọng": f"{(val / total_cost * 100):.1f}%" if total_cost > 0 else "0%",
                }
                for cat, val in breakdown.items()
            ]
            st.dataframe(pd.DataFrame(cat_rows), use_container_width=True, hide_index=True)

    with col_items:
        st.markdown("#### Bảng kê Chi phí Chi tiết (Lần cuối)")
        itemized = summary.get("itemized_details", [])
        if itemized:
            item_rows = [
                {
                    "Hạng mục": entry.get("name", ""),
                    "Nhóm": entry.get("category", ""),
                    "Đơn giá": format_currency(float(entry.get("unit_cost", 0)), currency),
                    "SL": entry.get("quantity", 1),
                    "Thành tiền": format_currency(float(entry.get("subtotal", 0)), currency),
                }
                for entry in itemized
            ]
            st.dataframe(pd.DataFrame(item_rows), use_container_width=True, hide_index=True)


# Bộ lọc nhanh sự kiện nhật ký trên giao diện tiếng Việt
LOG_FILTER_OPTIONS: Dict[str, Optional[set]] = {
    "Tất cả sự kiện": None,
    "Suy luận & Kế hoạch": {"plan", "thought", "final"},
    "Công cụ (Search & Calculator)": {"tool_call", "tool_result"},
    "Kiểm toán & Tự điều chỉnh ngân sách": {"budget_alert", "budget_ok", "error"},
}


def render_agent_logs(logs: List[AgentLogEntry], expanded: bool = False) -> None:
    """Hiển thị khu vực mở rộng 'Nhật ký Tư duy & Thực thi Công cụ của Agent' kèm bộ lọc."""
    label = f"Nhật ký Tư duy & Thực thi Công cụ của Agent ({len(logs)} sự kiện)"
    with st.expander(label, expanded=expanded):
        if not logs:
            st.caption("Chưa có nhật ký nào được ghi nhận.")
            return

        selected_filter = st.selectbox(
            "Lọc loại sự kiện nhật ký",
            options=list(LOG_FILTER_OPTIONS.keys()),
            key="agent_log_filter",
        )
        allowed_types = LOG_FILTER_OPTIONS[selected_filter]
        filtered_logs = (
            [entry for entry in logs if entry.event_type in allowed_types]
            if allowed_types is not None
            else logs
        )

        if not filtered_logs:
            st.caption("Không có sự kiện nào khớp với bộ lọc đã chọn.")
            return

        for idx, entry in enumerate(filtered_logs, start=1):
            icon, badge_label = LOG_EVENT_METADATA.get(entry.event_type, ("[SỰ KIỆN]", entry.event_type))
            header_text = f"**#{idx} [{entry.timestamp}] {icon} {badge_label} — {entry.title}**"

            if entry.event_type == "budget_alert":
                st.warning(f"{header_text}\n\n{entry.detail}")
            elif entry.event_type == "budget_ok":
                st.success(f"{header_text}\n\n{entry.detail}")
            elif entry.event_type == "error":
                st.error(f"{header_text}\n\n{entry.detail}")
            else:
                st.markdown(header_text)
                st.markdown(entry.detail)

            if entry.payload:
                with st.expander(f"Xem dữ liệu kỹ thuật bước #{idx}", expanded=False):
                    st.code(
                        json.dumps(entry.payload, ensure_ascii=False, indent=2),
                        language="json",
                    )

            if idx < len(filtered_logs):
                st.divider()


def render_final_itinerary(result: AgentRunResult, trip: Optional[TripRequest] = None) -> None:
    """Hiển thị lịch trình du lịch hoàn chỉnh và nút tải tệp Markdown."""
    st.markdown("### Lịch trình Du lịch Chi tiết & Đã Tối ưu Ngân sách")

    with st.container(border=True):
        st.markdown(result.final_itinerary)

    safe_dest = "lich_trinh_du_lich"
    if trip and trip.destination:
        safe_dest = (
            trip.destination.lower()
            .replace(",", "")
            .replace(" ", "_")
            .strip("_")
        )

    st.download_button(
        label="Tải xuống lịch trình chi tiết (.md)",
        data=result.final_itinerary.encode("utf-8"),
        file_name=f"tripbudget_{safe_dest}.md",
        mime="text/markdown",
        use_container_width=True,
    )

    col_csv, col_json = st.columns(2)
    summary = result.final_budget_summary or {}
    itemized = summary.get("itemized_details", [])
    currency = summary.get("currency", trip.currency if trip else "VND")

    with col_csv:
        if itemized:
            csv_bytes = export_budget_csv(itemized, currency=currency)
            st.download_button(
                label="Tải bảng kê chi phí (.csv cho Excel)",
                data=csv_bytes,
                file_name=f"tripbudget_{safe_dest}_chi_phi.csv",
                mime="text/csv",
                use_container_width=True,
            )

    with col_json:
        trip_info = (
            {
                "destination": trip.destination,
                "duration_days": trip.duration_days,
                "num_travelers": trip.num_travelers,
                "max_budget": trip.max_budget,
                "currency": trip.currency,
            }
            if trip
            else {}
        )
        json_bytes = export_report_json(
            trip_info=trip_info,
            final_budget_summary=result.final_budget_summary,
            budget_history=result.budget_history,
            final_itinerary=result.final_itinerary,
            correction_attempts=result.correction_attempts,
            total_steps=result.total_steps,
        )
        st.download_button(
            label="Tải toàn bộ báo cáo kỹ thuật (.json)",
            data=json_bytes,
            file_name=f"tripbudget_{safe_dest}_bao_cao.json",
            mime="application/json",
            use_container_width=True,
        )
