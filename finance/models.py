from django.db import models
from django.conf import settings
from django.utils import timezone
from decimal import Decimal

class Invoice(models.Model):
    STATUS_CHOICES = [
        ('UNPAID', 'Chưa thanh toán'),
        ('PARTIAL', 'Thanh toán một phần'),
        ('PAID', 'Đã thanh toán'),
        ('OVERDUE', 'Quá hạn'),
    ]

    invoice_code = models.CharField(max_length=30, unique=True, verbose_name="Mã hóa đơn")
    # Sau khi Thành viên 2 và 3 merge code, có thể thay 2 trường dưới bằng ForeignKey tới StudentProfile và CourseClass
    student_name = models.CharField(max_length=150, verbose_name="Tên học viên")
    student_code = models.CharField(max_length=50, blank=True, verbose_name="Mã học viên")
    class_name = models.CharField(max_length=150, verbose_name="Tên lớp học")
    course_class = models.ForeignKey(
        "catalog.CourseClass",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="invoices",
        verbose_name="Lớp học liên kết",
    )

    billing_month = models.CharField(max_length=7, verbose_name="Kỳ thu (YYYY-MM)")  # Ví dụ: 2026-12
    tuition_fee = models.DecimalField(max_digits=12, decimal_places=0, verbose_name="Học phí gốc")
    discount = models.DecimalField(max_digits=12, decimal_places=0, default=0, verbose_name="Miễn giảm")
    total_amount = models.DecimalField(max_digits=12, decimal_places=0, verbose_name="Tổng phải thu")
    paid_amount = models.DecimalField(max_digits=12, decimal_places=0, default=0, verbose_name="Đã thanh toán")

    due_date = models.DateField(verbose_name="Hạn thanh toán")
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='UNPAID', verbose_name="Trạng thái")
    note = models.TextField(blank=True, verbose_name="Ghi chú")
    created_at = models.DateTimeField(auto_now_add=True)

    
    class Meta:
        ordering = ['-created_at']

        constraints = [
            models.UniqueConstraint(
                fields=[
                    'student_code',
                    'course_class',
                    'billing_month'
                ],
                condition=models.Q(course_class__isnull=False),
                name='uniq_invoice_class_month',
            ),
            models.UniqueConstraint(
                fields=[
                    'student_code',
                    'class_name',
                    'billing_month'
                ],
                condition=models.Q(course_class__isnull=True),
                name='uniq_legacy_invoice_month',
            ),
        ]


    def save(self, *args, **kwargs):
        self.total_amount = max(self.tuition_fee - self.discount, 0)
        if self.paid_amount >= self.total_amount:
            self.status = 'PAID'
        elif self.paid_amount > 0:
            self.status = 'PARTIAL'
        elif self.due_date and self.due_date < timezone.localdate():
            self.status = 'OVERDUE'
        else:
            self.status = 'UNPAID'
        super().save(*args, **kwargs)

    @property
    def remaining_amount(self):
        return max(self.total_amount - self.paid_amount, 0)

    def __str__(self):
        return f"{self.invoice_code} - {self.student_name} ({self.billing_month})"


class Payment(models.Model):
    METHOD_CHOICES = [
        ('CASH', 'Tiền mặt'),
        ('TRANSFER', 'Chuyển khoản'),
    ]

    invoice = models.ForeignKey(Invoice, on_delete=models.CASCADE, related_name='payments', verbose_name="Hóa đơn")
    amount = models.DecimalField(max_digits=12, decimal_places=0, verbose_name="Số tiền thu")
    payment_method = models.CharField(max_length=20, choices=METHOD_CHOICES, default='CASH', verbose_name="Hình thức")
    payment_date = models.DateTimeField(default=timezone.now, verbose_name="Ngày thu")
    collected_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Người thu"
    )
    note = models.CharField(max_length=255, blank=True, verbose_name="Ghi chú giao dịch")

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        # Tự động cộng dồn số tiền đã trả và cập nhật trạng thái hóa đơn
        total_paid = sum(p.amount for p in self.invoice.payments.all())
        self.invoice.paid_amount = total_paid
        self.invoice.save()

    def delete(self, *args, **kwargs):
        invoice = self.invoice
        super().delete(*args, **kwargs)
        # Khi xóa phiếu thu, tính lại tổng tiền đã đóng và trạng thái hóa đơn
        invoice.paid_amount = sum(p.amount for p in invoice.payments.all())
        invoice.save()

    def __str__(self):
        return f"Thu {self.amount}đ - {self.invoice.invoice_code}"

class TeacherPayroll(models.Model):
    STATUS_CHOICES = [
        ("DRAFT", "Nháp"),
        ("APPROVED", "Đã duyệt"),
        ("PAID", "Đã chi lương"),
    ]

    payroll_code = models.CharField(max_length=30, unique=True)
    teacher_name = models.CharField(max_length=120)
    teacher_code = models.CharField(max_length=30, blank=True)
    billing_month = models.CharField(max_length=7)  # Định dạng YYYY-MM, ví dụ "2026-12"
    sessions_taught = models.PositiveIntegerField(default=0)
    rate_per_session = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    bonus = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    deduction = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    total_salary = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default="DRAFT")
    paid_date = models.DateField(null=True, blank=True)
    note = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-billing_month", "teacher_name"]
        constraints = [
            models.UniqueConstraint(
                fields=["teacher_code", "billing_month"],
                name="unique_teacher_payroll_per_month",
            )
        ]

    def save(self, *args, **kwargs):
        sessions_amount = Decimal(self.sessions_taught) * self.rate_per_session
        net_salary = sessions_amount + self.bonus - self.deduction
        self.total_salary = max(net_salary, Decimal("0.00"))
        # Dùng timezone.localdate() để đồng bộ múi giờ Việt Nam đã cấu hình trong settings.py
        if self.status == "PAID" and self.paid_date is None:
            self.paid_date = timezone.localdate()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.payroll_code} - {self.teacher_name} ({self.billing_month})"