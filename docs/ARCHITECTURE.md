# Kiến trúc hệ thống — Quản lý lớp học thêm (TCM-5)

## 1. Mô hình kiến trúc tổng thể
- **Mô hình:** **Client–Server tách biệt Frontend và Backend giao tiếp qua RESTful API**, kết hợp **Backend Monolithic phân tầng** (`Router/Controller` - `Service` - `Repository`).
- **Cách giao tiếp giữa các thành phần:**
  - **Frontend (Client):** Hiển thị giao diện cho các vai trò (`ADMIN`, `TEACHER`, `STUDENT`/`PARENT`), gửi request HTTP/HTTPS (`JSON`) tới Backend kèm token xác thực (`Bearer Token`).
  - **Backend (Server):** Xác thực & phân quyền, kiểm tra dữ liệu đầu vào, xử lý logic nghiệp vụ (kiểm tra trùng lịch, tính/cập nhật học phí, điểm danh) và giao tiếp Database.
  - **Database:** Lưu trữ dữ liệu quan hệ (tài khoản, lớp học, lịch học, buổi học/điểm danh, hóa đơn học phí, lịch sử thanh toán).
  - **Dịch vụ bên thứ 3 (nếu có):** Gửi email/thông báo nhắc lịch hoặc cổng thanh toán/QR đối soát học phí.

```mermaid
flowchart LR
  User["Người dùng (Admin / GV / HV)"] <--> FE["Frontend (React)"]
  FE <-->|"HTTP/HTTPS JSON + Token"| BE["Backend (FastAPI RESTful API)"]
  BE <-->|"SQL / ORM"| DB[("SQL Server")]
  BE -.->|"Tùy chọn: Email / Thanh toán"| ThirdParty["Dịch vụ bên thứ 3"]
```

## 2. Luồng dữ liệu chính

### A. Đăng nhập & Phân quyền
1. Người dùng nhập thông tin đăng nhập trên **FE** -> gửi `POST /api/v1/auth/login`.
2. **BE** đối chiếu tài khoản/mật khẩu trong **DB**, kiểm tra trạng thái tài khoản (`active` / `locked`) và vai trò (`ADMIN`, `TEACHER`, `STUDENT` / `PARENT`).
3. **BE** trả về token và thông tin vai trò; **FE** lưu token và điều hướng giao diện theo quyền.
4. Các request tiếp theo từ **FE** đều gửi kèm token (`Authorization: Bearer <token>`) để **BE** xác thực và kiểm tra quyền truy cập.

### B. Quản lý lớp & Lịch học
1. **Admin/Giáo viên** tạo lớp hoặc lịch học trên **FE** -> gửi `POST /api/v1/classes` hoặc `POST /api/v1/schedules`.
2. **BE** kiểm tra quy tắc nghiệp vụ và xung đột lịch (trùng khung giờ, giáo viên hoặc phòng học nếu có) -> lưu vào **DB** (`classes`, `schedules`, `enrollments`).
3. Khi xem lịch, **FE** gọi `GET /api/v1/schedules` -> **BE** lọc theo vai trò/lớp và trả danh sách lịch về **FE**.

### C. Điểm danh
1. Giáo viên mở buổi học trên **FE** -> gọi `GET /api/v1/sessions/{sessionId}/attendance` lấy danh sách học viên.
2. Giáo viên chọn trạng thái (`PRESENT`, `ABSENT`, `LATE`, `EXCUSED`) và ghi chú -> gửi `PUT /api/v1/sessions/{sessionId}/attendance`.
3. **BE** lưu hoặc cập nhật bản ghi điểm danh vào **DB** (`attendance_records`) và trả về kết quả tổng hợp sĩ số.

### D. Quản lý học phí
1. Hệ thống hoặc **Admin** tạo khoản thu/hóa đơn học phí -> lưu vào **DB** (`tuition_invoices` với trạng thái ban đầu `UNPAID`).
2. Khi ghi nhận thanh toán (thủ công hoặc webhook từ dịch vụ bên thứ 3) -> **BE** cập nhật số tiền đã thu, trạng thái hóa đơn (`PARTIAL`, `PAID`, `OVERDUE`) và ghi log giao dịch vào `payment_transactions`.

---

## 3. Tech Stack & Quy ước đặt tên

### Tech Stack
- **Frontend:** React
- **Backend:** Python FastAPI
- **Database:** SQL Server
- **Công cụ làm việc:** GitHub, Jira

### Quy ước đặt tên API (RESTful)
- **Prefix:** `/api/v1/...`
- **Đường dẫn:** Chữ thường, danh từ số nhiều, dùng dấu gạch ngang (`kebab-case`):
  - `/api/v1/auth/login`
  - `/api/v1/classes`
  - `/api/v1/schedules`
  - `/api/v1/sessions/{sessionId}/attendance`
  - `/api/v1/tuition-invoices`
- **HTTP Method chuẩn:** `GET` (đọc), `POST` (tạo mới), `PUT`/`PATCH` (cập nhật), `DELETE` (xóa/hủy).
- **Trường dữ liệu JSON:** Dùng `camelCase` (ví dụ: `classId`, `studentName`, `startDate`).

### Quy ước đặt tên Database
- **Tên bảng:** Chữ thường, số nhiều, dùng `snake_case` (ví dụ: `users`, `classes`, `schedules`, `enrollments`, `attendance_records`, `tuition_invoices`, `payment_transactions`).
- **Tên cột:** Chữ thường, `snake_case`; khóa chính `id`; khóa ngoại `<tên_bảng_số_ít>_id` (ví dụ: `class_id`, `student_id`).

---

## 4. Cấu trúc thư mục dự án
```text
quan-ly-lop-hoc-them/
├── frontend/
│   └── src/
│       ├── components/
│       ├── pages/
│       ├── services/
│       └── utils/
├── backend/
│   └── app/
│       ├── api/
│       ├── core/
│       ├── models/
│       ├── schemas/
│       ├── services/
│       └── repositories/
└── docs/
    └── ARCHITECTURE.md
```
