from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from catalog.models import CourseClass, Room, StudentProfile


class LessonSession(models.Model):
    """
    Lưu từng buổi học cụ thể của một lớp kèm nội dung bài giảng / bài tập về nhà.
    Đặt tên trường (teacher, lesson_date, status) khớp với hook trong
    finance/views.py (sync_payrolls_from_lesson_sessions) để tính lương tự động.
    """

    STATUS_CHOICES = [
        ("SCHEDULED", "Chưa diễn ra"),
        ("COMPLETED", "Đã hoàn thành"),
        ("CANCELLED", "Đã hủy"),
    ]

    course_class = models.ForeignKey(
        CourseClass,
        on_delete=models.CASCADE,
        related_name="sessions",
        verbose_name="Lớp học",
    )
    lesson_date = models.DateField(verbose_name="Ngày học")
    start_time = models.TimeField(verbose_name="Giờ bắt đầu")
    end_time = models.TimeField(verbose_name="Giờ kết thúc")
    teacher = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="lesson_sessions",
        verbose_name="Giáo viên phụ trách buổi học",
    )
    room = models.ForeignKey(
        Room,
        on_delete=models.PROTECT,
        related_name="lesson_sessions",
        verbose_name="Phòng học",
    )
    lesson_topic = models.CharField(
        max_length=255,
        blank=True,
        verbose_name="Nội dung bài giảng / Bài tập về nhà",
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="SCHEDULED",
        verbose_name="Trạng thái buổi học",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Buổi học"
        verbose_name_plural = "Danh sách buổi học"
        ordering = ["lesson_date", "start_time"]

    def clean(self):
        if self.start_time and self.end_time and self.start_time >= self.end_time:
            raise ValidationError("Giờ bắt đầu phải trước giờ kết thúc.")

    def __str__(self):
        return f"{self.course_class.code} | {self.lesson_date} ({self.start_time:%H:%M}-{self.end_time:%H:%M})"


class Attendance(models.Model):
    """
    Bản ghi điểm danh của từng học viên trong một buổi học.
    Hỗ trợ tách Vắng có phép / Vắng không phép theo đặc tả, đồng thời giữ mã 'absent' tương thích cũ.
    """

    STATUS_CHOICES = [
        ("present", "Có mặt"),
        ("absent_excused", "Vắng có phép"),
        ("absent_unexcused", "Vắng không phép"),
        ("late", "Đi muộn"),
        ("absent", "Vắng"),
    ]

    UI_STATUS_CHOICES = [
        ("present", "Có mặt"),
        ("absent_excused", "Vắng có phép"),
        ("absent_unexcused", "Vắng không phép"),
        ("late", "Đi muộn"),
    ]

    session = models.ForeignKey(
        LessonSession,
        on_delete=models.CASCADE,
        related_name="attendances",
        verbose_name="Buổi học",
    )
    student = models.ForeignKey(
        StudentProfile,
        on_delete=models.CASCADE,
        related_name="attendances",
        verbose_name="Học viên",
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="present",
        verbose_name="Trạng thái điểm danh",
    )
    note = models.CharField(
        max_length=255,
        blank=True,
        verbose_name="Nhận xét / Ghi chú buổi học",
    )
    marked_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="marked_attendances",
        verbose_name="Người điểm danh",
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Điểm danh"
        verbose_name_plural = "Sổ điểm danh"
        constraints = [
            models.UniqueConstraint(
                fields=["session", "student"],
                name="unique_attendance_per_session_student",
            )
        ]

    def __str__(self):
        return f"{self.student.full_name} - {self.session.lesson_date}: {self.get_status_display()}"


class ExamScore(models.Model):
    """
    Điểm kiểm tra định kỳ của học viên theo lớp và tên bài kiểm tra.
    Ràng buộc unique theo (course_class, student, exam_name) tránh nhập trùng.
    """

    course_class = models.ForeignKey(
        CourseClass,
        on_delete=models.CASCADE,
        related_name="exam_scores",
        verbose_name="Lớp học",
    )
    student = models.ForeignKey(
        StudentProfile,
        on_delete=models.CASCADE,
        related_name="exam_scores",
        verbose_name="Học viên",
    )
    exam_name = models.CharField(
        max_length=150,
        verbose_name="Tên bài kiểm tra",
    )
    score = models.DecimalField(
        max_digits=4,
        decimal_places=2,
        validators=[MinValueValidator(0), MaxValueValidator(10)],
        verbose_name="Điểm (0 - 10)",
    )
    comment = models.CharField(
        max_length=255,
        blank=True,
        verbose_name="Nhận xét",
    )
    exam_date = models.DateField(null=True, blank=True, verbose_name="Ngày kiểm tra")
    graded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="graded_scores",
        verbose_name="Người nhập điểm",
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Bảng điểm"
        verbose_name_plural = "Danh sách điểm kiểm tra"
        ordering = ["-updated_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["course_class", "student", "exam_name"],
                name="unique_score_per_class_student_exam",
            )
        ]

    def __str__(self):
        return f"{self.student.full_name} - {self.exam_name}: {self.score}"