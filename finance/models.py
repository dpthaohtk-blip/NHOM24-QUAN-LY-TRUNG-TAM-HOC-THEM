import re
from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models, transaction
from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver
from django.utils import timezone

BILLING_MONTH_RE = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")


class Invoice(models.Model):
    STATUS_CHOICES = [
        ("UNPAID", "Chưa thanh toán"),
        ("PARTIAL", "Thanh toán một phần"),
        ("PAID", "Đã thanh toán"),
        ("OVERDUE", "Quá hạn"),
    ]

    invoice_code = models.CharField(max_length=30, unique=True, verbose_name="Mã hóa đơn")
    # Giữ student_name / student_code / class_name để tương thích dữ liệu lịch sử & biên lai cũ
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
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default="UNPAID", verbose_name="Trạng thái")
    note = models.TextField(blank=True, verbose_name="Ghi chú")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            # Chống trùng hóa đơn theo học viên - lớp - kỳ thu
            models.UniqueConstraint(
                fields=["student_code", "course_class", "billing_month"],
                condition=models.Q(course_class__isnull=False),
                name="uniq_invoice_class_month",
            ),
            models.UniqueConstraint(
                fields=["student_code", "class_name", "billing_month"],
                condition=models.Q(course_class__isnull=True),
                name="uniq_legacy_invoice_month",
            ),
            # Ràng buộc toàn vẹn số tiền ở tầng DB (QLTTHT-39)
            models.CheckConstraint(
                condition=models.Q(tuition_fee__gte=0),
                name="chk_invoice_tuition_fee_non_negative",
            ),
            models.CheckConstraint(
                condition=models.Q(discount__gte=0),
                name="chk_invoice_discount_non_negative",
            ),
            models.CheckConstraint(
                condition=models.Q(discount__lte=models.F("tuition_fee")),
                name="chk_invoice_discount_lte_tuition",
            ),
            models.CheckConstraint(
                condition=models.Q(total_amount__gte=0),
                name="chk_invoice_total_amount_non_negative",
            ),
            models.CheckConstraint(
                condition=models.Q(paid_amount__gte=0),
                name="chk_invoice_paid_amount_non_negative",
            ),
        ]

    def calculate_status(self):
        """Suy ra trạng thái hóa đơn dựa trên số tiền đã thu và hạn thanh toán."""
        if self.paid_amount >= self.total_amount:
            return "PAID"
        if self.due_date and self.due_date < timezone.localdate():
            return "OVERDUE"
        if self.paid_amount > 0:
            return "PARTIAL"
        return "UNPAID"

    def clean(self):
        """Kiểm tra tính hợp lệ dữ liệu hóa đơn (dùng trong Admin/Form/full_clean)."""
        errors = {}

        if not self.billing_month or not BILLING_MONTH_RE.match(str(self.billing_month)):
            errors["billing_month"] = "Kỳ thu phải có định dạng YYYY-MM (tháng từ 01 đến 12)."

        tuition = Decimal(self.tuition_fee or 0)
        discount = Decimal(self.discount or 0)

        if tuition < 0:
            errors["tuition_fee"] = "Học phí gốc không được âm."
        if discount < 0:
            errors["discount"] = "Số tiền miễn giảm không được âm."
        if tuition >= 0 and discount > tuition:
            errors["discount"] = "Số tiền miễn giảm không được vượt quá học phí gốc."

        # Không cho phép giảm tổng phải thu xuống thấp hơn tổng tiền Payment đã thu thực tế
        if self.pk and tuition >= 0 and 0 <= discount <= tuition:
            new_total = tuition - discount
            actual_paid = self.payments.aggregate(
                total=models.Sum("amount", default=Decimal("0"))
            )["total"]
            if new_total < actual_paid:
                errors["discount"] = (
                    f"Tổng phải thu mới ({new_total:,.0f}đ) không được nhỏ hơn "
                    f"tổng tiền đã thu ({actual_paid:,.0f}đ)."
                )

        if errors:
            raise ValidationError(errors)

    def save(self, *args, **kwargs):
        # Luôn tính lại tổng phải thu và trạng thái để tránh lệch dữ liệu
        self.total_amount = max(Decimal(self.tuition_fee) - Decimal(self.discount), Decimal("0"))
        self.status = self.calculate_status()

        # Nếu caller dùng update_fields, đảm bảo total_amount và status cũng được lưu kèm
        update_fields = kwargs.get("update_fields")
        if update_fields is not None:
            fields = set(update_fields)
            if fields & {"tuition_fee", "discount", "paid_amount", "due_date"}:
                fields.update({"total_amount", "status"})
                kwargs["update_fields"] = list(fields)

        super().save(*args, **kwargs)

    @classmethod
    def refresh_statuses(cls, queryset=None):
        """Đồng bộ hàng loạt trạng thái hóa đơn bằng một câu SQL UPDATE duy nhất."""
        if queryset is None:
            queryset = cls.objects.all()

        new_status = models.Case(
            models.When(
                paid_amount__gte=models.F("total_amount"),
                then=models.Value("PAID"),
            ),
            models.When(
                due_date__lt=timezone.localdate(),
                then=models.Value("OVERDUE"),
            ),
            models.When(
                paid_amount__gt=0,
                then=models.Value("PARTIAL"),
            ),
            default=models.Value("UNPAID"),
            output_field=models.CharField(max_length=15),
        )

        return queryset.exclude(status=new_status).update(status=new_status)

    @property
    def remaining_amount(self):
        return max(self.total_amount - self.paid_amount, 0)

    def __str__(self):
        return f"{self.invoice_code} - {self.student_name} ({self.billing_month})"


class Payment(models.Model):
    METHOD_CHOICES = [
        ("CASH", "Tiền mặt"),
        ("TRANSFER", "Chuyển khoản"),
    ]

    # Dùng PROTECT để không bao giờ xóa nhầm hóa đơn làm mất lịch sử thanh toán (QLTTHT-39)
    invoice = models.ForeignKey(
        Invoice,
        on_delete=models.PROTECT,
        related_name="payments",
        verbose_name="Hóa đơn",
    )
    amount = models.DecimalField(max_digits=12, decimal_places=0, verbose_name="Số tiền thu")
    payment_method = models.CharField(
        max_length=20, choices=METHOD_CHOICES, default="CASH", verbose_name="Hình thức"
    )
    payment_date = models.DateTimeField(default=timezone.now, verbose_name="Ngày thu")
    collected_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="Người thu",
    )
    note = models.CharField(max_length=255, blank=True, verbose_name="Ghi chú giao dịch")

    class Meta:
        constraints = [
            # Chặn thanh toán <= 0 ngay ở tầng database (QLTTHT-39)
            models.CheckConstraint(
                condition=models.Q(amount__gt=0),
                name="chk_payment_amount_positive",
            ),
        ]

    def clean(self):
        """Chặn số tiền <= 0 và chặn thu vượt tổng phải thu (kể cả khi sửa trong Admin)."""
        if self.amount is None or Decimal(self.amount) <= 0:
            raise ValidationError({"amount": "Số tiền thu phải lớn hơn 0."})

        if self.invoice_id:
            other_paid = (
                Payment.objects.filter(invoice_id=self.invoice_id)
                .exclude(pk=self.pk)
                .aggregate(total=models.Sum("amount", default=Decimal("0")))["total"]
            )
            remaining = max(self.invoice.total_amount - other_paid, Decimal("0"))
            if Decimal(self.amount) > remaining:
                raise ValidationError(
                    {
                        "amount": (
                            f"Số tiền thu ({Decimal(self.amount):,.0f}đ) vượt quá "
                            f"số tiền còn nợ ({remaining:,.0f}đ)."
                        )
                    }
                )

    def __str__(self):
        return f"Thu {self.amount}đ - {self.invoice.invoice_code}"


@receiver(post_save, sender=Payment)
@receiver(post_delete, sender=Payment)
def update_invoice_payment(sender, instance, using, **kwargs):
    """Tự động tính lại paid_amount và status của hóa đơn mỗi khi thêm/sửa/xóa Payment."""
    if kwargs.get("raw", False):
        return

    with transaction.atomic(using=using):
        invoice = (
            Invoice.objects.using(using)
            .select_for_update()
            .filter(pk=instance.invoice_id)
            .first()
        )
        if invoice is None:
            return

        total_paid = (
            Payment.objects.using(using)
            .filter(invoice_id=invoice.pk)
            .aggregate(total=models.Sum("amount", default=Decimal("0")))["total"]
        )

        invoice.paid_amount = total_paid
        Invoice.objects.using(using).filter(pk=invoice.pk).update(
            paid_amount=total_paid,
            status=invoice.calculate_status(),
        )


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