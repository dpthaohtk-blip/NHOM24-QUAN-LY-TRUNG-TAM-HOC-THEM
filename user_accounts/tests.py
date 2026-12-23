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