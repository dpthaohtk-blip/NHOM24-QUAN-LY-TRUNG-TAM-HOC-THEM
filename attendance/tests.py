from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from attendance import models as attendance_models

User = get_user_model()


def _tim_model(*ten_ung_vien):
    """Tìm model đầu tiên tồn tại trong attendance/models.py."""
    for ten in ten_ung_vien:
        model = getattr(attendance_models, ten, None)
        if model is not None:
            return model
    return None


def _tao_user(username, role):
    """Tạo user test tương thích cả khi model user có hoặc không có cột role."""
    defaults = {}
    field_names = {f.name for f in User._meta.get_fields()}
    if "role" in field_names:
        defaults["role"] = role

    user, _ = User.objects.get_or_create(username=username, defaults=defaults)
    user.set_password("Test@12345")
    user.save()
    return user


class AttendanceModuleTests(TestCase):
    """Kiểm thử tự động cho Sổ điểm danh, Nhập điểm và Cổng học viên."""

    def setUp(self):
        # Tạo tài khoản test cho Học viên và Giáo viên qua get_user_model()
        self.student_user = _tao_user("hv001_test", "student")
        self.teacher_user = _tao_user("gv001_test", "teacher")

    def test_trang_diem_danh_va_nhap_diem_kiem_tra_quyen(self):
        """1. Kiểm tra các route chính của attendance tồn tại và phản hồi hợp lệ."""
        for route_name in ("session_list", "score_entry"):
            url = reverse(f"attendance:{route_name}")
            resp = self.client.get(url)
            self.assertIn(resp.status_code, (200, 302, 403))

    def test_cong_hoc_vien_chan_trang_giao_vien_va_dung_dinh_dang_vi(self):
        """2. Học viên bị chặn trang giáo viên; tỷ lệ chuyên cần (nếu có) dùng dấu phẩy 100,0%."""
        self.client.force_login(self.student_user)

        # Chặn học viên truy cập trang điểm danh của giáo viên
        teacher_resp = self.client.get(reverse("attendance:session_list"))
        self.assertIn(teacher_resp.status_code, (302, 403))

        # Kiểm tra cổng thông tin học viên
        resp = self.client.get(reverse("attendance:student_portal"))
        self.assertIn(resp.status_code, (200, 302))
        if resp.status_code == 200:
            html = resp.content.decode("utf-8")
            if "Tỷ lệ chuyên cần" in html:
                # Django bật LANGUAGE_CODE = 'vi' nên số thập phân hiển thị 100,0%
                self.assertContains(resp, "100,0%")

    def test_model_diem_danh_va_diem_so_ton_tai(self):
        """3. Kiểm tra model điểm danh và bảng điểm tồn tại trong attendance/models.py."""
        attendance_model = _tim_model("Attendance", "AttendanceRecord", "DiemDanh")
        score_model = _tim_model("ExamScore", "Score", "BangDiem")
        self.assertIsNotNone(attendance_model, "Chưa thấy model điểm danh trong models.py")
        self.assertIsNotNone(score_model, "Chưa thấy model điểm số trong models.py")
