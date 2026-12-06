from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models


class Subject(models.Model):
    code = models.CharField(
        max_length=20,
        unique=True,
        verbose_name="Mã môn học"
    )
    name = models.CharField(
        max_length=150,
        verbose_name="Tên môn học"
    )
    description = models.TextField(
        blank=True,
        verbose_name="Mô tả"
    )
    is_active = models.BooleanField(
        default=True,
        verbose_name="Đang giảng dạy"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Môn học"
        verbose_name_plural = "Danh sách môn học"
        ordering = ["code"]

    def __str__(self):
        return f"{self.code} - {self.name}"


class Room(models.Model):
    name = models.CharField(
        max_length=100,
        unique=True,
        verbose_name="Tên phòng học"
    )
    capacity = models.PositiveIntegerField(
        validators=[MinValueValidator(1)],
        verbose_name="Sức chứa tối đa"
    )
    equipment_note = models.TextField(
        blank=True,
        verbose_name="Ghi chú thiết bị"
    )
    is_active = models.BooleanField(
        default=True,
        verbose_name="Đang sử dụng"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Phòng học"
        verbose_name_plural = "Danh sách phòng học"
        ordering = ["name"]

    def __str__(self):
        return f"{self.name} (Tối đa {self.capacity} HV)"


class StudentProfile(models.Model):
    GRADE_CHOICES = [
        ("6", "Khối 6"),
        ("7", "Khối 7"),
        ("8", "Khối 8"),
        ("9", "Khối 9"),
        ("10", "Khối 10"),
        ("11", "Khối 11"),
        ("12", "Khối 12"),
        ("OTHER", "Khác"),
    ]

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="student_profile",
        verbose_name="Tài khoản đăng nhập"
    )
    student_code = models.CharField(
        max_length=20,
        unique=True,
        verbose_name="Mã học viên"
    )
    full_name = models.CharField(
        max_length=150,
        verbose_name="Họ và tên học viên"
    )
    date_of_birth = models.DateField(
        null=True,
        blank=True,
        verbose_name="Ngày sinh"
    )
    phone = models.CharField(
        max_length=15,
        blank=True,
        verbose_name="Số điện thoại học viên"
    )
    school_name = models.CharField(
        max_length=200,
        blank=True,
        verbose_name="Trường đang học"
    )
    grade_level = models.CharField(
        max_length=10,
        choices=GRADE_CHOICES,
        blank=True,
        verbose_name="Khối lớp"
    )
    parent_name = models.CharField(
        max_length=150,
        verbose_name="Họ tên phụ huynh"
    )
    parent_phone = models.CharField(
        max_length=15,
        verbose_name="Số điện thoại phụ huynh"
    )
    parent_relation = models.CharField(
        max_length=50,
        blank=True,
        verbose_name="Quan hệ với học viên"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Hồ sơ học viên"
        verbose_name_plural = "Danh sách học viên"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.student_code} - {self.full_name}"