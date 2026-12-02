from django.contrib import admin
from .models import Invoice, Payment


class PaymentInline(admin.TabularInline):
    model = Payment
    extra = 1


@admin.register(Invoice)
class InvoiceAdmin(admin.ModelAdmin):
    list_display = ('invoice_code', 'student_name', 'class_name', 'billing_month', 'total_amount', 'paid_amount', 'status', 'due_date')
    list_filter = ('status', 'billing_month')
    search_fields = ('invoice_code', 'student_name', 'student_code', 'class_name')
    inlines = [PaymentInline]


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ('invoice', 'amount', 'payment_method', 'payment_date', 'collected_by')
    list_filter = ('payment_method', 'payment_date')
