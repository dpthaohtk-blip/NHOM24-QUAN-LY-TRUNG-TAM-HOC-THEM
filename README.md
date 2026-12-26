# HỆ THỐNG QUẢN LÝ TRUNG TÂM HỌC THÊM — NHÓM 24

Ứng dụng Web quản lý toàn diện hoạt động dạy và học tại trung tâm học thêm, xây dựng trên nền tảng **Python / Django** và tích hợp biểu đồ trực quan **Chart.js**.

## 1. Các phân hệ chức năng chính
1. **Xác thực & Phân quyền (`user_accounts`):**
   - Đăng nhập, Đăng xuất, Đổi mật khẩu an toàn.
   - Phân quyền `@role_required` theo 4 vai trò: **Admin**, **Staff**, **Teacher**, **Student**.
   - Trang quản lý danh sách tài khoản và cấp/đổi vai trò dành riêng cho Admin.
2. **Quản lý Danh mục & Hồ sơ Học viên (`catalog`):**
   - CRUD Môn học (`Subject`), Phòng học (`Room` kèm sức chứa & ghi chú thiết bị), Hồ sơ học viên (`StudentProfile` kèm thông tin phụ huynh & tài khoản liên kết).
   - Tìm kiếm từ khóa đa trường và lọc học viên theo trường học, khối lớp.
3. **Quản lý Lớp học & Ghi danh (`catalog`):**
   - CRUD Lớp học (`CourseClass`) gắn môn học, phòng học, giáo viên và mức học phí khóa học.
   - Ghi danh học viên (`Enrollment`) tự động kiểm tra và chặn vượt quá sức chứa phòng học; hỗ trợ **Chuyển lớp** và **Bảo lưu**.
4. **Tự động sinh Lịch học, Đổi lịch dạy bù & Kiểm tra trùng lịch (`attendance` + `backend/tu_dong_sinh_lich.py`):**
   - Tự động sinh danh sách các buổi học (`LessonSession`) theo khoảng ngày và các thứ trong tuần.
   - Cảnh báo tức thời khi trùng phòng học hoặc trùng giáo viên ở khung giờ giao nhau.
   - Xếp lịch dạy bù, đổi phòng hoặc đổi giáo viên cho từng buổi học cụ thể.
5. **Sổ Điểm danh, Nhập điểm & Cổng thông tin Học viên (`attendance`):**
   - Điểm danh nhanh theo buổi (`Có mặt`, `Vắng`, `Đi muộn` kèm ghi chú).
   - Nhập bảng điểm định kỳ hàng loạt cho cả lớp (`ExamScore`).
   - Cổng thông tin cá nhân cho Học viên/Phụ huynh xem Thời khóa biểu, Điểm kiểm tra và Tỷ lệ chuyên cần.
6. **Quản lý Tài chính & Dashboard Thống kê (`finance`):**
   - Sinh hóa đơn học phí tự động theo tháng từ danh sách ghi danh thực tế và ghi nhận thanh toán (`Tiền mặt` / `Chuyển khoản`).
   - Tính lương giáo viên tự động tổng hợp từ số buổi dạy thực tế trong tháng.
   - Dashboard thống kê doanh thu, công nợ, quỹ lương, số học viên mới, tỷ lệ chuyên cần và biểu đồ cột **Chart.js**; tối ưu truy vấn SQL với `select_related` / `prefetch_related`.

## 2. Hướng dẫn cài đặt và chạy dự án (Local)

```bash
# 1. Clone dự án về máy
git clone https://github.com/dpthaohtk-blip/NHOM24-QUAN-LY-TRUNG-TAM-HOC-THEM.git
cd NHOM24-QUAN-LY-TRUNG-TAM-HOC-THEM

# 2. Tạo và kích hoạt môi trường ảo (khuyến nghị Python 3.11+)
python -m venv venv
source venv/Scripts/activate   # Trên Windows (Git Bash)

# 3. Cài đặt thư viện
pip install -r requirements.txt

# 4. Khởi tạo cơ sở dữ liệu và tài khoản Quản trị viên
python manage.py migrate
python manage.py createsuperuser

# 5. Chạy bộ kiểm thử tự động toàn hệ thống
python manage.py test

# 6. Khởi động máy chủ phát triển
python manage.py runserver
```

Truy cập ứng dụng tại: **http://127.0.0.1:8000/**
## Module Điểm danh & Cổng học viên (`attendance`)

- Kiểm tra cấu hình dự án: `python manage.py check`
- Chạy bộ test của module: `python manage.py test attendance`
- Phạm vi chính: sổ điểm danh, nhập điểm, liên kết buổi học (`TCM-18`, `TCM-23`), kiểm tra trùng phòng/GV và cổng thông tin học viên.
- Ghi chú: Chạy `python manage.py test attendance` trước khi mở PR cho module điểm danh.


## 3. Tính toàn vẹn dữ liệu hóa đơn (`QLTTHT-39`)

- **`Invoice`:** Ràng buộc `UniqueConstraint` chống trùng hóa đơn theo `(student_code, course_class, billing_month)`; `CheckConstraint` chặn `tuition_fee < 0`, `discount < 0`, `discount > tuition_fee`, `total_amount < 0`, `paid_amount < 0`; tự tính lại `total_amount` và `status` cả khi dùng `update_fields`.
- **`Payment`:** `on_delete=PROTECT` không cho xóa hóa đơn đã phát sinh thanh toán; `CheckConstraint` chặn `amount <= 0`; kiểm tra tổng `Payment` thực tế dưới `select_for_update()` để ngăn thu vượt.
- **Django Admin:** Các trường tự tính (`total_amount`, `paid_amount`, `status`, `created_at`) được đặt ở chế độ chỉ đọc (`readonly_fields`).
- **Chạy kiểm thử phân hệ tài chính:** `python manage.py test finance`

## 4. Ghi chú các file prototype cũ (không chạy trên web chính)

- `backend/app.py`, `backend/models.py`, `frontend/index.html`: bản prototype Flask/SQLite ban đầu (đã chuyển sang app Django `attendance`).
- `backend/server.js`: stub Node.js khởi tạo từ Sprint 0 (`TCM-10`), không còn sử dụng.
- `backend/legacy_fastapi/`: mã kết nối FastAPI cũ đã được lưu trữ.
