from django.test import TestCase

from datetime import date, timedelta
from decimal import Decimal

from django.contrib.auth.models import User
from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from catalog.models import CourseClass, Enrollment, Room, StudentProfile, Subject
from finance.models import Invoice, Payment, TeacherPayroll
from finance.views import generate_monthly_payrolls
from datetime import timedelta
from django.utils import timezone
from django.contrib.auth import get_user_model
from catalog.models import (
    StudentProfile, Subject, Room, CourseClass, Enrollment
)
from django.db.models.deletion import ProtectedError

class FinanceModuleTests(TestCase):
    """Kiểm thử nghiệp vụ học phí, lương giáo viên, dashboard, phân quyền và tối ưu SQL."""

    def setUp(self):
        # UserProfile được tạo tự động bởi signal trong user_accounts/models.py
        self.staff_user = User.objects.create_user(username="staff_fin", password="Password123!")
        self.staff_user.userprofile.role = "staff"
        self.staff_user.userprofile.save()

        self.student_user = User.objects.create_user(username="student_fin", password="Password123!")

        self.subject = Subject.objects.create(code="TOAN10", name="Toán 10")
        self.room = Room.objects.create(name="P101", capacity=20)
        self.course_class = CourseClass.objects.create(
            code="L10A",
            name="Toán 10 - Cơ bản",
            subject=self.subject,
            room=self.room,
        )
        self.student = StudentProfile.objects.create(
            student_code="HV001",
            full_name="Nguyễn Văn An",
            parent_name="Nguyễn Văn Bình",
            parent_phone="0901234567",
        )
        Enrollment.objects.create(
            course_class=self.course_class,
            student=self.student,
            status="active",
        )

    def test_student_cannot_access_finance_views(self):
        """Tài khoản Học viên truy cập các trang tài chính phải bị chặn (403)."""
        self.client.login(username="student_fin", password="Password123!")
        for url_name in ("finance:invoice_list", "finance:payroll_list", "finance:dashboard"):
            response = self.client.get(reverse(url_name))
            self.assertEqual(response.status_code, 403)

    def test_generate_monthly_invoices_from_real_enrollments_and_no_duplicates(self):
        """Sinh hóa đơn từ Enrollment thật và không tạo trùng khi chạy lại cùng kỳ."""
        self.client.login(username="staff_fin", password="Password123!")
        payload = {
            "billing_month": "2026-12",
            "due_date": "2026-12-25",
            "default_tuition_fee": "850000",
        }
        response = self.client.post(reverse("finance:generate_invoices"), payload)
        self.assertRedirects(response, reverse("finance:invoice_list"))
        self.assertEqual(Invoice.objects.count(), 1)

        invoice = Invoice.objects.first()
        self.assertEqual(invoice.student_code, "HV001")
        self.assertEqual(invoice.class_name, "Toán 10 - Cơ bản")
        self.assertEqual(invoice.total_amount, Decimal("850000"))

        self.client.post(reverse("finance:generate_invoices"), payload)
        self.assertEqual(Invoice.objects.count(), 1)

    def test_payment_updates_invoice_status(self):
        """Thanh toán một phần chuyển PARTIAL, thanh toán đủ chuyển PAID."""
        invoice = Invoice.objects.create(
            invoice_code="HD-TEST-01",
            student_name="Nguyễn Văn An",
            student_code="HV001",
            class_name="Toán 10 - Cơ bản",
            billing_month="2026-12",
            tuition_fee=Decimal("1000000"),
            discount=Decimal("100000"),
            due_date=date.today() + timedelta(days=5),
        )
        self.assertEqual(invoice.total_amount, Decimal("900000"))
        self.assertEqual(invoice.status, "UNPAID")

        Payment.objects.create(invoice=invoice, amount=Decimal("400000"))
        invoice.refresh_from_db()
        self.assertEqual(invoice.status, "PARTIAL")
        self.assertEqual(invoice.remaining_amount, Decimal("500000"))

        Payment.objects.create(invoice=invoice, amount=Decimal("500000"))
        invoice.refresh_from_db()
        self.assertEqual(invoice.status, "PAID")
        self.assertEqual(invoice.remaining_amount, Decimal("0"))

    def test_generate_monthly_payrolls_helper_works_without_request(self):
        """Hàm helper generate_monthly_payrolls chạy độc lập không bị lỗi decorator."""
        payrolls = generate_monthly_payrolls(
            "2026-12",
            [{
                "teacher_code": "GV01",
                "teacher_name": "Trần Văn C",
                "sessions_taught": 10,
                "rate_per_session": Decimal("250000"),
                "bonus": Decimal("300000"),
                "deduction": Decimal("50000"),
            }],
        )
        self.assertEqual(len(payrolls), 1)
        self.assertEqual(payrolls[0].total_salary, Decimal("2750000.00"))
        self.assertEqual(TeacherPayroll.objects.count(), 1)

    def test_dashboard_renders_metrics_and_chart_script(self):
        """Dashboard hiển thị số học viên mới, dữ liệu biểu đồ và biến ctx hợp lệ."""
        self.client.login(username="staff_fin", password="Password123!")
        response = self.client.get(reverse("finance:dashboard"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["new_students_count"], 1)
        self.assertIn("chart_labels", response.context)
        self.assertContains(response, 'const ctx = document.getElementById("financeChart");')

    def test_invoice_list_query_count_constant(self):
        """Kiểm chứng prefetch_related giúp số câu SQL ở invoice_list không tăng theo số hóa đơn."""
        self.client.login(username="staff_fin", password="Password123!")
        Invoice.objects.create(
            invoice_code="HD-Q1",
            student_name="HV 1",
            student_code="HV01",
            class_name="L1",
            billing_month="2026-12",
            tuition_fee=Decimal("500000"),
            due_date=date.today(),
        )
        with CaptureQueriesContext(connection) as ctx_one:
            self.client.get(reverse("finance:invoice_list"))

        for i in range(2, 6):
            Invoice.objects.create(
                invoice_code=f"HD-Q{i}",
                student_name=f"HV {i}",
                student_code=f"HV0{i}",
                class_name=f"L{i}",
                billing_month="2026-12",
                tuition_fee=Decimal("500000"),
                due_date=date.today(),
            )
        with CaptureQueriesContext(connection) as ctx_many:
            self.client.get(reverse("finance:invoice_list"))

        self.assertEqual(len(ctx_one), len(ctx_many))

    def test_auto_sync_payroll_counts_only_completed_sessions(self):
        """Tính lương tự động chỉ đếm buổi học COMPLETED, bỏ qua buổi SCHEDULED và CANCELLED."""
        from datetime import time
        from attendance.models import LessonSession

        teacher = User.objects.create_user(username="gv_luong", first_name="Minh", last_name="Trần")
        teacher.userprofile.role = "teacher"
        teacher.userprofile.save()

        # Tạo 1 buổi COMPLETED, 1 buổi SCHEDULED, 1 buổi CANCELLED trong tháng 2026-12
        for day, st in ((5, "COMPLETED"), (7, "SCHEDULED"), (9, "CANCELLED")):
            LessonSession.objects.create(
                course_class=self.course_class,
                lesson_date=date(2026, 12, day),
                start_time=time(18, 0),
                end_time=time(19, 30),
                room=self.room,
                teacher=teacher,
                status=st,
            )

        self.client.login(username="staff_fin", password="Password123!")
        resp = self.client.post(
            reverse("finance:generate_payroll"),
            {"mode": "auto", "billing_month": "2026-12", "default_rate": "300000"},
        )
        self.assertEqual(resp.status_code, 302)
        payroll = TeacherPayroll.objects.get(billing_month="2026-12")
        self.assertEqual(payroll.sessions_taught, 1)
        self.assertEqual(payroll.total_salary, Decimal("300000.00"))

class TeacherIncomeAndReceiptTests(TestCase):
    """Kiểm thử đơn giá lương riêng từ TeacherProfile, trang Thu nhập GV, Biên lai và Học phí Cổng HV."""

    def setUp(self):
        from catalog.models import TeacherProfile

        self.teacher_user = User.objects.create_user(username="gv_income", password="Password123!")
        self.teacher_user.userprofile.role = "teacher"
        self.teacher_user.userprofile.save()
        self.tp = TeacherProfile.objects.create(
            user=self.teacher_user,
            teacher_code="GV99",
            full_name="Thầy Khải",
            specialization="Vật lý",
            hourly_rate=Decimal("400000"),
        )

        self.student_user = User.objects.create_user(username="hv_receipt", password="Password123!")
        self.other_student = User.objects.create_user(username="hv_other", password="Password123!")
        self.student = StudentProfile.objects.create(
            user=self.student_user,
            student_code="HV888",
            full_name="Lê Bảo Ngọc",
            parent_name="Lê Văn Nam",
            parent_phone="0908888888",
        )
        self.invoice = Invoice.objects.create(
            invoice_code="HD-202612-888",
            student_name="Lê Bảo Ngọc",
            student_code="HV888",
            class_name="Lý 12",
            billing_month="2026-12",
            tuition_fee=Decimal("900000"),
            due_date=date(2026, 12, 25),
        )

    def test_teacher_income_portal_uses_teacher_profile_rate(self):
        from datetime import time
        from attendance.models import LessonSession

        subj = Subject.objects.create(code="LY12", name="Lý 12")
        room = Room.objects.create(name="P401", capacity=25)
        cls = CourseClass.objects.create(code="LY12A", name="Lý 12A", subject=subj, room=room, teacher=self.teacher_user)
        LessonSession.objects.create(
            course_class=cls,
            lesson_date=date(2026, 12, 10),
            start_time=time(18, 0),
            end_time=time(19, 30),
            room=room,
            teacher=self.teacher_user,
            status="COMPLETED",
        )

        self.client.force_login(self.teacher_user)
        resp = self.client.get(reverse("finance:my_income"), {"month": "2026-12"})
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.context["completed_count"], 1)
        self.assertEqual(resp.context["estimated_income"], Decimal("400000"))

    def test_receipt_permissions_and_student_portal_invoices(self):
        self.client.force_login(self.student_user)
        receipt_resp = self.client.get(reverse("finance:invoice_receipt", args=[self.invoice.id]))
        self.assertEqual(receipt_resp.status_code, 200)
        self.assertContains(receipt_resp, "HD-202612-888")

        portal_resp = self.client.get(reverse("attendance:student_portal"))
        self.assertContains(portal_resp, "HD-202612-888")

        self.client.force_login(self.other_student)
        denied_resp = self.client.get(reverse("finance:invoice_receipt", args=[self.invoice.id]))
        self.assertEqual(denied_resp.status_code, 403)

class PaymentValidationTests(TestCase):

    def setUp(self):
        self.admin = get_user_model().objects.create_user(
            username="admin_finance_test",
            password="TestFinance123!"
        )

        self.admin.userprofile.role = "admin"
        self.admin.userprofile.save()

        self.client.force_login(self.admin)

        self.invoice = Invoice.objects.create(
            invoice_code="HD_TEST001",
            student_code="HV_TEST001",
            student_name="Hoc vien kiem thu",
            class_name="Toan 12",
            billing_month="2026-12",
            tuition_fee=Decimal("800000"),
            discount=Decimal("0"),
            due_date=timezone.localdate() + timedelta(days=7),
        )

        self.url = reverse(
            "finance:record_payment",
            args=[self.invoice.id]
        )

    def test_invalid_payment_amounts(self):
        for amount in ["0", "-1000", "abc", "NaN",
                       "Infinity", "1000.5", "900000"]:
            with self.subTest(amount=amount):
                self.client.post(self.url, {
                    "amount": amount,
                    "payment_method": "CASH",
                })

                self.assertFalse(
                    Payment.objects.filter(
                        invoice=self.invoice
                    ).exists()
                )

    def test_invalid_payment_method(self):
        self.client.post(self.url, {
            "amount": "100000",
            "payment_method": "INVALID",
        })

        self.assertFalse(
            Payment.objects.filter(
                invoice=self.invoice
            ).exists()
        )

    def test_valid_payment(self):
        self.client.post(self.url, {
            "amount": "100000",
            "payment_method": "CASH",
        })

        self.invoice.refresh_from_db()

        self.assertEqual(
            self.invoice.paid_amount,
            Decimal("100000")
        )

        self.assertEqual(
            self.invoice.status, "PARTIAL"
        )

    def test_full_discount_invoice_is_paid(self):
        self.invoice.discount = self.invoice.tuition_fee
        self.invoice.save()

        self.assertEqual(
            self.invoice.total_amount,
            Decimal("0")
        )
        self.assertEqual(self.invoice.status, "PAID")
    def test_overdue_invoice_is_refreshed(self):
        Invoice.objects.filter(pk=self.invoice.pk).update(
            due_date=timezone.localdate() - timedelta(days=1)
        )

        response = self.client.get(
            reverse("finance:invoice_list"),
            {"status": "OVERDUE"}
        )

        self.invoice.refresh_from_db()

        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.invoice.status, "OVERDUE")
        self.assertContains(
            response, self.invoice.invoice_code
        )

    def test_partial_payment_overdue(self):
        self.invoice.due_date = (
            timezone.localdate() - timedelta(days=1)
        )
        self.invoice.save()

        Payment.objects.create(
            invoice=self.invoice,
            amount=Decimal("200000")
        )

        self.invoice.refresh_from_db()

        self.assertEqual(self.invoice.status, "OVERDUE")
        self.assertEqual(
            self.invoice.remaining_amount,
            Decimal("600000")
        )

    def test_delete_payment_updates_invoice(self):
        payment = Payment.objects.create(
            invoice=self.invoice,
            amount=Decimal("800000")
        )

        payment.delete()
        self.invoice.refresh_from_db()

        self.assertEqual(self.invoice.paid_amount, 0)
        self.assertEqual(self.invoice.status, "UNPAID")

    def test_bulk_delete_payments(self):
        Payment.objects.create(
            invoice=self.invoice,
            amount=Decimal("200000")
        )

        Payment.objects.create(
            invoice=self.invoice,
            amount=Decimal("300000")
        )

        Payment.objects.filter(
            invoice=self.invoice
        ).delete()

        self.invoice.refresh_from_db()

        self.assertEqual(self.invoice.paid_amount, 0)
        self.assertEqual(self.invoice.status, "UNPAID")

    def test_repeated_payment_cannot_overpay(self):
        for _ in range(2):
            self.client.post(self.url, {
                "amount": "500000",
                "payment_method": "CASH",
            })

        self.invoice.refresh_from_db()

        self.assertEqual(self.invoice.paid_amount, 500000)
        self.assertEqual(
            Payment.objects.filter(
                invoice=self.invoice
            ).count(),
            1
        )
class InvoiceClassRelationTests(TestCase):

    def setUp(self):
        self.admin = get_user_model().objects.create_user(
            username="admin_invoice_relation",
            password="TestFinance123!"
        )
        self.admin.userprofile.role = "admin"
        self.admin.userprofile.save()
        self.client.force_login(self.admin)

        teacher = get_user_model().objects.create_user(
            username="teacher_invoice_test"
        )
        teacher.userprofile.role = "teacher"
        teacher.userprofile.save()

        student = StudentProfile.objects.create(
            student_code="HV_RELATION",
            full_name="Hoc vien kiem thu",
            parent_name="Phu huynh",
            parent_phone="0900000002",
        )

        subject = Subject.objects.create(
            code="MON_REL",
            name="Toan"
        )

        room = Room.objects.create(
            name="P_RELATION",
            capacity=30
        )

        self.class1 = CourseClass.objects.create(
            code="LOP_REL1",
            name="Toan 12",
            subject=subject,
            room=room,
            teacher=teacher,
            tuition_fee=Decimal("800000"),
        )

        self.class2 = CourseClass.objects.create(
            code="LOP_REL2",
            name="Toan 12",
            subject=subject,
            room=room,
            teacher=teacher,
            tuition_fee=Decimal("800000"),
        )

        for course_class in [self.class1, self.class2]:
            Enrollment.objects.create(
                student=student,
                course_class=course_class,
                status="active",
            )

    def generate_invoices(self):
        self.client.post(
            reverse("finance:generate_invoices"),
            {
                "billing_month": "2026-12",
                "due_date": (
                    timezone.localdate() + timedelta(days=7)
                ).isoformat(),
                "default_tuition_fee": "800000",
            }
        )

    def test_distinct_classes_with_same_name(self):
        self.generate_invoices()

        self.assertEqual(Invoice.objects.count(), 2)

        self.assertSetEqual(
            set(Invoice.objects.values_list(
                "course_class_id", flat=True
            )),
            {self.class1.id, self.class2.id}
        )

    def test_rename_class_does_not_duplicate_invoice(self):
        self.generate_invoices()

        self.class1.name = "Toan 12 nang cao"
        self.class1.save()

        self.generate_invoices()

        self.assertEqual(Invoice.objects.count(), 2)

    def test_class_with_invoice_cannot_be_deleted(self):
        self.generate_invoices()

        with self.assertRaises(ProtectedError):
            self.class1.delete()

class InvoiceIntegrityTests(TestCase):
    """Kiểm thử toàn vẹn dữ liệu hóa đơn và giao dịch thanh toán (QLTTHT-39)."""

    def setUp(self):
        from django.db import IntegrityError
        self.IntegrityError = IntegrityError

        self.admin = get_user_model().objects.create_user(
            username="admin_qlttht39",
            password="TestPassword123!",
        )
        self.admin.userprofile.role = "admin"
        self.admin.userprofile.save()
        self.client.force_login(self.admin)

        self.invoice = Invoice.objects.create(
            invoice_code="HD-INT-001",
            student_code="HV_INT01",
            student_name="Trần Minh Khoa",
            class_name="Toán 10",
            billing_month="2026-12",
            tuition_fee=Decimal("1000000"),
            discount=Decimal("200000"),
            due_date=timezone.localdate() + timedelta(days=7),
        )

    def test_db_constraints_reject_invalid_invoice_money(self):
        from django.db import transaction

        cases = [
            {"tuition_fee": Decimal("-100"), "discount": Decimal("0")},
            {"tuition_fee": Decimal("500000"), "discount": Decimal("-100")},
            {"tuition_fee": Decimal("500000"), "discount": Decimal("600000")},
        ]
        for idx, values in enumerate(cases):
            with self.subTest(values=values):
                with self.assertRaises(self.IntegrityError):
                    with transaction.atomic():
                        Invoice.objects.create(
                            invoice_code=f"HD-BAD-{idx}",
                            student_code=f"HV_BAD_{idx}",
                            student_name="HV lỗi",
                            class_name="Lớp lỗi",
                            billing_month="2026-12",
                            due_date=timezone.localdate(),
                            **values,
                        )

    def test_db_constraint_rejects_non_positive_payment(self):
        from django.db import transaction

        for bad_amount in (Decimal("0"), Decimal("-50000")):
            with self.subTest(amount=bad_amount):
                with self.assertRaises(self.IntegrityError):
                    with transaction.atomic():
                        Payment.objects.create(invoice=self.invoice, amount=bad_amount)

    def test_invoice_clean_rejects_bad_month_and_over_discount(self):
        from django.core.exceptions import ValidationError

        bad_month = Invoice(
            invoice_code="HD-MONTH",
            student_code="HV_M",
            student_name="HV",
            class_name="Lớp",
            billing_month="2026-13",
            tuition_fee=Decimal("500000"),
            discount=Decimal("0"),
            due_date=timezone.localdate(),
        )
        with self.assertRaises(ValidationError):
            bad_month.full_clean()

        Payment.objects.create(invoice=self.invoice, amount=Decimal("600000"))
        self.invoice.refresh_from_db()
        self.invoice.discount = Decimal("500000")  # total mới = 500k < đã thu 600k
        with self.assertRaises(ValidationError):
            self.invoice.full_clean()

    def test_payment_clean_blocks_overpayment_on_edit(self):
        from django.core.exceptions import ValidationError

        p = Payment.objects.create(invoice=self.invoice, amount=Decimal("500000"))
        p.amount = Decimal("900000")  # total_amount = 800k
        with self.assertRaises(ValidationError):
            p.full_clean()

    def test_cannot_delete_invoice_with_payments(self):
        Payment.objects.create(invoice=self.invoice, amount=Decimal("300000"))
        with self.assertRaises(ProtectedError):
            self.invoice.delete()

    def test_record_payment_uses_real_payment_sum_not_stale_paid_amount(self):
        Payment.objects.create(invoice=self.invoice, amount=Decimal("600000"))
        # Giả lập paid_amount bị sai lệch thấp hơn thực tế (chỉ còn 100k thay vì 600k)
        Invoice.objects.filter(pk=self.invoice.pk).update(paid_amount=Decimal("100000"))

        self.client.post(
            reverse("finance:record_payment", args=[self.invoice.pk]),
            {"amount": "300000", "payment_method": "CASH"},
        )
        self.assertEqual(Payment.objects.filter(invoice=self.invoice).count(), 1)

    def test_save_with_update_fields_recalculates_total_and_status(self):
        self.invoice.discount = Decimal("1000000")
        self.invoice.save(update_fields=["discount"])
        self.invoice.refresh_from_db()
        self.assertEqual(self.invoice.total_amount, Decimal("0"))
        self.assertEqual(self.invoice.status, "PAID")            
        def test_generate_invoices_rejects_invalid_billing_month(self):
        before = Invoice.objects.count()
        self.client.post(
            reverse("finance:generate_invoices"),
            {"billing_month": "2026-13", "due_date": "2026-12-30", "default_tuition_fee": "800000"},
        )
        self.assertEqual(Invoice.objects.count(), before)

    def test_export_invoices_csv_utf8_bom_and_contains_invoice(self):
        resp = self.client.get(reverse("finance:export_invoices_csv"), {"month": "2026-12"})
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(resp["Content-Type"].startswith("text/csv"))
        body = resp.content.decode("utf-8-sig")
        self.assertIn("HD-INT-001", body)
        self.assertIn("Mã hóa đơn", body)

    def test_generate_invoices_blocks_when_legacy_unlinked_invoice_exists(self):
        subject = Subject.objects.create(code="MON_LEG", name="Văn")
        room = Room.objects.create(name="P_LEG", capacity=20)
        cls = CourseClass.objects.create(
            code="LOP_LEG", name="Văn 10", subject=subject, room=room, tuition_fee=Decimal("500000")
        )
        st = StudentProfile.objects.create(
            student_code="HV_LEG", full_name="HV Cũ", parent_name="PH", parent_phone="0900000099"
        )
        Enrollment.objects.create(course_class=cls, student=st, status="active")
        # Tạo hóa đơn cũ chưa liên kết course_class
        Invoice.objects.create(
            invoice_code="HD-LEG-01", student_code="HV_LEG", student_name="HV Cũ",
            class_name="Văn 10", billing_month="2027-01", tuition_fee=Decimal("500000"),
            discount=Decimal("0"), due_date=date(2027, 1, 15),
        )
        self.client.post(
            reverse("finance:generate_invoices"),
            {"billing_month": "2027-01", "due_date": "2027-01-20", "default_tuition_fee": "500000"},
        )
        self.assertEqual(Invoice.objects.filter(billing_month="2027-01").count(), 1)

class PayrollValidationTests(TestCase):
    """Kiểm thử chặn dữ liệu không hợp lệ khi lập bảng lương giáo viên."""

    def setUp(self):
        self.admin = get_user_model().objects.create_user(
            username="admin_payroll_val",
            password="TestPassword123!",
        )
        self.admin.userprofile.role = "admin"
        self.admin.userprofile.save()
        self.client.force_login(self.admin)
        self.url = reverse("finance:generate_payroll")

    def test_auto_payroll_rejects_invalid_default_rate(self):
        for bad_rate in ("0", "-100000", "NaN", "Infinity", "abc"):
            with self.subTest(default_rate=bad_rate):
                resp = self.client.post(
                    self.url,
                    {"mode": "auto", "billing_month": "2026-12", "default_rate": bad_rate},
                )
                self.assertEqual(resp.status_code, 302)
                self.assertEqual(TeacherPayroll.objects.count(), 0)

    def test_manual_payroll_rejects_bad_month_and_negative_values(self):
        invalid_payloads = [
            {"billing_month": "2026-13", "teacher_code": "GV01", "teacher_name": "Thầy A", "sessions_taught": "5", "rate_per_session": "200000"},
            {"billing_month": "2026-12", "teacher_code": "GV01", "teacher_name": "Thầy A", "sessions_taught": "-1", "rate_per_session": "200000"},
            {"billing_month": "2026-12", "teacher_code": "GV01", "teacher_name": "Thầy A", "sessions_taught": "5", "rate_per_session": "-50000"},
            {"billing_month": "2026-12", "teacher_code": "GV01", "teacher_name": "Thầy A", "sessions_taught": "5", "rate_per_session": "200000", "bonus": "-10000"},
            {"billing_month": "2026-12", "teacher_code": "GV01", "teacher_name": "Thầy A", "sessions_taught": "5", "rate_per_session": "200000", "deduction": "-10000"},
        ]
        for payload in invalid_payloads:
            with self.subTest(payload=payload):
                self.client.post(self.url, payload)
                self.assertEqual(TeacherPayroll.objects.count(), 0)

    def test_manual_payroll_accepts_valid_payload(self):
        self.client.post(
            self.url,
            {
                "billing_month": "2026-12",
                "teacher_code": "GV01",
                "teacher_name": "Thầy A",
                "sessions_taught": "4",
                "rate_per_session": "250000",
                "bonus": "100000",
                "deduction": "50000",
            },
        )
        payroll = TeacherPayroll.objects.get(teacher_code="GV01", billing_month="2026-12")
        self.assertEqual(payroll.total_salary, Decimal("1050000.00"))        