from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .forms import RoomForm, StudentProfileForm, SubjectForm
from .models import CourseClass, Enrollment, Room, StudentProfile, Subject

def student_data(code, school="THPT A", grade="10"):
    return {
        "student_code": code,
        "full_name": "Minh An",
        "school_name": school,
        "grade_level": grade,
        "parent_name": "Bảo Linh",
        "parent_phone": "0900000001",
    }


class CatalogFormTests(TestCase):
    def test_subject_code_unique(self):
        Subject.objects.create(code="TIN", name="Tin học")
        form = SubjectForm(data={"code": "TIN", "name": "Tin học 10"})
        self.assertIn("code", form.errors)

    def test_room_requires_positive_capacity(self):
        for capacity in (0, -1):
            with self.subTest(capacity=capacity):
                form = RoomForm(data={"name": "P1", "capacity": capacity})
                self.assertIn("capacity", form.errors)

    def test_student_code_unique(self):
        StudentProfile.objects.create(**student_data("HV01"))
        self.assertIn("student_code", StudentProfileForm(data=student_data("HV01")).errors)

    def test_student_requires_parent_contact(self):
        data = student_data("HV01")
        data.update(parent_name="", parent_phone="")
        self.assertEqual(set(StudentProfileForm(data=data).errors), {"parent_name", "parent_phone"})


class StaffTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.staff = get_user_model().objects.create_user(username="catalog_staff")
        cls.staff.userprofile.role = "staff"
        cls.staff.userprofile.save()

    def setUp(self):
        self.client.force_login(self.staff)


class CatalogViewTests(StaffTests):
    def check_crud(self, route, model, data, field, new_value):
        listing = reverse(f"catalog:{route}_list")
        create = reverse(f"catalog:{route}_create")
        self.assertEqual(self.client.get(create).status_code, 200)
        self.assertRedirects(self.client.post(create, data), listing)
        obj = model.objects.get()
        self.assertContains(self.client.get(listing), data[field])

        edit = reverse(f"catalog:{route}_update", args=[obj.pk])
        self.assertEqual(self.client.get(edit).status_code, 200)
        self.assertRedirects(self.client.post(edit, {**data, field: new_value}), listing)
        obj.refresh_from_db()
        self.assertEqual(getattr(obj, field), new_value)

        delete = reverse(f"catalog:{route}_delete", args=[obj.pk])
        self.assertEqual(self.client.get(delete).status_code, 200)
        self.assertTrue(model.objects.filter(pk=obj.pk).exists())
        self.assertRedirects(self.client.post(delete), listing)
        self.assertFalse(model.objects.filter(pk=obj.pk).exists())

    def test_subject_crud(self):
        self.check_crud("subject", Subject, {"code": "TH", "name": "Tin học"}, "name", "Tin 10")

    def test_room_crud(self):
        self.check_crud("room", Room, {"name": "P101", "capacity": 20}, "name", "P102")

    def test_student_crud(self):
        self.check_crud("student", StudentProfile, student_data("HV01"), "full_name", "Minh Anh")

    def test_cannot_delete_subject_or_room_used_by_class(self):
        subject = Subject.objects.create(code="TH", name="Tin học")
        room = Room.objects.create(name="P1", capacity=15)
        CourseClass.objects.create(code="T1", name="Tin 10", subject=subject, room=room)
        for route, obj in (("subject", subject), ("room", room)):
            with self.subTest(route=route):
                url = reverse(f"catalog:{route}_delete", args=[obj.pk])
                response = self.client.post(url, follow=True)
                self.assertContains(response, "đang được sử dụng")
                obj.refresh_from_db()

    def test_student_cannot_list_or_modify_catalog(self):
        self.client.force_login(get_user_model().objects.create_user(username="student"))
        for route in ("subject", "room", "student"):
            with self.subTest(route=route):
                self.assertEqual(self.client.get(reverse(f"catalog:{route}_list")).status_code, 403)
                for action, args in (("create", []), ("update", [1]), ("delete", [1])):
                    url = reverse(f"catalog:{route}_{action}", args=args)
                    self.assertEqual(self.client.post(url).status_code, 403)


class StudentFilterTests(StaffTests):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.url = reverse("catalog:student_list")
        StudentProfile.objects.create(**student_data("HV01"))
        StudentProfile.objects.create(**student_data("HV02", grade="11"))
        StudentProfile.objects.create(**student_data("HV03", school="THPT A2"))
        other = student_data("HV04", school="", grade="12")
        other.update(full_name="Lan Chi", parent_name="Hà", parent_phone="0900000002")
        StudentProfile.objects.create(**other)

    def assert_students(self, expected, **filters):
        response = self.client.get(self.url, filters)
        self.assertEqual(response.status_code, 200)
        codes = response.context["students"].values_list("student_code", flat=True)
        self.assertCountEqual(codes, expected)

    def test_search_all_keyword_fields(self):
        for query in ("  lan chi ", "hv04", "Hà", "0900000002"):
            with self.subTest(query=query):
                self.assert_students(["HV04"], q=query)

    def test_exact_school(self):
        self.assert_students(["HV01", "HV02"], school="THPT A")

    def test_school_choices_are_unique_and_nonempty(self):
        schools = self.client.get(self.url).context["schools"]
        self.assertCountEqual(schools, ["THPT A", "THPT A2"])

    def test_grade(self):
        self.assert_students(["HV01", "HV03"], grade="10")

    def test_combined_filters(self):
        self.assert_students(["HV01"], q="Minh", school="THPT A", grade="10")
        self.assert_students([], q="Lan", school="THPT A", grade="10")

    def test_clear_filters(self):
        self.assert_students(["HV01", "HV02", "HV03", "HV04"], q="  ", school="", grade="")
class CourseClassEnrollmentTests(StaffTests):
    """Kiểm thử CRUD Lớp học, học phí, giới hạn sức chứa phòng, bảo lưu và chuyển lớp."""

    def test_enrollment_rejects_when_exceeding_room_capacity(self):
        subject = Subject.objects.create(code="LY10", name="Vật lý 10")
        small_room = Room.objects.create(name="P-Mini", capacity=1)
        course_class = CourseClass.objects.create(
            code="LY10A",
            name="Lý 10A",
            subject=subject,
            room=small_room,
            tuition_fee=900000,
        )
        s1 = StudentProfile.objects.create(**student_data("HV10"))
        s2 = StudentProfile.objects.create(**student_data("HV11"))

        detail_url = reverse("catalog:class_detail", args=[course_class.pk])
        self.client.post(detail_url, {"student": s1.pk, "status": "active", "note": ""})
        self.assertEqual(course_class.active_enrollment_count(), 1)

        # Học viên thứ 2 vượt sức chứa (capacity=1) phải bị từ chối
        resp = self.client.post(detail_url, {"student": s2.pk, "status": "active", "note": ""})
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(course_class.active_enrollment_count(), 1)

    def test_class_delete_view(self):
        subject = Subject.objects.create(code="HOA10", name="Hóa 10")
        room = Room.objects.create(name="P202", capacity=20)
        course_class = CourseClass.objects.create(
            code="HOA10A", name="Hóa 10A", subject=subject, room=room, tuition_fee=850000
        )
        resp = self.client.post(reverse("catalog:class_delete", args=[course_class.pk]))
        self.assertRedirects(resp, reverse("catalog:class_list"))
        self.assertFalse(CourseClass.objects.filter(pk=course_class.pk).exists())
    def test_cannot_delete_class_with_active_enrollments(self):
        """Không cho phép xóa lớp khi vẫn còn học viên đang theo học (status='active')."""
        subject = Subject.objects.create(code="SINH10", name="Sinh 10")
        room = Room.objects.create(name="P205", capacity=20)
        course_class = CourseClass.objects.create(
            code="SINH10A", name="Sinh 10A", subject=subject, room=room
        )
        student = StudentProfile.objects.create(**student_data("HV99"))
        Enrollment.objects.create(course_class=course_class, student=student, status="active")

        resp = self.client.post(reverse("catalog:class_delete", args=[course_class.pk]), follow=True)
        self.assertContains(resp, "Không thể xóa lớp")
        self.assertTrue(CourseClass.objects.filter(pk=course_class.pk).exists())

    def test_student_profile_form_allows_linking_student_user(self):
        """Form học viên cho phép liên kết tài khoản đăng nhập có vai trò student."""
        student_user = get_user_model().objects.create_user(username="hv_portal_01", password="Password123!")
        data = student_data("HV100")
        data["user"] = student_user.pk
        form = StudentProfileForm(data=data)
        self.assertTrue(form.is_valid(), form.errors)
        profile = form.save()
        self.assertEqual(profile.user, student_user)

class TeacherProfileTests(StaffTests):
    """Kiểm thử CRUD Hồ sơ Giáo viên (TeacherProfile)."""

    def test_teacher_profile_crud(self):
        from .models import TeacherProfile

        teacher_user = get_user_model().objects.create_user(username="gv_toan_01", password="Password123!")
        teacher_user.userprofile.role = "teacher"
        teacher_user.userprofile.save()

        payload = {
            "user": teacher_user.pk,
            "teacher_code": "GV101",
            "full_name": "Nguyễn Hoàng Minh",
            "phone": "0912345678",
            "specialization": "Toán Luyện thi ĐH",
            "degree": "Thạc sĩ",
            "hourly_rate": "350000",
            "bio": "10 năm kinh nghiệm",
            "is_active": "on",
        }
        resp = self.client.post(reverse("catalog:teacher_create"), payload)
        self.assertRedirects(resp, reverse("catalog:teacher_list"))
        tp = TeacherProfile.objects.get(teacher_code="GV101")
        self.assertEqual(tp.hourly_rate, 350000)

        list_resp = self.client.get(reverse("catalog:teacher_list"), {"q": "Luyện thi"})
        self.assertContains(list_resp, "Nguyễn Hoàng Minh")