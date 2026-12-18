from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .forms import RoomForm, StudentProfileForm, SubjectForm
from .models import CourseClass, Room, StudentProfile, Subject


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
