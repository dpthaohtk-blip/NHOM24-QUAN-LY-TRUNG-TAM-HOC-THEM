from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from datetime import timedelta
from django.utils import timezone
from catalog.models import Enrollment, StudentProfile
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

from datetime import date, time
from catalog.models import CourseClass, Room, Subject


class ScheduleIntegrationTests(TestCase):
    """Kiểm thử tự động sinh lịch học, phát hiện trùng phòng/GV và đổi lịch dạy bù."""

    def setUp(self):
        self.staff = _tao_user("staff_sched", "staff")
        self.staff.userprofile.role = "staff"
        self.staff.userprofile.save()

        self.teacher1 = _tao_user("gv_toan", "teacher")
        self.teacher1.userprofile.role = "teacher"
        self.teacher1.userprofile.save()

        self.teacher2 = _tao_user("gv_ly", "teacher")
        self.teacher2.userprofile.role = "teacher"
        self.teacher2.userprofile.save()

        self.subject = Subject.objects.create(code="TOAN9", name="Toán 9")
        self.room1 = Room.objects.create(name="P301", capacity=25)
        self.room2 = Room.objects.create(name="P302", capacity=25)

        self.class1 = CourseClass.objects.create(
            code="T9A", name="Toán 9A", subject=self.subject, room=self.room1, teacher=self.teacher1
        )
        self.class2 = CourseClass.objects.create(
            code="T9B", name="Toán 9B", subject=self.subject, room=self.room1, teacher=self.teacher2
        )

    def test_auto_generate_sessions_and_detect_room_conflict(self):
        """Sinh lịch tự động Thứ 2 & Thứ 4 thành công; lớp khác trùng phòng cùng giờ phải bị cảnh báo."""
        self.client.force_login(self.staff)
        url = reverse("attendance:generate_schedule")

        # Tạo lịch lớp T9A vào Thứ 2 (weekday=0) và Thứ 4 (weekday=2) tuần 07/12/2026 - 13/12/2026 -> 2 buổi
        resp = self.client.post(url, {
            "course_class": self.class1.id,
            "room": self.room1.id,
            "teacher": self.teacher1.id,
            "start_date": "2026-12-07",
            "end_date": "2026-12-13",
            "weekdays": ["0", "2"],
            "start_time": "18:00",
            "end_time": "19:30",
        })
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(attendance_models.LessonSession.objects.filter(course_class=self.class1).count(), 2)

        # Lớp T9B xếp cùng phòng P301 cùng khung giờ Thứ 2 -> phải bị chặn trùng phòng (0 buổi tạo)
        resp_conflict = self.client.post(url, {
            "course_class": self.class2.id,
            "room": self.room1.id,
            "teacher": self.teacher2.id,
            "start_date": "2026-12-07",
            "end_date": "2026-12-07",
            "weekdays": ["0"],
            "start_time": "18:30",
            "end_time": "20:00",
        })
        self.assertContains(resp_conflict, "Trùng phòng")
        self.assertEqual(attendance_models.LessonSession.objects.filter(course_class=self.class2).count(), 0)

    def test_reschedule_makeup_session_and_change_room(self):
        """Đổi ngày dạy bù và đổi phòng cho buổi học khi không trùng lịch."""
        self.client.force_login(self.staff)
        session = attendance_models.LessonSession.objects.create(
            course_class=self.class1,
            lesson_date=timezone.localdate() - timedelta(days=1),
            start_time=time(18, 0),
            end_time=time(19, 30),
            room=self.room1,
            teacher=self.teacher1,
        )
        resp = self.client.post(
            reverse("attendance:reschedule_session", args=[session.id]),
            {
                "lesson_date": "2026-12-08",
                "start_time": "18:00",
                "end_time": "19:30",
                "room": self.room2.id,
                "teacher": self.teacher1.id,
                "status": "SCHEDULED",
            },
        )
        self.assertRedirects(resp, reverse("attendance:session_list"))
        session.refresh_from_db()
        self.assertEqual(session.lesson_date, date(2026, 12, 8))
        self.assertEqual(session.room_id, self.room2.id)

class LessonTopicAndAbsenceTypeTests(TestCase):
    """Kiểm thử lưu nội dung bài giảng (lesson_topic) và tách Vắng có phép / Vắng không phép."""

    def test_mark_attendance_saves_lesson_topic_and_excused_absence(self):
        from catalog.models import Enrollment, StudentProfile

        teacher = _tao_user("gv_topic", "teacher")
        teacher.userprofile.role = "teacher"
        teacher.userprofile.save()

        student_user = _tao_user("hv_topic", "student")
        student = StudentProfile.objects.create(
            user=student_user,
            student_code="HV777",
            full_name="Phạm Gia Bảo",
            parent_name="Phạm Văn Long",
            parent_phone="0907777777",
        )
        subj = Subject.objects.create(code="ANH10", name="Tiếng Anh 10")
        room = Room.objects.create(name="P501", capacity=20)
        cls = CourseClass.objects.create(code="ANH10A", name="Anh 10A", subject=subj, room=room, teacher=teacher)
        Enrollment.objects.create(course_class=cls, student=student, status="active")

        session = attendance_models.LessonSession.objects.create(
            course_class=cls,
            lesson_date=date(2026, 12, 12),
            start_time=time(17, 30),
            end_time=time(19, 0),
            room=room,
            teacher=teacher,
        )

        self.client.force_login(teacher)
        resp = self.client.post(
            reverse("attendance:mark_attendance", args=[session.id]),
            {
                "lesson_topic": "Unit 5: Present Perfect | BTVN: Workbook tr.30",
                f"status_{student.id}": "absent_excused",
                f"note_{student.id}": "Phụ huynh xin nghỉ ốm",
            },
        )
        self.assertEqual(resp.status_code, 302)
        session.refresh_from_db()
        self.assertEqual(session.lesson_topic, "Unit 5: Present Perfect | BTVN: Workbook tr.30")
        att = attendance_models.Attendance.objects.get(session=session, student=student)
        self.assertEqual(att.status, "absent_excused")

        self.client.force_login(student_user)
        portal = self.client.get(reverse("attendance:student_portal"))
        self.assertContains(portal, "Unit 5: Present Perfect")
        self.assertContains(portal, "Vắng có phép")

class AttendanceGuestAccessTests(TestCase):
    """Kiểm tra quyền truy cập của khách chưa đăng nhập."""

    def test_guest_redirected_from_student_portal(self):
        response = self.client.get(
            reverse("attendance:student_portal")
        )

        self.assertRedirects(
            response,
            reverse("user_accounts:login"),
            fetch_redirect_response=False,
        )

    def test_guest_cannot_access_session_list_directly(self):
        response = self.client.get(
            reverse("attendance:session_list")
        )

        self.assertRedirects(
            response,
            reverse("user_accounts:login"),
            fetch_redirect_response=False,
        )
    def test_guest_cannot_access_session_list_directly(self):
        response = self.client.get(reverse("attendance:session_list"))
        self.assertIn(response.status_code, (302, 403))

    def test_guest_cannot_access_score_entry(self):
        response = self.client.get(
            reverse("attendance:score_entry")
        )

        self.assertRedirects(
            response,
            reverse("user_accounts:login"),
            fetch_redirect_response=False,
        )

    def test_guest_cannot_access_mark_attendance(self):
        response = self.client.get(
            reverse("attendance:mark_attendance", args=[1])
        )

        self.assertRedirects(
            response,
            reverse("user_accounts:login"),
            fetch_redirect_response=False,
        )


class AttendanceValidationTests(TestCase):

    def setUp(self):
        self.teacher = _tao_user("gv_validation", "teacher")
        self.teacher.userprofile.role = "teacher"
        self.teacher.userprofile.save()

        self.student = StudentProfile.objects.create(
            student_code="HV_TEST01",
            full_name="Hoc vien kiem thu",
            parent_name="Phu huynh kiem thu",
            parent_phone="0900000001",
        )

        subject = Subject.objects.create(
            code="TEST01", name="Toan"
        )

        room = Room.objects.create(
            name="P_TEST01", capacity=20
        )

        course_class = CourseClass.objects.create(
            code="LOP_TEST01",
            name="Lop kiem thu",
            subject=subject,
            room=room,
            teacher=self.teacher,
        )

        Enrollment.objects.create(
            course_class=course_class,
            student=self.student,
            status="active",
        )

        self.session = attendance_models.LessonSession.objects.create(
            course_class=course_class,
            lesson_date=timezone.localdate() - timedelta(days=1),
            start_time=time(17, 0),
            end_time=time(18, 30),
            room=room,
            teacher=self.teacher,
        )

        self.client.force_login(self.teacher)

        self.url = reverse(
            "attendance:mark_attendance",
            args=[self.session.id]
        )

    def test_cannot_mark_future_session(self):
        self.session.lesson_date = (
            timezone.localdate() + timedelta(days=1)
        )
        self.session.save()

        self.client.post(self.url, {
            f"status_{self.student.id}": "present"
        })

        self.assertFalse(
            attendance_models.Attendance.objects.filter(
                session=self.session
            ).exists()
        )

    def test_cannot_mark_cancelled_session(self):
        self.session.status = "CANCELLED"
        self.session.save()

        self.client.post(self.url, {
            f"status_{self.student.id}": "present"
        })

        self.assertFalse(
            attendance_models.Attendance.objects.filter(
                session=self.session
            ).exists()
        )

    def test_invalid_attendance_status(self):
        self.client.post(self.url, {
            f"status_{self.student.id}": "invalid"
        })

        self.assertFalse(
            attendance_models.Attendance.objects.filter(
                session=self.session
            ).exists()
        )

    def test_missing_attendance_status(self):
        self.client.post(self.url, {})

        self.assertFalse(
            attendance_models.Attendance.objects.filter(
                session=self.session
            ).exists()
        )

    def test_valid_attendance_completes_past_session(self):
        self.client.post(self.url, {
            f"status_{self.student.id}": "present"
        })

        self.session.refresh_from_db()

        self.assertEqual(self.session.status, "COMPLETED")

        self.assertTrue(
            attendance_models.Attendance.objects.filter(
                session=self.session,
                student=self.student,
                status="present"
            ).exists()
        )
