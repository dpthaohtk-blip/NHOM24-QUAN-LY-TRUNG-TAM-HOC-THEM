"""Test cho chức năng học lại sau bảo lưu và ràng buộc chuyển lớp."""
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import CourseClass, Enrollment, Room, StudentProfile, Subject


class HocLaiVaChuyenLopTests(TestCase):
    def setUp(self):
        staff = get_user_model().objects.create_user(username="ghi_danh_staff")
        staff.userprofile.role = "staff"
        staff.userprofile.save()
        self.client.force_login(staff)

        subject = Subject.objects.create(code="TOAN", name="Toán")
        room = Room.objects.create(name="P1", capacity=1)
        other_room = Room.objects.create(name="P2", capacity=5)
        self.lop_a = CourseClass.objects.create(code="A", name="Lớp A", subject=subject, room=room)
        self.lop_b = CourseClass.objects.create(code="B", name="Lớp B", subject=subject, room=other_room)
        self.bao_luu = self.ghi_danh("HV01", "reserved")

    def ghi_danh(self, code, status):
        student = StudentProfile.objects.create(
            student_code=code, full_name=code,
            parent_name="Phụ huynh", parent_phone="0900000001",
        )
        return Enrollment.objects.create(course_class=self.lop_a, student=student, status=status)

    def hoc_lai(self):
        self.client.post(reverse("catalog:enrollment_resume", args=[self.bao_luu.pk]))
        self.bao_luu.refresh_from_db()

    def test_hoc_lai_khi_con_cho(self):
        self.hoc_lai()
        self.assertEqual(self.bao_luu.status, "active")

    def test_khong_hoc_lai_khi_lop_day(self):
        self.ghi_danh("HV02", "active")
        self.hoc_lai()
        self.assertEqual(self.bao_luu.status, "reserved")

    def test_khong_hoc_lai_khi_lop_da_huy(self):
        self.lop_a.status = "cancelled"
        self.lop_a.save()
        self.hoc_lai()
        self.assertEqual(self.bao_luu.status, "reserved")

    def test_khong_chuyen_lop_khi_dang_bao_luu(self):
        url = reverse("catalog:enrollment_transfer", args=[self.bao_luu.pk])
        self.client.post(url, {"target_class": self.lop_b.pk, "note": ""})
        self.bao_luu.refresh_from_db()
        self.assertEqual(self.bao_luu.status, "reserved")
        self.assertFalse(self.lop_b.enrollments.exists())

    def cho_nghi(self):
        self.client.post(reverse("catalog:enrollment_drop", args=[self.bao_luu.pk]))
        self.bao_luu.refresh_from_db()

    def test_nghi_hoc_roi_hoc_lai(self):
        self.cho_nghi()
        self.assertEqual(self.bao_luu.status, "dropped")
        self.hoc_lai()
        self.assertEqual(self.bao_luu.status, "active")

    def test_khong_ghi_danh_vao_lop_da_ket_thuc(self):
        self.lop_b.status = "completed"
        self.lop_b.save()
        url = reverse("catalog:class_detail", args=[self.lop_b.pk])
        response = self.client.post(
            url, {"student": self.bao_luu.student.pk, "status": "active", "note": ""})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(self.lop_b.enrollments.exists())
