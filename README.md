# HỆ THỐNG QUẢN LÝ TRUNG TÂM HỌC THÊM — NHÓM 24

## Giới thiệu

- Nhóm: 24
- Đề tài: Hệ thống quản lý trung tâm học thêm.
- Mô tả: Hệ thống được xây dựng nhằm hỗ trợ công tác quản lý và tổ chức hoạt động dạy học tại các trung tâm học thêm. Phần mềm hỗ trợ quản trị viên, nhân viên, giáo viên và học viên thực hiện các nghiệp vụ phù hợp với từng vai trò. Hệ thống cung cấp các chức năng quản lý học viên, giáo viên, môn học, phòng học, lớp học, ghi danh, lịch học, điểm danh và kết quả học tập. Bên cạnh đó, hệ thống hỗ trợ quản lý học phí, công nợ, tính lương giáo viên và thống kê báo cáo nhằm nâng cao hiệu quả quản lý trung tâm.
- Công nghệ: Python, Django, SQLite, HTML, CSS, JavaScript, Chart.js.
- Công cụ quản lý dự án: Git, GitHub, Jira.
- Link Jira: https://dpthaohtk-1796812391690.atlassian.net/jira/software/projects/QLTTHT/boards/2/backlog
- Link website: https://nhom24ttht.pythonanywhere.com/

## Cài đặt và chạy

1. Yêu cầu:

   - Python 3.13 (khuyến nghị).
   - Django 6.1.4.
   - Hệ quản trị cơ sở dữ liệu SQLite.
   - Git.
   - Trình duyệt web Chrome, Edge hoặc Firefox.

2. Cài thư viện:

   - Clone dự án về máy:

   ```bash
   git clone https://github.com/dpthaohtk-blip/NHOM24-QUAN-LY-TRUNG-TAM-HOC-THEM.git
   cd NHOM24-QUAN-LY-TRUNG-TAM-HOC-THEM
   ```

   - Tạo môi trường ảo:

   ```bash
   python -m venv venv
   ```

   - Kích hoạt môi trường ảo trên Windows (Git Bash):

   ```bash
   source venv/Scripts/activate
   ```

   - Cài đặt các thư viện cần thiết:

   ```bash
   pip install -r requirements.txt
   ```

3. Tạo cơ sở dữ liệu:

   - Hệ thống sử dụng SQLite và Django ORM để quản lý cơ sở dữ liệu.
   - Không cần chạy file SQL thủ công.
   - Thực hiện lệnh sau để khởi tạo cơ sở dữ liệu:

   ```bash
   python manage.py migrate
   ```

   - Tạo tài khoản quản trị viên:

   ```bash
   python manage.py createsuperuser
   ```

4. Chạy chương trình:

   - Kiểm tra cấu hình dự án:

   ```bash
   python manage.py check
   ```

   - Chạy bộ kiểm thử tự động toàn hệ thống:

   ```bash
   python manage.py test
   ```

   - Khởi động máy chủ phát triển:

   ```bash
   python manage.py runserver
   ```

   - Truy cập ứng dụng tại: http://127.0.0.1:8000/

5. Tài khoản dùng thử:

   - Tên đăng nhập: Tài khoản quản trị viên đã tạo ở bước 3.
   - Mật khẩu: Mật khẩu được thiết lập khi tạo tài khoản.
   - Vai trò: Quản trị viên (Admin/Superuser).

## Thành viên

| Mã SV | Họ và tên | GitHub | Email commit | Vai trò |
|-------|-----------|--------|--------------|---------|
| 25S1020097 | Đặng Phương Thảo |dpthaohtk-blip | dpthaohtk@gmail.com | Nhóm trưởng |
| 25S1020008 | Nguyễn Thúy Anh | thuyanh14022007-png | thuyanh14022007@gmail.com | Thành viên |
| 25S1020094 | Trần Xuân Minh Tâm | tranxuanminh777-dev | tranxuanminh777@gmail.com | Thành viên |
| 25S1020024 | Trần Thị Mỹ Duyên | duyentranthimy45-a11y | duyentranthimy45@gmail.com | Thành viên |
| 25S1020103 | Ngô Thị Anh Thơ | atho46596 | atho46596@gmail.com | Thành viên |
| 25S1020050 | Trần Thị Khánh Huyền | khanhhuyenht66-dev | khanh.huyenht66@gmail.com | Thành viên |

## Phân công và đóng góp

| Mã SV | Họ và tên | Nhiệm vụ chính | PR tiêu biểu | Đóng góp (%) |
|-------|-----------|----------------|--------------|--------------|
|25S1020097 | Đặng Phương Thảo | QLTTHT-1: Xác định mục tiêu và phạm vi dự án<br>QLTTHT-3: Xây dựng Product Backlog<br>QLTTHT-17: Xây dựng thuật toán tự động sinh lịch học và kiểm thử xung đột<br>QLTTHT-24: Tham gia tích hợp và hoàn thiện giao diện sinh lịch học<br>QLTTHT-37: Hoàn thiện nghiệp vụ điểm danh<br>Thiết kế và đồng bộ giao diện toàn hệ thống; hỗ trợ hoàn thiện phân quyền, bảo mật, quản lý hóa đơn và công nợ; bổ sung Unit Test, Review Pull Request, xử lý Merge Conflict và tích hợp mã nguồn. |#4, #7, #8, #9, #58, #66, #67, #68, #69, #70, #71,#72 | 100% |
| 25S1020008 | Nguyễn Thúy Anh | Xây dựng khung hệ thống (`config`), phân hệ Xác thực & Phân quyền RBAC 4 vai trò (`user_accounts`) và trang Quản lý tài khoản Admin (tạo mới, đổi quyền, khóa/mở khóa, xóa); tích hợp liên phân hệ, phát triển Hồ sơ & Thu nhập Giáo viên (`TeacherProfile`), giao diện tự động sinh lịch học & đổi lịch dạy bù; hoàn thiện miễn giảm học phí, nội dung buổi học, xuất báo cáo CSV, biên lai VietQR, kiểm thử tự động & triển khai website lên PythonAnywhere. | #5, #11, #27, #42, #49, #50, #51, #52, #53, #54, #56, #59, #60 | 100% |
| 25S1020094 | Trần Xuân Minh Tâm | QLTTHT-5: Thiết kế sơ đồ kiến trúc tổng thể<br>QLTTHT-11: Thiết lập cơ sở dữ liệu và kết nối thử<br>QLTTHT-13: Kiểm tra mức độ sẵn sàng Sprint 1<br>QLTTHT-15: Quản lý danh mục cơ bản và hồ sơ học viên<br>QLTTHT-26: Hiển thị tình trạng học phí theo lớp<br>QLTTHT-40: Hoàn thiện quản lý công nợ<br>Bổ sung Unit Test, sửa lỗi và cập nhật tài liệu dự án | #3, #6, #12, #43, #44, #45, #75, #76 | 100% |
| 25S1020024 | Trần Thị Mỹ Duyên | Lập trình tính năng Sinh hóa đơn học phí tự động (Invoice) hàng tháng và ghi nhận trạng thái thanh toán (Payment) của học viên<br>Lập trình chức năng Tính lương giáo viên (TeacherPayroll): Tự động tổng hợp số buổi đã dạy nhân với đơn giá để ra lương tháng cho giáo viên<br>Xây dựng trang Dashboard tổng quan cho Admin, tích hợp thư viện biểu đồ (như Chart.js) để thống kê doanh thu, số học viên mới và tỷ lệ đi học chuyên cần<br>Tối ưu hóa truy vấn SQL cơ bản (select_related, prefetch_related) và tổng hợp kiểm thử toàn hệ thống<br>Tính năng Trang học phí cá nhân cho học viên.| #10, #13, #30, #31, #32, #33, #34, #35, #46, #57 | 100% |
| 25S1020103 | Ngô Thị Anh Thơ | Thiết kế CSDL và sơ đồ ERD , khởi tạo cấu trúc Frontend và backend, sổ điểm danh , nhập điểm và cổng thông tin học viên, hiển thị lịch học, lớp học, hoàn thiện tính toàn vẹn hóa đơn | #1, #2,  #36, #37, #47, #48, #55, #61 – #65, #73, #74 | 100% |
| 25S1020050 | Trần Thị Khánh Huyền | Xử lý việc mở lớp học và đưa học viên vào học (ghi danh, bảo lưu, chuyển lớp)<br>Bổ sung chức năng học lại sau bảo lưu, chặn chuyển lớp sai trạng thái<br>Viết Unit Test cho ghi danh và thuật toán xếp lịch | #15, #79, #80, #81 | 100%  |

Ghi chú: [Bổ sung các trường hợp lịch sử commit không thể hiện đúng người thực hiện công việc. Nếu không có thì ghi "Không có".]

---

## Các phân hệ chức năng chính

### 1. Xác thực và phân quyền (`user_accounts`)

- Đăng nhập, đăng xuất và đổi mật khẩu.
- Phân quyền `@role_required` theo 4 vai trò:
  - Quản trị viên (Admin).
  - Nhân viên (Staff).
  - Giáo viên (Teacher).
  - Học viên (Student).
- Quản lý danh sách tài khoản người dùng.
- Cấp và thay đổi vai trò người dùng dành riêng cho quản trị viên.

### 2. Quản lý danh mục và hồ sơ học viên (`catalog`)

- Thêm, sửa, xóa và xem danh sách môn học (`Subject`).
- Quản lý phòng học (`Room`), sức chứa tối đa và ghi chú thiết bị.
- Quản lý hồ sơ học viên (`StudentProfile`), thông tin cá nhân, thông tin phụ huynh và tài khoản liên kết.
- Tìm kiếm học viên theo nhiều trường thông tin.
- Lọc danh sách học viên theo trường học và khối lớp.

### 3. Quản lý lớp học và ghi danh (`catalog`)

- Thêm, sửa, xóa và xem danh sách lớp học (`CourseClass`).
- Liên kết lớp học với môn học, phòng học, giáo viên và mức học phí.
- Quản lý ghi danh học viên (`Enrollment`).
- Tự động kiểm tra và ngăn ghi danh vượt quá sức chứa phòng học.
- Hỗ trợ chuyển lớp và bảo lưu.

### 4. Quản lý lịch học và kiểm tra trùng lịch (`attendance`)

- Tự động sinh danh sách các buổi học (`LessonSession`) theo khoảng thời gian và các thứ trong tuần.
- Kiểm tra trùng lịch phòng học.
- Kiểm tra trùng lịch giảng dạy của giáo viên.
- Cảnh báo khi có các khung giờ giao nhau.
- Hỗ trợ xếp lịch dạy bù.
- Hỗ trợ thay đổi phòng học hoặc giáo viên cho từng buổi học.
- Tích hợp chức năng tự động sinh lịch học tại `backend/tu_dong_sinh_lich.py`.

### 5. Điểm danh, nhập điểm và cổng thông tin học viên (`attendance`)

- Điểm danh học viên theo từng buổi học.
- Quản lý trạng thái có mặt, vắng, đi muộn và ghi chú.
- Nhập bảng điểm định kỳ hàng loạt cho cả lớp (`ExamScore`).
- Tra cứu thời khóa biểu.
- Tra cứu kết quả học tập.
- Theo dõi tỷ lệ chuyên cần.
- Cung cấp cổng thông tin cá nhân cho học viên và phụ huynh.

### 6. Quản lý tài chính và thống kê (`finance`)

- Sinh hóa đơn học phí tự động theo tháng từ danh sách ghi danh thực tế.
- Ghi nhận thanh toán bằng tiền mặt hoặc chuyển khoản.
- Theo dõi tổng học phí phải thu, số tiền đã thu và số tiền còn nợ.
- Quản lý trạng thái thanh toán học phí.
- Cảnh báo học viên quá hạn đóng học phí.
- Thống kê số lượng học viên và tổng số tiền quá hạn.
- Lọc danh sách học viên còn nợ theo lớp học, kỳ thu và trạng thái.
- Định dạng tiền tệ theo chuẩn Việt Nam.
- Hỗ trợ in biên lai thanh toán và xuất báo cáo CSV.
- Tính lương giáo viên dựa trên số buổi giảng dạy thực tế trong tháng.
- Thống kê doanh thu, công nợ, quỹ lương, số lượng học viên mới và tỷ lệ chuyên cần.
- Trực quan hóa dữ liệu bằng biểu đồ Chart.js.
- Tối ưu truy vấn SQL bằng `select_related` và `prefetch_related`.

---

## Kiểm thử hệ thống

### 1. Kiểm tra cấu hình dự án

```bash
python manage.py check
```

### 2. Kiểm thử toàn bộ hệ thống

```bash
python manage.py test
```

### 3. Kiểm thử phân hệ điểm danh và cổng học viên

```bash
python manage.py test attendance
```

Phạm vi kiểm thử:

- Sổ điểm danh.
- Nhập điểm học viên.
- Liên kết buổi học (`TCM-18`, `TCM-23`).
- Kiểm tra trùng phòng học.
- Kiểm tra trùng lịch giáo viên.
- Cổng thông tin học viên.

Ghi chú: Chạy `python manage.py test attendance` trước khi mở Pull Request cho phân hệ điểm danh.

### 4. Kiểm thử phân hệ tài chính

```bash
python manage.py test finance
```

Các nội dung cần kiểm tra:

- Sinh hóa đơn học phí.
- Ghi nhận thanh toán.
- Kiểm tra tính toàn vẹn dữ liệu hóa đơn.
- Kiểm tra số tiền thanh toán.
- Kiểm tra trạng thái công nợ.
- Kiểm tra cảnh báo quá hạn đóng học phí.
- Kiểm tra chức năng lọc danh sách học viên còn nợ.
- Kiểm tra định dạng tiền tệ.
- Kiểm tra xuất báo cáo CSV.

---

## Tính toàn vẹn dữ liệu hóa đơn (`QLTTHT-39`)

### 1. Hóa đơn (`Invoice`)

- Sử dụng `UniqueConstraint` để ngăn trùng hóa đơn theo tổ hợp `(student_code, course_class, billing_month)`.
- Sử dụng `CheckConstraint` để đảm bảo các điều kiện:
  - `tuition_fee >= 0`.
  - `discount >= 0`.
  - `discount <= tuition_fee`.
  - `total_amount >= 0`.
  - `paid_amount >= 0`.
- Tự động tính lại `total_amount` và `status` khi cập nhật dữ liệu, kể cả khi sử dụng `update_fields`.

### 2. Thanh toán (`Payment`)

- Sử dụng `on_delete=PROTECT` để ngăn xóa hóa đơn đã phát sinh thanh toán.
- Sử dụng `CheckConstraint` để đảm bảo `amount > 0`.
- Kiểm tra tổng số tiền thanh toán thực tế bằng `select_for_update()` nhằm ngăn ghi nhận số tiền vượt quá khoản phải thu.

### 3. Django Admin

Các trường dữ liệu tự động tính toán được thiết lập ở chế độ chỉ đọc (`readonly_fields`):

- `total_amount`: Tổng số tiền phải thu.
- `paid_amount`: Tổng số tiền đã thanh toán.
- `status`: Trạng thái hóa đơn.
- `created_at`: Thời gian tạo hóa đơn.

---

## Ghi chú các file prototype cũ

Các file và thư mục dưới đây được lưu trữ trong quá trình phát triển dự án và không sử dụng để chạy website chính.

| File/Thư mục | Mô tả |
|---|---|
| `backend/app.py` | Bản prototype Flask/SQLite ban đầu. |
| `backend/models.py` | Mô hình dữ liệu của phiên bản prototype ban đầu. |
| `frontend/index.html` | Giao diện prototype ban đầu, đã chuyển sang ứng dụng Django `attendance`. |
| `backend/server.js` | Stub Node.js được khởi tạo từ Sprint 0 (`TCM-10`), hiện không còn sử dụng. |
| `backend/legacy_fastapi/` | Mã kết nối FastAPI cũ đã được lưu trữ. |
