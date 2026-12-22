from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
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
from django.conf import settings
from django.core.exceptions import ValidationError
from django.utils import timezone


class CourseClass(models.Model):
    STATUS_CHOICES = [
        ("planned", "Sắp khai giảng"),
        ("active", "Đang học"),
        ("completed", "Đã kết thúc"),
        ("cancelled", "Đã hủy"),
    ]

    code = models.CharField(max_length=30, unique=True, verbose_name="Mã lớp học")
    name = models.CharField(max_length=150, verbose_name="Tên lớp học")
    subject = models.ForeignKey(
        Subject,
        on_delete=models.PROTECT,
        related_name="course_classes",
        verbose_name="Môn học",
    )
    room = models.ForeignKey(
        Room,
        on_delete=models.PROTECT,
        related_name="course_classes",
        verbose_name="Phòng học",
    )
    teacher = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="teaching_classes",
        verbose_name="Giáo viên phụ trách",
    )
    schedule_text = models.CharField(
        max_length=200,
        blank=True,
        verbose_name="Lịch học",
    )
    tuition_fee = models.DecimalField(
        max_digits=12,
        decimal_places=0,
        default=0,
        validators=[MinValueValidator(0)],
        verbose_name="Học phí khóa học (VNĐ)",
    )
    start_date = models.DateField(null=True, blank=True, verbose_name="Ngày khai giảng")
    
    start_date = models.DateField(null=True, blank=True, verbose_name="Ngày khai giảng")
    
    start_date = models.DateField(null=True, blank=True, verbose_name="Ngày khai giảng")
    end_date = models.DateField(null=True, blank=True, verbose_name="Ngày kết thúc")
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="planned",
        verbose_name="Trạng thái lớp",
    )
    is_active = models.BooleanField(default=True, verbose_name="Đang mở")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Lớp học"
        verbose_name_plural = "Danh sách lớp học"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.code} - {self.name}"

    def active_enrollment_count(self):
        return self.enrollments.filter(status="active").count()

    def available_seats(self):
        return max(0, self.room.capacity - self.active_enrollment_count())

    def clean(self):
        if self.room_id and self.pk:
            current_active = self.enrollments.filter(status="active").count()
            if current_active > self.room.capacity:
                raise ValidationError(
                    f"Phòng {self.room.name} chỉ có sức chứa {self.room.capacity} HV, "
                    f"hiện lớp đã có {current_active} HV đang học."
                )


class Enrollment(models.Model):
    STATUS_CHOICES = [
        ("active", "Đang học"),
        ("reserved", "Bảo lưu"),
        ("transferred", "Đã chuyển lớp"),
        ("dropped", "Nghỉ học"),
    ]

    course_class = models.ForeignKey(
        CourseClass,
        on_delete=models.CASCADE,
        related_name="enrollments",
        verbose_name="Lớp học",
    )
    student = models.ForeignKey(
        StudentProfile,
        on_delete=models.CASCADE,
        related_name="enrollments",
        verbose_name="Học viên",
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="active",
        verbose_name="Trạng thái ghi danh",
    )
    discount_percent = models.PositiveSmallIntegerField(
        default=0,
        blank=True,
        validators=[MaxValueValidator(100)],
        verbose_name="Giảm học phí (%)",
    )
    note = models.TextField(blank=True, verbose_name="Ghi chú (chuyển lớp / bảo lưu)")
    enrolled_at = models.DateTimeField(default=timezone.now, verbose_name="Ngày ghi danh")
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Ghi danh học viên"
        verbose_name_plural = "Danh sách ghi danh"
        ordering = ["-enrolled_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["course_class", "student"],
                name="unique_student_per_course_class",
            )
        ]

    def __str__(self):
        return f"{self.student} -> {self.course_class} ({self.get_status_display()})"

    def clean(self):
        if self.status == "active" and self.course_class_id:
            qs = Enrollment.objects.filter(
                course_class=self.course_class,
                status="active",
            )
            if self.pk:
                qs = qs.exclude(pk=self.pk)
            if qs.count() >= self.course_class.room.capacity:
                raise ValidationError(
                    f"Lớp {self.course_class.code} đã đủ sĩ số tối đa "
                    f"({self.course_class.room.capacity} HV theo sức chứa phòng {self.course_class.room.name})."
                )

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

class TeacherProfile(models.Model):
    """Hồ sơ nhân sự Giáo viên: lưu chuyên môn, bằng cấp và đơn giá thù lao mỗi buổi dạy."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="teacher_profile",
        verbose_name="Tài khoản đăng nhập",
    )
    teacher_code = models.CharField(
        max_length=20,
        unique=True,
        verbose_name="Mã giáo viên",
    )
    full_name = models.CharField(
        max_length=150,
        verbose_name="Họ và tên giáo viên",
    )
    phone = models.CharField(
        max_length=15,
        blank=True,
        verbose_name="Số điện thoại",
    )
    specialization = models.CharField(
        max_length=150,
        verbose_name="Chuyên môn giảng dạy",
    )
    degree = models.CharField(
        max_length=150,
        blank=True,
        verbose_name="Bằng cấp / Học vị",
    )
    hourly_rate = models.DecimalField(
        max_digits=12,
        decimal_places=0,
        default=250000,
        validators=[MinValueValidator(0)],
        verbose_name="Đơn giá lương / buổi (VNĐ)",
    )
    bio = models.TextField(
        blank=True,
        verbose_name="Tiểu sử / Ghi chú",
    )
    is_active = models.BooleanField(
        default=True,
        verbose_name="Đang giảng dạy",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Hồ sơ giáo viên"
        verbose_name_plural = "Danh sách giáo viên"
        ordering = ["teacher_code"]

    def __str__(self):
        return f"{self.teacher_code} - {self.full_name} ({self.specialization})"