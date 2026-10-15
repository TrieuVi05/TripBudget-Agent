# Hướng dẫn Đóng góp (Contributing Guide) — TripBudget Agent

Cảm ơn bạn đã quan tâm và đóng góp cho **TripBudget Agent**. Để giữ mã nguồn sạch, ổn định và dễ bảo trì, vui lòng tuân thủ các quy ước dưới đây.

## 1. Quy ước Ngôn ngữ & Mã nguồn

- **Định danh mã nguồn (Tiếng Anh chuẩn):** Tên thư mục, tệp, lớp, hàm, biến và khóa JSON dùng tiếng Anh theo chuẩn PEP 8 (`snake_case` cho hàm/biến, `PascalCase` cho lớp).
- **Bản địa hóa (100% Tiếng Việt chuyên nghiệp):** Toàn bộ giao diện người dùng (Streamlit), thông báo lỗi, nhật ký tư duy/công cụ của Agent, chú thích mã nguồn (docstrings/comments) và tài liệu hướng dẫn phải viết bằng tiếng Việt tự nhiên, rõ ràng.

## 2. Quy trình Đóng góp

1. Tạo nhánh mới từ `main` với tiền tố rõ ràng (`feat/...`, `fix/...`, `refactor/...`, `docs/...`, `test/...`).
2. Viết hoặc cập nhật kiểm thử đơn vị trong thư mục `tests/` cho mọi thay đổi logic.
3. Chạy kiểm tra cú pháp và toàn bộ bộ kiểm thử trước khi tạo commit:
   ```powershell
   python -m compileall -q app.py config core tools ui tests
   python -m unittest discover -s tests -v
   ```
4. Không bao giờ đưa tệp `.env` hoặc khóa API thật lên Git (luôn kiểm tra `git status` trước khi `git push`).

## 3. Quy ước Thông điệp Commit (Conventional Commits)

- `feat(<phạm vi>): mô tả tính năng mới`
- `fix(<phạm vi>): mô tả lỗi đã khắc phục`
- `refactor(<phạm vi>): tái cấu trúc không làm thay đổi hành vi`
- `test(<phạm vi>): bổ sung hoặc cập nhật kiểm thử`
- `docs: cập nhật tài liệu hướng dẫn`
- `ci: cập nhật quy trình kiểm thử tự động`
