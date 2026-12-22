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