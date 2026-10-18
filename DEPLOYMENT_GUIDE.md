# Báo cáo Kỹ thuật & Hướng dẫn Triển khai: TripBudget Agent

> **Hệ thống Agentic AI Tự hành Hoạch định Lịch trình & Tối ưu Ngân sách Du lịch**
> Xây dựng trên nền tảng **Python**, **Google GenAI SDK (`gemini-3.5-flash-lite`)**, **DuckDuckGo Search**, công cụ tính toán tất định bằng **Python (`Decimal`)** và giao diện trực quan **Streamlit**.

---

## 1. Tổng quan Hệ thống

**TripBudget Agent** là một ứng dụng AI tác nhân tự hành (Autonomous Agentic AI) được thiết kế theo kiến trúc mô-đun chuẩn sản xuất (production-style). Khác với chatbot thông thường chỉ sinh văn bản một chiều và dễ sai lệch phép tính tài chính, TripBudget Agent thực hiện chu trình khép kín gồm:

1. **Tra cứu dữ liệu thị trường thực tế** tại điểm đến (giá khách sạn/resort, giá vé tham quan, chi phí ăn uống và di chuyển) thông qua công cụ tìm kiếm web.
2. **Kiểm toán ngân sách tất định** bằng mã nguồn Python thuần (`calculate_total_cost`) để tính chính xác từng khoản mục chi phí, loại bỏ hoàn toàn hiện tượng LLM cộng nhẩm sai.
3. **Tự phát hiện vượt ngân sách và tự điều chỉnh (Self-Correction Loop)** tối đa **3 vòng**: khi tổng chi phí dự kiến lớn hơn ngân sách tối đa (`total_cost > max_budget`), Agent tự động xác định hạng mục đắt đỏ nhất, tra cứu lựa chọn thay thế tiết kiệm hơn và tính toán lại cho đến khi lịch trình khớp ngân sách.

---

## 2. Kiến trúc Hệ thống Mô-đun & Cây Thư mục

### 2.1. Sơ đồ Kiến trúc Tầng (Layered Modular Architecture)

```mermaid
flowchart LR
    User["Người dùng (Trình duyệt Web)"] --> App["app.py (Điểm khởi chạy chính)"]
    App --> UI["ui/dashboard.py (Giao diện Streamlit & Nhật ký)"]
    App --> Config["config/settings.py (Biến môi trường & Hằng số)"]
    App --> Agent["core/travel_agent.py (Động cơ Agent Tự hành)"]
    Agent --> Gemini["Google Gemini API (gemini-3.5-flash-lite / Native Function Calling)"]
    Agent --> SearchTool["tools/search_tool.py (DuckDuckGo Web Search)"]
    Agent --> CalcTool["tools/calculator_tool.py (Bộ tính ngân sách tất định)"]
    SearchTool --> Web["Internet (Dữ liệu giá & địa điểm thực tế)"]
```

### 2.2. Cây Thư mục Dự án

```text
tripbudget-agent/
├── app.py                     # Điểm khởi chạy chính kết nối Giao diện (UI) và Lõi Agent (Core)
├── requirements.txt           # Danh sách thư viện Python phụ thuộc
├── pyproject.toml             # Metadata dự án & cấu hình công cụ Python
├── .env.example               # Tệp mẫu cấu hình biến môi trường (GEMINI_API_KEY, giới hạn vòng lặp)
├── .gitignore                 # Bảo vệ tệp .env chứa khóa bí mật và thư mục tạm khỏi Git
├── README.md                  # Tài liệu giới thiệu nhanh & hướng dẫn chạy kiểm thử
├── DEPLOYMENT_GUIDE.md        # Tài liệu kiến trúc và hướng dẫn triển khai (tệp này)
├── CHANGELOG.md               # Nhật ký các mốc phát hành tính năng
├── CONTRIBUTING.md            # Quy ước đóng góp mã nguồn và kiểm thử
├── .github/
│   └── workflows/ci.yml       # Quy trình CI GitHub Actions kiểm tra cú pháp & chạy unittest
├── .streamlit/
│   └── config.toml            # Cấu hình giao diện và màu sắc chủ đạo cho Streamlit
├── config/
│   ├── __init__.py            # Xuất giao diện gói cấu hình
│   └── settings.py            # Tải GEMINI_API_KEY bằng python-dotenv, bộ kịch bản mẫu & tiền tệ
├── tools/
│   ├── __init__.py            # Xuất giao diện gói công cụ
│   ├── search_tool.py         # Công cụ tra cứu web duckduckgo-search kèm bộ nhớ đệm TTL
│   ├── calculator_tool.py     # Công cụ tính tổng chi phí tất định, mức tiết kiệm & chi phí/người
│   └── export_tool.py         # Công cụ xuất bảng kê CSV (UTF-8 BOM cho Excel) và báo cáo JSON
├── core/
│   ├── __init__.py            # Xuất giao diện gói lõi Agent
│   ├── prompts.py             # Mẫu câu lệnh hệ thống và người dùng 100% tiếng Việt
│   ├── tool_schemas.py        # Lược đồ khai báo Native Function Calling cho Google GenAI SDK
│   └── travel_agent.py        # Động cơ Agent điều phối vòng lặp tự điều chỉnh ngân sách
├── ui/
│   ├── __init__.py            # Xuất giao diện gói UI
│   └── dashboard.py           # Các thành phần Streamlit: kịch bản mẫu, nhật ký lọc sự kiện, xuất tệp
└── tests/                     # Bộ kiểm thử đơn vị và tích hợp (unittest) cho toàn bộ mô-đun
```

### 2.3. Phân tách Trách nhiệm từng Mô-đun

| Mô-đun / Tệp | Vai trò cốt lõi | Thành phần chính |
| :--- | :--- | :--- |
| `config/settings.py` | Quản lý cấu hình tập trung & bảo mật khóa API | `AppSettings`, `load_settings()`, `DEFAULT_GEMINI_MODEL`, `MAX_BUDGET_CORRECTION_ATTEMPTS`, `DEFAULT_DEMO_SCENARIO` |
| `tools/search_tool.py` | Truy vấn thông tin du lịch thực tế trực tuyến | `search_travel_info()` sử dụng `DDGS` từ `duckduckgo-search`, có xử lý lỗi mạng/giới hạn tốc độ an toàn |
| `tools/calculator_tool.py` | Tính toán tài chính chính xác tuyệt đối | `calculate_total_cost()`, `format_currency()`, dùng `decimal.Decimal` để tránh sai số dấu phẩy động |
| `core/travel_agent.py` | Điều phối tư duy, gọi hàm gốc (Native Function Calling) và kiểm soát vòng tự sửa | `TravelBudgetAgent`, `TripRequest`, `AgentLogEntry`, `AgentRunResult` |
| `ui/dashboard.py` | Hiển thị giao diện người dùng tiếng Việt & trực quan hóa dữ liệu | `render_trip_input_form()`, `render_budget_overview()`, `render_agent_logs()`, `render_final_itinerary()` |
| `app.py` | Điều phối vòng đời ứng dụng Streamlit & luồng sự kiện thời gian thực | `main()`, quản lý `st.session_state` và cập nhật `st.status` trực tiếp |

---

## 3. Sơ đồ Vòng lặp Tự Điều chỉnh Ngân sách (Autonomous Self-Correction Loop)

Động cơ trong `core/travel_agent.py` tắt cơ chế gọi hàm ẩn (`AutomaticFunctionCallingConfig(disable=True)`) của SDK để **chủ động kiểm soát, ghi nhật ký minh bạch và cưỡng chế điều kiện ngân sách bằng Python** ở mỗi lượt suy luận.

```mermaid
flowchart TD
    Start(["Nhận yêu cầu chuyến đi TripRequest"]) --> Plan["Giai đoạn 1: Lập kế hoạch & Tra cứu thực tế"]
    Plan --> Search["Gọi công cụ search_travel_info (DuckDuckGo)"]
    Search --> Draft["Xây dựng bảng hạng mục chi phí dự thảo"]
    Draft --> Calc["Giai đoạn 2: Gọi công cụ calculate_total_cost (Python)"]
    Calc --> Check{"total_cost <= max_budget?"}

    Check -- "Có (Đạt ngân sách)" --> Final["Giai đoạn 4: Xuất lịch trình hoàn chỉnh tiếng Việt"]
    Check -- "Không (Vượt ngân sách)" --> LoopCap{"Số vòng tự điều chỉnh < 3?"}

    LoopCap -- "Có (Kích hoạt vòng i/3)" --> Analyze["Giai đoạn 3: Xác định top_expensive_items & phát cảnh báo"]
    Analyze --> SearchAlt["Tra cứu phương án thay thế tiết kiệm (nếu cần)"]
    SearchAlt --> Replace["Thay thế lưu trú/ăn uống/vé đắt đỏ bằng lựa chọn hợp lý"]
    Replace --> Calc

    LoopCap -- "Không (Đã đủ 3 vòng tối đa)" --> BestEffort["Trình bày phương án tối ưu nhất kèm gợi ý cắt giảm thêm"]
    Final --> End(["Hiển thị Dashboard, Nhật ký & Nút tải lịch trình .md"])
    BestEffort --> End
```

### Cơ chế bảo vệ bổ sung (Guardrails)
- **Bắt buộc kiểm toán trước khi kết thúc:** Nếu mô hình cố gắng xuất lịch trình cuối cùng mà chưa gọi `calculate_total_cost` ít nhất một lần, `TravelBudgetAgent` tự động gửi thông điệp phản hồi yêu cầu gọi công cụ tính toán trước.
- **Ép hoàn tất vòng tự điều chỉnh:** Nếu phiên kiểm toán gần nhất báo vượt ngân sách và vẫn còn lượt trong giới hạn `MAX_BUDGET_CORRECTION_ATTEMPTS` (mặc định `3`), hệ thống không cho phép kết thúc sớm mà yêu cầu tiếp tục tối ưu và tính lại.
- **Chống lặp vô hạn:** Hằng số `MAX_AGENT_STEPS` (mặc định `15`) đảm bảo mọi phiên chạy đều kết thúc an toàn.

---

## 4. Đặc tả Công cụ (Tool Specifications)

### 4.1. Công cụ 1: `search_travel_info` (`tools/search_tool.py`)

- **Mục đích:** Truy vấn thông tin thời gian thực từ web thông qua DuckDuckGo để lấy giá phòng khách sạn/resort, giá vé điểm tham quan, chi phí ăn uống và phương tiện tại điểm đến.
- **Khai báo hàm:** `search_travel_info(query: str, max_results: int = 5, region: str = "vn-vi") -> Dict[str, Any]`

#### Tham số đầu vào (Input Schema)
| Tên tham số | Kiểu dữ liệu | Bắt buộc | Mô tả |
| :--- | :--- | :---: | :--- |
| `query` | `string` | Có | Từ khóa tìm kiếm cụ thể (ví dụ: `"giá vé cáp treo Hòn Thơm Phú Quốc"`, `"khách sạn 3 sao gần biển Phú Quốc giá rẻ"`). |
| `max_results` | `integer` | Không | Số kết quả tối đa trả về (tự động giới hạn an toàn từ `1` đến `10`, mặc định `5`). |
| `region` | `string` | Không | Khu vực ưu tiên tìm kiếm (mặc định `"vn-vi"`). |

#### Cấu trúc đầu ra (Output JSON)
```json
{
  "status": "success",
  "query": "giá vé cáp treo Hòn Thơm Phú Quốc",
  "result_count": 3,
  "results": [
    {
      "title": "Bảng giá vé cáp treo Hòn Thơm Phú Quốc mới nhất",
      "snippet": "Giá vé cáp treo khứ hồi người lớn khoảng 650.000 VNĐ...",
      "url": "https://..."
    }
  ],
  "message": "Đã tìm thấy 3 kết quả thực tế cho truy vấn 'giá vé cáp treo Hòn Thơm Phú Quốc'."
}
```

---

### 4.2. Công cụ 2: `calculate_total_cost` (`tools/calculator_tool.py`)

- **Mục đích:** Công cụ tính toán tất định (deterministic) sử dụng `decimal.Decimal` để cộng tổng toàn bộ chi phí theo từng hạng mục, đối chiếu với `max_budget` và xác định rõ số tiền còn dư hoặc vượt ngân sách.
- **Khai báo hàm:** `calculate_total_cost(expenses: List[Dict[str, Any]], max_budget: float, currency: str = "VND") -> Dict[str, Any]`

#### Tham số đầu vào (Input Schema)
| Tên tham số | Kiểu dữ liệu | Bắt buộc | Mô tả |
| :--- | :--- | :---: | :--- |
| `expenses` | `array<object>` | Có | Danh sách từng hạng mục chi phí gồm: `name` (`string`), `category` (`string`: Lưu trú / Ẩm thực / Di chuyển / Vé tham quan / Khác), `unit_cost` (`number`), `quantity` (`number`, mặc định `1`), `day` (`integer`, tùy chọn), `note` (`string`, tùy chọn). |
| `max_budget` | `number` | Có | Ngân sách tối đa cho toàn bộ chuyến đi (phải `> 0`). Trong `TravelBudgetAgent`, hệ thống luôn khóa giá trị này theo đúng ngân sách người dùng nhập để ngăn sai lệch. |
| `currency` | `string` | Không | Đơn vị tiền tệ (`"VND"` hoặc `"USD"`, mặc định `"VND"`). |

#### Cấu trúc đầu ra (Output JSON)
```json
{
  "status": "success",
  "currency": "VND",
  "item_count": 4,
  "total_cost": 12000000.0,
  "max_budget": 7000000.0,
  "remaining_budget": -5000000.0,
  "overrun_amount": 5000000.0,
  "is_within_budget": false,
  "budget_utilization_percent": 171.43,
  "category_breakdown": {
    "Lưu trú": 9000000.0,
    "Vé tham quan": 3000000.0
  },
  "top_expensive_items": [
    {
      "name": "Resort 5 sao gần biển",
      "category": "Lưu trú",
      "unit_cost": 3000000.0,
      "quantity": 3.0,
      "subtotal": 9000000.0
    }
  ],
  "itemized_details": [ "..." ],
  "message": "VƯỢT NGÂN SÁCH: Tổng chi phí là 12.000.000 VNĐ, vượt mức tối đa 7.000.000 VNĐ số tiền 5.000.000 VNĐ (171.4% ngân sách). Cần cắt giảm hoặc thay thế các hạng mục đắt đỏ và tính toán lại."
}
```

---

## 5. Yêu cầu Tiên quyết (Prerequisites)

Trước khi cài đặt và vận hành dự án, hãy đảm bảo máy tính đáp ứng các điều kiện sau:

1. **Python:** Phiên bản **3.10 trở lên** (khuyến nghị Python 3.11). Kiểm tra bằng lệnh `python --version`.
2. **Trình quản lý gói `pip`:** Phiên bản mới nhất (`python -m pip install --upgrade pip`).
3. **Khóa API Google Gemini (`GEMINI_API_KEY`):** Có thể tạo miễn phí tại [Google AI Studio](https://aistudio.google.com/apikey).
4. **Kết nối Internet ổn định:** Cần thiết để gọi Gemini API (`gemini-3.5-flash-lite`) và thực hiện tra cứu trực tuyến qua DuckDuckGo.
5. **Hệ điều hành:** Hỗ trợ đầy đủ trên Windows 10/11 (PowerShell), macOS và Linux.

---

## 6. Hướng dẫn Cài đặt & Cấu hình API Key từng bước

### Bước 1: Mở thư mục dự án và tạo môi trường ảo (Virtual Environment)

**Trên Windows (PowerShell):**
```powershell
cd d:\nhiemvu\15
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```
*(Lưu ý: Nếu PowerShell báo hạn chế chính sách thực thi script, chạy một lần lệnh `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser` rồi kích hoạt lại).*

**Trên macOS / Linux:**
```bash
cd /duong/dan/toi/du-an
python3 -m venv .venv
source .venv/bin/activate
```

### Bước 2: Cài đặt toàn bộ thư viện phụ thuộc

```powershell
pip install --upgrade pip
pip install -r requirements.txt
```

Các gói sẽ được cài đặt gồm: `google-genai`, `duckduckgo-search`, `streamlit`, `python-dotenv`, và `pandas`.

### Bước 3: Thiết lập khóa API Gemini (`.env`)

1. Truy cập [Google AI Studio — API Keys](https://aistudio.google.com/apikey), đăng nhập tài khoản Google và chọn **Create API key**.
2. Sao chép tệp mẫu `.env.example` thành tệp `.env`:

**Trên Windows (PowerShell):**
```powershell
Copy-Item .env.example .env
```

**Trên macOS / Linux:**
```bash
cp .env.example .env
```

3. Mở tệp `.env` và dán khóa API thực tế của bạn:

```env
GEMINI_API_KEY=AIzaSy_khoa_api_thuc_te_cua_ban
GEMINI_MODEL=gemini-3.5-flash-lite
GEMINI_TEMPERATURE=0.4
MAX_BUDGET_CORRECTION_ATTEMPTS=3
MAX_AGENT_STEPS=15
MAX_SEARCH_RESULTS=5
```

> **Lưu ý bảo mật:** Không bao giờ đưa tệp `.env` chứa khóa API thật lên kho lưu trữ công khai (GitHub/GitLab). Ngoài ra, ứng dụng cũng hỗ trợ nhập tạm khóa API trực tiếp ở thanh bên (Sidebar) để kiểm thử nhanh.

### Bước 4: Khởi chạy ứng dụng

```powershell
streamlit run app.py
```

Sau khi chạy lệnh trên, trình duyệt sẽ tự động mở bảng điều khiển tại địa chỉ mặc định: `http://localhost:8501`.

---

## 7. Hướng dẫn Sử dụng (Usage Guide)

1. **Kiểm tra trạng thái hệ thống ở thanh bên (Sidebar):**
   - Xác nhận thông báo màu xanh *"Đã phát hiện `GEMINI_API_KEY` từ tệp `.env` / môi trường"*.
   - Có thể điều chỉnh thanh trượt **Số vòng tự điều chỉnh ngân sách tối đa** (mặc định `3` vòng).
   - Bấm nút **Khôi phục kịch bản mẫu** bất kỳ lúc nào để nạp lại bộ thông số kiểm chứng vượt ngân sách mặc định.

2. **Nhập hoặc chỉnh sửa thông số chuyến đi:**
   - **Điểm đến du lịch:** Tên thành phố/khu du lịch (ví dụ: `Phú Quốc, Việt Nam`, `Đà Lạt, Việt Nam`, `Đà Nẵng - Hội An`).
   - **Số ngày & Số người:** Thiết lập thời lượng và quy mô đoàn.
   - **Ngân sách tối đa & Đơn vị tiền tệ:** Hỗ trợ `VND` và `USD`.
   - **Phong cách du lịch & Mong muốn ban đầu:** Mô tả trải nghiệm mong muốn (loại khách sạn, ẩm thực, điểm vui chơi).
   - **Ghi chú & Yêu cầu bổ sung:** Các ưu tiên đặc biệt (đi cùng gia đình, thích khám phá địa phương...).

3. **Khởi chạy và theo dõi trực tiếp:**
   - Nhấn nút **Khởi chạy TripBudget Agent**.
   - Quan sát hộp trạng thái trực tiếp ghi nhận từng bước theo thời gian thực: tra cứu DuckDuckGo -> kiểm toán lần 1 -> phát hiện vượt ngân sách -> tự điều chỉnh -> đạt ngân sách.

4. **Khám phá kết quả đầu ra:**
   - **Tổng quan Tối ưu Ngân sách:** Xem 4 chỉ số KPI (Ngân sách tối đa, Tổng chi phí cuối cùng, Ngân sách còn dư, Số vòng tự điều chỉnh), bảng và biểu đồ cột so sánh chi phí qua từng vòng kiểm toán, cùng bảng kê chi tiết từng hạng mục.
   - **Nhật ký Tư duy & Thực thi Công cụ của Agent:** Mở rộng khung `Nhật ký Tư duy & Thực thi Công cụ của Agent` để kiểm tra chi tiết từng lập luận, tham số gọi hàm và phản hồi JSON kỹ thuật của từng công cụ.
   - **Lịch trình Du lịch Chi tiết:** Đọc lịch trình đầy đủ từng ngày bằng tiếng Việt và nhấn **Tải xuống lịch trình chi tiết (.md)** để lưu trữ hoặc chia sẻ.

---

## 8. Kịch bản Kiểm thử & Xác minh (Verification Scenario)

Để kiểm chứng cơ chế **tự phát hiện vượt ngân sách và tự điều chỉnh (Budget Self-Correction Loop)**, biểu mẫu ứng dụng đã điền sẵn kịch bản chuẩn sau ngay khi mở trang:

### 8.1. Thông số Kịch bản Mẫu (Cố tình tạo xung đột ngân sách)
- **Điểm đến:** `Phú Quốc, Việt Nam`
- **Thời lượng:** `4 ngày` (3 đêm)
- **Số lượng hành khách:** `2 người`
- **Ngân sách tối đa:** `7.000.000 VNĐ`
- **Phong cách & Mong muốn ban đầu:** *"Nghỉ dưỡng resort 5 sao sát biển, thưởng thức hải sản cao cấp mỗi tối, trải nghiệm cáp treo Hòn Thơm, vui chơi VinWonders và Vinpearl Safari, thuê xe riêng đưa đón sân bay."*

### 8.2. Diễn biến Kỳ vọng của TripBudget Agent

| Giai đoạn | Hành động của Agent | Kết quả mong đợi trên Giao diện |
| :--- | :--- | :--- |
| **Bước 1 — Tra cứu thực tế** | Gọi `search_travel_info` 2–3 lần để tra cứu giá resort 5 sao Phú Quốc, giá vé VinWonders/Safari, cáp treo Hòn Thơm và chi phí ăn hải sản. | Xuất hiện các dòng nhật ký `Thực thi công cụ` và `Kết quả công cụ` kèm trích đoạn giá thị trường thực tế. |
| **Bước 2 — Kiểm toán Lần 1 (Vượt ngân sách)** | Lập Dự thảo 1 bám đúng mong muốn ban đầu (resort 5 sao ~2,5–3 triệu/đêm, combo vé + hải sản cao cấp) và gọi `calculate_total_cost`. | Tổng chi phí dự kiến rơi vào khoảng **12.000.000 – 16.000.000 VNĐ** (`> 7.000.000 VNĐ`). Hệ thống hiển thị cảnh báo màu vàng/cam **`Phát hiện vượt ngân sách — Tự điều chỉnh vòng 1/3`**. |
| **Bước 3 — Tự điều chỉnh & Tái kiểm toán** | Agent phân tích `top_expensive_items`, gọi `search_travel_info` tìm khách sạn 3 sao/homestay trung tâm Dương Đông giá ~600.000–800.000 VNĐ/đêm, thay nhà hàng cao cấp bằng quán hải sản chợ đêm/địa phương, giữ 1 hoạt động điểm nhấn (ví dụ cáp treo Hòn Thơm) kết hợp bãi biển miễn phí (Bãi Sao, Sunset Sanato/Chợ đêm), chuyển sang thuê xe máy thay xe riêng, rồi gọi lại `calculate_total_cost`. | Nếu vẫn hơi vượt, Agent tiếp tục **vòng 2/3** (hoặc **3/3**) tinh chỉnh tiếp cho đến khi hiển thị thẻ xanh **`Kiểm toán lần N — Đạt ngân sách`** với tổng chi phí **≤ 7.000.000 VNĐ**. |
| **Bước 4 — Xuất kết quả hoàn chỉnh** | Sinh lịch trình 4 ngày 3 đêm đầy đủ bằng tiếng Việt, ghi rõ các thay đổi tối ưu đã thực hiện và khớp 100% số liệu từ lần gọi `calculate_total_cost` cuối cùng. | Biểu đồ cột thể hiện rõ đường giảm chi phí từ **Lần 1 (vượt mức)** xuống **Lần cuối (nằm trong 7.000.000 VNĐ)**; nút tải tệp `.md` hoạt động chính xác. |

### 8.3. Tiêu chí Nghiệm thu Kiểm thử
- Agent bắt buộc gọi `search_travel_info` trước khi lập dự thảo.
- Agent gọi `calculate_total_cost` tối thiểu **2 lần** trong kịch bản mẫu (Lần 1 vượt ngân sách -> Lần cuối đạt ngân sách).
- Số liệu tổng chi phí trong lịch trình cuối cùng trùng khớp tuyệt đối với bảng kê của `calculate_total_cost`.
- Toàn bộ giao diện, nhật ký tư duy và lịch trình đầu ra đều hiển thị bằng tiếng Việt tự nhiên, không còn văn bản tiếng Anh thừa ở phần người dùng.

---

## 9. Xử lý Sự cố Thường gặp (Troubleshooting)

| Sự cố | Nguyên nhân phổ biến | Cách khắc phục |
| :--- | :--- | :--- |
| Báo lỗi *"Chưa cấu hình GEMINI_API_KEY hợp lệ"* | Chưa tạo tệp `.env` hoặc chưa thay giá trị mẫu `your_gemini_api_key_here`. | Tạo tệp `.env` từ `.env.example` và điền khóa API thật, hoặc dán tạm khóa vào ô cấu hình trên thanh bên (Sidebar). |
| `search_travel_info` trả về trạng thái lỗi mạng/giới hạn truy vấn | DuckDuckGo tạm giới hạn tần suất (rate limit) hoặc mạng chặn kết nối. | Đợi vài giây rồi thử lại; lưu ý Agent vẫn có cơ chế xử lý an toàn và không bị sập ứng dụng. |
| Lỗi `ModuleNotFoundError` khi chạy `streamlit run app.py` | Chưa kích hoạt môi trường ảo `.venv` hoặc chưa cài đủ `requirements.txt`. | Kích hoạt `.venv` và chạy lại `pip install -r requirements.txt`. |
| Lỗi vượt hạn mức gọi API Gemini (`429 Resource Exhausted`) | Tài khoản API miễn phí chạm giới hạn số yêu cầu mỗi phút (RPM). | Chờ khoảng 60 giây rồi khởi chạy lại phiên lập kế hoạch. |
