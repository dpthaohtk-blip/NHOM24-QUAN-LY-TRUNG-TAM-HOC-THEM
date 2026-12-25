from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse


class UserAccountsAuthTests(TestCase):
    """Kiểm thử chức năng xác thực và phân quyền trong module user_accounts."""

    def setUp(self):
        self.admin_user = User.objects.create_user(username="admin_test", password="OldPassword123!")
        self.admin_user.userprofile.role = "admin"
        self.admin_user.userprofile.save()

        self.student_user = User.objects.create_user(username="student_test", password="OldPassword123!")

    def test_anonymous_user_redirected_to_login(self):
        """Người dùng chưa đăng nhập vào trang chủ phải bị đẩy về trang login."""
        response = self.client.get(reverse("user_accounts:home"))
        self.assertRedirects(response, f"{reverse('user_accounts:login')}?next=/")

    def test_student_cannot_access_admin_user_list(self):
        """Tài khoản Học viên truy cập trang quản lý tài khoản phải bị chặn (403)."""
        self.client.login(username="student_test", password="OldPassword123!")
        response = self.client.get(reverse("user_accounts:user_list_admin"))
        self.assertEqual(response.status_code, 403)

    def test_admin_can_update_user_role(self):
        """Admin gửi POST hợp lệ phải cập nhật được vai trò của tài khoản khác."""
        self.client.login(username="admin_test", password="OldPassword123!")
        response = self.client.post(
            reverse("user_accounts:user_list_admin"),
            {"user_id": self.student_user.id, "role": "teacher"},
        )
        self.assertRedirects(response, reverse("user_accounts:user_list_admin"))
        self.student_user.userprofile.refresh_from_db()
        self.assertEqual(self.student_user.userprofile.role, "teacher")

    def test_password_change_redirects_to_done_page(self):
        """Đổi mật khẩu thành công phải chuyển hướng đúng sang trang hoàn tất (không bị 404)."""
        self.client.login(username="student_test", password="OldPassword123!")
        response = self.client.post(
            reverse("user_accounts:password_change"),
            {
                "old_password": "OldPassword123!",
                "new_password1": "NewPassword456!",
                "new_password2": "NewPassword456!",
            },
        )
        self.assertRedirects(response, reverse("user_accounts:password_change_done"))

    def test_admin_can_create_and_toggle_lock_user(self):
        """Admin có thể tạo tài khoản mới và khóa/mở khóa tài khoản trực tiếp trên trang Quản lý tài khoản."""
        self.client.login(username="admin_test", password="OldPassword123!")
        resp = self.client.post(
            reverse("user_accounts:user_list_admin"),
            {
                "action": "create",
                "username": "staff_new",
                "password": "StaffPassword123!",
                "role": "staff",
            },
        )
        self.assertRedirects(resp, reverse("user_accounts:user_list_admin"))
        created = User.objects.get(username="staff_new")
        self.assertEqual(created.userprofile.role, "staff")
        self.assertTrue(created.is_active)

        self.client.post(
            reverse("user_accounts:user_list_admin"),
            {"action": "toggle_active", "user_id": created.id},
        )
        created.refresh_from_db()
        self.assertFalse(created.is_active)

        # Kiểm thử xóa tài khoản và chặn tự xóa tài khoản đang đăng nhập
        self.client.post(
            reverse("user_accounts:user_list_admin"),
            {"action": "delete_user", "user_id": self.admin_user.id},
        )
        self.assertTrue(User.objects.filter(pk=self.admin_user.id).exists())

        self.client.post(
            reverse("user_accounts:user_list_admin"),
            {"action": "delete_user", "user_id": created.id},
        )
        self.assertFalse(User.objects.filter(pk=created.id).exists())


from datetime import date, timedelta
from decimal import Decimal

from catalog.models import StudentProfile
from finance.models import Invoice, Payment


class StudentMyInvoicesTests(TestCase):
    """Kiểm thử trang Học phí cá nhân (/finance/my-invoices/) cho vai trò Học viên."""

    def setUp(self):
        # Tài khoản Học viên và Nhân viên (UserProfile được tự động tạo qua signal)
        self.student_user = User.objects.create_user(username="student_fin", password="Password123!")

        self.staff_user = User.objects.create_user(username="staff_fin", password="Password123!")
        self.staff_user.userprofile.role = "staff"
        self.staff_user.userprofile.save()

        # Hồ sơ học viên đúng theo thông tin đã nhập trên giao diện
        self.student = StudentProfile.objects.create(
            user=self.student_user,
            student_code="HV001",
            full_name="Trần Văn An",
            date_of_birth=date(2007, 12, 24),
            phone="0123456789",
            school_name="THPT Hai Bà Trưng",
            grade_level="12",
            parent_name="Trần Văn Bình",
            parent_phone="0321654987",
            parent_relation="Bố",
        )

    def test_student_can_only_view_own_invoices_and_payment_history(self):
        """Học viên chỉ thấy hóa đơn, công nợ và lịch sử đóng tiền của mã HV001."""
        own_invoice = Invoice.objects.create(
            invoice_code="HD-OWN-01",
            student_name="Trần Văn An",
            student_code="HV001",
            class_name="Toán 12 - Luyện thi",
            billing_month="2026-12",
            tuition_fee=Decimal("800000"),
            due_date=date.today() + timedelta(days=7),
        )
        Payment.objects.create(
            invoice=own_invoice,
            amount=Decimal("300000"),
            payment_method="CASH",
        )

        # Hóa đơn của học viên khác -> không được hiển thị
        Invoice.objects.create(
            invoice_code="HD-OTHER-01",
            student_name="Học viên khác",
            student_code="HV999",
            class_name="Toán 12 - Luyện thi",
            billing_month="2026-12",
            tuition_fee=Decimal("900000"),
            due_date=date.today() + timedelta(days=7),
        )

        self.client.login(username="student_fin", password="Password123!")
        response = self.client.get(reverse("finance:my_invoices"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Trần Văn An")
        self.assertContains(response, "HV001")
        self.assertContains(response, "HD-OWN-01")
        self.assertContains(response, "300000 đ")
        self.assertContains(response, "500000 đ")
        self.assertNotContains(response, "HD-OTHER-01")

    def test_student_my_invoices_filter_by_month_and_status(self):
        """Bộ lọc theo kỳ thu và trạng thái hoạt động đúng trên trang học phí cá nhân."""
        paid_inv = Invoice.objects.create(
            invoice_code="HD-202611",
            student_name="Trần Văn An",
            student_code="HV001",
            class_name="Toán 12 - Luyện thi",
            billing_month="2026-11",
            tuition_fee=Decimal("800000"),
            due_date=date(2026, 11, 25),
        )
        Payment.objects.create(invoice=paid_inv, amount=Decimal("800000"))

        Invoice.objects.create(
            invoice_code="HD-202612",
            student_name="Trần Văn An",
            student_code="HV001",
            class_name="Toán 12 - Luyện thi",
            billing_month="2026-12",
            tuition_fee=Decimal("800000"),
            due_date=date.today() + timedelta(days=10),
        )

        self.client.login(username="student_fin", password="Password123!")
        response = self.client.get(
            reverse("finance:my_invoices"),
            {"month": "2026-12", "status": "UNPAID"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "HD-202612")
        self.assertNotContains(response, "HD-202611")

    def test_student_without_profile_sees_warning_instead_of_error(self):
        """Tài khoản học viên chưa liên kết StudentProfile vẫn vào được trang và thấy cảnh báo."""
        User.objects.create_user(username="student_unlinked", password="Password123!")
        self.client.login(username="student_unlinked", password="Password123!")

        response = self.client.get(reverse("finance:my_invoices"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "chưa được liên kết với hồ sơ học viên")

    def test_staff_cannot_access_student_my_invoices(self):
        """Tài khoản nhân viên truy cập trang học phí cá nhân của học viên phải bị chặn (403)."""
        self.client.login(username="staff_fin", password="Password123!")
        response = self.client.get(reverse("finance:my_invoices"))
        self.assertEqual(response.status_code, 403)

    def test_student_home_shows_my_invoices_link(self):
        """Trang chủ khi đăng nhập bằng student_fin phải hiển thị mục Học phí của tôi."""
        self.client.login(username="student_fin", password="Password123!")
        response = self.client.get(reverse("user_accounts:home"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Học phí của tôi")
        self.assertContains(response, reverse("finance:my_invoices"))

class AccountSecurityTests(TestCase):

    def setUp(self):
        self.admin_user = User.objects.create_user(
            username="admin_security",
            password="SecureAdmin123!"
        )
        self.admin_user.userprofile.role = "admin"
        self.admin_user.userprofile.save()

        self.superuser = User.objects.create_superuser(
            username="root_security",
            password="SecureRoot123!"
        )
        self.superuser.userprofile.role = "admin"
        self.superuser.userprofile.save()

        self.client.force_login(self.admin_user)
        self.url = reverse("user_accounts:user_list_admin")

    def test_admin_cannot_lock_superuser(self):
        self.client.post(self.url, {
            "action": "toggle_active",
            "user_id": self.superuser.id,
        })

        self.superuser.refresh_from_db()
        self.assertTrue(self.superuser.is_active)

    def test_admin_cannot_change_superuser_role(self):
        self.client.post(self.url, {
            "action": "update_role",
            "user_id": self.superuser.id,
            "role": "student",
        })

        self.superuser.userprofile.refresh_from_db()
        self.assertEqual(self.superuser.userprofile.role, "admin")

    def test_admin_cannot_delete_superuser(self):
        self.client.post(self.url, {
            "action": "delete_user",
            "user_id": self.superuser.id,
        })

        self.assertTrue(
            User.objects.filter(pk=self.superuser.id).exists()
        )

    def test_admin_cannot_create_weak_password(self):
        self.client.post(self.url, {
            "action": "create",
            "username": "weak_password_user",
            "password": "123456",
            "role": "student",
        })

        self.assertFalse(
            User.objects.filter(
                username="weak_password_user"
            ).exists()
        )
