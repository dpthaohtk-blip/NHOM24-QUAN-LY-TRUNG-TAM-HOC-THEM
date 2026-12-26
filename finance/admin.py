from django.contrib import admin
from .models import Invoice, Payment, TeacherPayroll


class PaymentInline(admin.TabularInline):
    model = Payment
    extra = 1


@admin.register(Invoice)
class InvoiceAdmin(admin.ModelAdmin):
    list_display = (
        "invoice_code",
        "student_name",
        "class_name",
        "billing_month",
        "total_amount",
        "paid_amount",
        "status",
        "due_date",
    )
    list_filter = ("status", "billing_month")
    search_fields = ("invoice_code", "student_name", "student_code", "class_name")
    # Khóa các trường tự tính để Admin không thể sửa tay làm lệch dữ liệu hóa đơn (QLTTHT-39)
    readonly_fields = ("total_amount", "paid_amount", "status", "created_at")
    inlines = [PaymentInline]


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ("invoice", "amount", "payment_method", "payment_date", "collected_by")
    list_filter = ("payment_method", "payment_date")


@admin.register(TeacherPayroll)
class TeacherPayrollAdmin(admin.ModelAdmin):
    list_display = (
        "payroll_code",
        "teacher_name",
        "billing_month",
        "sessions_taught",
        "rate_per_session",
        "total_salary",
        "status",
    )
    list_filter = ("billing_month", "status")
    search_fields = ("payroll_code", "teacher_name", "teacher_code")