"""Điểm khởi chạy chính của ứng dụng TripBudget Agent (Streamlit).

Kết nối mô-đun cấu hình (config), động cơ tác nhân tự hành (core)
và các thành phần giao diện bảng điều khiển (ui).
Khởi chạy bằng lệnh: streamlit run app.py
"""

from __future__ import annotations

from dataclasses import replace

import streamlit as st

from config.settings import load_settings
from core.travel_agent import AgentLogEntry, TravelBudgetAgent
from ui.dashboard import (
    LOG_EVENT_METADATA,
    inject_custom_styles,
    render_agent_logs,
    render_budget_overview,
    render_empty_state,
    render_final_itinerary,
    render_header,
    render_sidebar_settings,
    render_trip_input_form,
)


def main() -> None:
    """Hàm điều phối chính cho giao diện web Streamlit của TripBudget Agent."""
    st.set_page_config(
        page_title="TripBudget Agent — Trợ lý AI Tối ưu Du lịch & Ngân sách",
            layout="wide",
        initial_sidebar_state="expanded",
    )

    inject_custom_styles()
    render_header()

    # Tải cấu hình cơ sở từ biến môi trường / tệp .env
    base_settings = load_settings()
    api_key_override, selected_model, max_corrections = render_sidebar_settings(base_settings)

    # Cập nhật cấu hình phiên chạy hiện tại nếu người dùng điều chỉnh trên thanh bên
    active_settings = load_settings(api_key_override=api_key_override)
    active_settings = replace(
        active_settings,
        gemini_model=selected_model,
        max_budget_correction_attempts=max_corrections,
    )

    submitted, trip_request = render_trip_input_form()

    if submitted:
        try:
            active_settings.validate()
            trip_request.validate()
        except ValueError as exc:
            st.error(f"Không thể khởi chạy: {exc}")
            return

        # Hiển thị tiến trình trực tiếp khi Agent thực thi từng bước và tự điều chỉnh ngân sách
        with st.status(
            "TripBudget Agent đang tra cứu thực tế, kiểm toán và tối ưu ngân sách...",
            expanded=True,
        ) as status_box:
            live_log_container = st.container()

            def handle_live_log(entry: AgentLogEntry) -> None:
                """Cập nhật dòng trạng thái theo thời gian thực ngay khi Agent hoàn thành mỗi bước."""
                icon, badge_label = LOG_EVENT_METADATA.get(
                    entry.event_type, ("[SỰ KIỆN]", entry.event_type)
                )
                with live_log_container:
                    st.markdown(
                        f"- `[{entry.timestamp}]` {icon} **{badge_label}:** {entry.title}"
                    )

            agent = TravelBudgetAgent(settings=active_settings)
            run_result = agent.run(trip=trip_request, on_log=handle_live_log)

            if run_result.success:
                if run_result.within_budget:
                    status_box.update(
                        label=(
                            f"Hoàn tất tối ưu ngân sách sau {run_result.total_steps} bước "
                            f"({run_result.correction_attempts} vòng tự điều chỉnh)!"
                        ),
                        state="complete",
                        expanded=False,
                    )
                else:
                    status_box.update(
                        label=(
                            f"Đã hoàn tất sau {run_result.total_steps} bước "
                            f"(chạm giới hạn {run_result.correction_attempts} vòng tự điều chỉnh)."
                        ),
                        state="complete",
                        expanded=False,
                    )
            else:
                status_box.update(
                    label="Quá trình thực thi gặp sự cố.",
                    state="error",
                    expanded=True,
                )

        st.session_state["last_run_result"] = run_result
        st.session_state["last_trip_request"] = trip_request

    # Hiển thị kết quả phiên chạy gần nhất hoặc màn hình giới thiệu ban đầu
    last_result = st.session_state.get("last_run_result")
    last_trip = st.session_state.get("last_trip_request")

    if last_result is None:
        render_empty_state()
        return

    if not last_result.success:
        st.error(
            f"**Lỗi thực thi TripBudget Agent:** {last_result.error_message or 'Lỗi không xác định.'}"
        )
        render_agent_logs(last_result.logs, expanded=True)
        return

    render_budget_overview(last_result, trip=last_trip)
    st.write("")
    render_agent_logs(last_result.logs, expanded=False)
    st.write("")
    render_final_itinerary(last_result, trip=last_trip)

    st.write("")
    if st.button("Xóa kết quả phiên chạy hiện tại", use_container_width=False):
        st.session_state.pop("last_run_result", None)
        st.session_state.pop("last_trip_request", None)
        st.rerun()


if __name__ == "__main__":
    main()
