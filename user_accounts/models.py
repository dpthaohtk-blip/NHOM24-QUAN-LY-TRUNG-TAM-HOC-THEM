from django.contrib.auth.models import User
from django.db import models
from django.db.models.signals import post_save
from django.dispatch import receiver


class UserProfile(models.Model):
    """Lưu thông tin mở rộng và vai trò phân quyền (RBAC) cho tài khoản người dùng."""

    ROLE_CHOICES = (
        ('admin', 'Quản trị viên (Admin)'),
        ('staff', 'Nhân viên (Staff)'),
        ('teacher', 'Giáo viên (Teacher)'),
        ('student', 'Học viên (Student)'),
    )

    user = models.OneToOneField(User, on_delete=models.CASCADE)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='student')
    phone = models.CharField(max_length=15, blank=True, null=True)
    address = models.CharField(max_length=255, blank=True, null=True)

    def __str__(self):
        return f"{self.user.username} - {self.get_role_display()}"


@receiver(post_save, sender=User)
def create_or_update_user_profile(sender, instance, created, **kwargs):
    """
    Signal tự động chạy mỗi khi đối tượng User được lưu.
    - Khi tạo mới: tự tạo UserProfile đi kèm (superuser -> admin, user thường -> student).
    - Khi cập nhật: đồng bộ lưu lại UserProfile nếu đã tồn tại.
    """
    if created:
        default_role = 'admin' if instance.is_superuser else 'student'
        UserProfile.objects.create(user=instance, role=default_role)
    elif hasattr(instance, 'userprofile'):
        instance.userprofile.save()