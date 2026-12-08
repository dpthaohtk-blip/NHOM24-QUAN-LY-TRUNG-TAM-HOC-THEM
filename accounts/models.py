from django.db import models

# Create your models here.
from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    ADMIN = 'ADMIN'
    STAFF = 'STAFF'
    TEACHER = 'TEACHER'
    STUDENT = 'STUDENT'

    ROLE_CHOICES = [
        (ADMIN, 'Quản trị viên (Admin)'),
        (STAFF, 'Nhân viên (Staff)'),
        (TEACHER, 'Giáo viên (Teacher)'),
        (STUDENT, 'Học viên (Student)'),
    ]
    from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    ADMIN = 'ADMIN'
    STAFF = 'STAFF'
    TEACHER = 'TEACHER'
    STUDENT = 'STUDENT'

    ROLE_CHOICES = [
        (ADMIN, 'Quản trị viên (Admin)'),
        (STAFF, 'Nhân viên (Staff)'),
        (TEACHER, 'Giáo viên (Teacher)'),
        (STUDENT, 'Học viên (Student)'),
    ]

    role = models.CharField(
        max_length=20,
        choices=ROLE_CHOICES,
        default=STUDENT,
        verbose_name='Vai trò'
    )

    phone = models.CharField(
        max_length=15,
        blank=True,
        null=True,
        verbose_name='Số điện thoại'
    )
    address = models.CharField(
        max_length=255,
        blank=True,
        null=True,
        verbose_name='Địa chỉ'
    )

    def __str__(self):
        return f"{self.username} ({self.get_role_display()})"