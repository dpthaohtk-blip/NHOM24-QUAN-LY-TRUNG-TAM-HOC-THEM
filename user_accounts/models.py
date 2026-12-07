from django.db.models.signals import post_save
from django.db import models

# Create your models here.
from django.db import models
from django.contrib.auth.models import User

class UserProfile(models.Model):
    ROLE_CHOICES = (
        ('admin', 'Quản trị viên (Admin)'),
        ('staff', 'Nhân viên (Staff)'),
        ('teacher', 'Giáo viên (Teacher)'),
        ('student', 'Học viên (Student)'),
    )

    user = models.OneToOneField(User, on_delete=models.CASCADE, verbose_name="Tài khoản")
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='student', verbose_name="Vai trò hệ thống")
    phone = models.CharField(max_length=15, blank=True, null=True, verbose_name="Số điện thoại")
    address = models.CharField(max_length=255, blank=True, null=True, verbose_name="Địa chỉ")

    def __str__(self):
        return f"{self.user.username} - {self.get_role_display()}"

    from django.db.models.signals import post_save
from django.dispatch import receiver

@receiver(post_save, sender=User)
def create_or_update_user_profile(sender, instance, created, **kwargs):
    if created:
        # Nếu là superuser thì mặc định gán quyền admin, ngược lại mặc định là student
        default_role = 'admin' if instance.is_superuser else 'student'
        UserProfile.objects.create(user=instance, role=default_role)
    else:
        if hasattr(instance, 'userprofile'):
            instance.userprofile.save()