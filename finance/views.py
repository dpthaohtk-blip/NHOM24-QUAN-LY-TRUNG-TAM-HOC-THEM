from django.shortcuts import render
from django.http import HttpResponse

import uuid
from datetime import date
from decimal import Decimal
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.db.models import Sum
from .models import Invoice, Payment


def invoice_list(request):
    status_filter = request.GET.get('status', '')
    month_filter = request.GET.get('month', '')

    invoices = Invoice.objects.prefetch_related('payments').all()
    if status_filter:
        invoices = invoices.filter(status=status_filter)
    if month_filter:
        invoices = invoices.filter(billing_month=month_filter)

    summary = invoices.aggregate(
        total_expected=Sum('total_amount'),
        total_collected=Sum('paid_amount')
    )

    context = {
        'invoices': invoices,
        'status_filter': status_filter,
        'month_filter': month_filter,
        'summary': summary,
    }
    return render(request, 'finance/invoice_list.html', context)


def generate_monthly_invoices(request):
    """
    Sinh hóa đơn hàng loạt cho một kỳ thu (YYYY-MM).
    Khi ghép với module Lớp học & Ghi danh (Thành viên 3), thay danh sách mẫu bên dưới bằng:
    enrollments = Enrollment.objects.select_related('student', 'course_class').filter(status='ACTIVE')
    """
    if request.method == 'POST':
        billing_month = request.POST.get('billing_month')  # VD: 2026-12
        due_date_str = request.POST.get('due_date')        # VD: 2026-12-15

        if not billing_month or not due_date_str:
            messages.error(request, "Vui lòng nhập đầy đủ kỳ thu và hạn thanh toán.")
            return redirect('finance:invoice_list')

        due_date = date.fromisoformat(due_date_str)

        # Dữ liệu ghi danh mẫu để chạy thử độc lập trước khi merge với Thành viên 3
        active_enrollments = [
            {'student_code': 'HV001', 'student_name': 'Nguyễn Văn An', 'class_name': 'Toán 10 - Cơ bản', 'fee': Decimal('800000')},
            {'student_code': 'HV002', 'student_name': 'Trần Thị Bình', 'class_name': 'Tiếng Anh 11 - Nâng cao', 'fee': Decimal('950000')},
        ]

        created_count = 0
        for item in active_enrollments:
            exists = Invoice.objects.filter(
                student_code=item['student_code'],
                class_name=item['class_name'],
                billing_month=billing_month
            ).exists()
            if not exists:
                code = f"HD-{billing_month.replace('-', '')}-{uuid.uuid4().hex[:5].upper()}"
                Invoice.objects.create(
                    invoice_code=code,
                    student_code=item['student_code'],
                    student_name=item['student_name'],
                    class_name=item['class_name'],
                    billing_month=billing_month,
                    tuition_fee=item['fee'],
                    due_date=due_date,
                )
                created_count += 1

        messages.success(request, f"Đã sinh tự động {created_count} hóa đơn cho kỳ {billing_month}.")
    return redirect('finance:invoice_list')


def record_payment(request, invoice_id):
    invoice = get_object_or_404(Invoice, id=invoice_id)
    if request.method == 'POST':
        amount = Decimal(request.POST.get('amount', '0'))
        payment_method = request.POST.get('payment_method', 'CASH')
        note = request.POST.get('note', '')

        if amount <= 0:
            messages.error(request, "Số tiền thanh toán phải lớn hơn 0.")
        else:
            Payment.objects.create(
                invoice=invoice,
                amount=amount,
                payment_method=payment_method,
                collected_by=request.user if request.user.is_authenticated else None,
                note=note,
            )
            messages.success(request, f"Đã ghi nhận thu {amount:,.0f}đ cho hóa đơn {invoice.invoice_code}.")
    return redirect('finance:invoice_list')

import uuid
from decimal import Decimal
from django.db import transaction
from .models import TeacherPayroll


@transaction.atomic
def generate_monthly_payrolls(billing_month, teacher_records):
    """
    teacher_records: danh sách dict dạng:
    {
        "teacher_code": "GV01",
        "teacher_name": "Nguyễn Văn A",
        "sessions_taught": 12,
        "rate_per_session": Decimal("250000"),
        "bonus": Decimal("0"),
        "deduction": Decimal("0"),
    }
    """
    created_or_updated = []
    for item in teacher_records:
        teacher_code = item["teacher_code"].strip()
        payroll_code = f"LUONG-{billing_month.replace('-', '')}-{teacher_code}"
        payroll, created = TeacherPayroll.objects.get_or_create(
            teacher_code=teacher_code,
            billing_month=billing_month,
            defaults={
                "payroll_code": payroll_code,
                "teacher_name": item["teacher_name"],
                "sessions_taught": item.get("sessions_taught", 0),
                "rate_per_session": Decimal(str(item.get("rate_per_session", 0))),
                "bonus": Decimal(str(item.get("bonus", 0))),
                "deduction": Decimal(str(item.get("deduction", 0))),
            },
        )
        if not created:
            payroll.teacher_name = item["teacher_name"]
            payroll.sessions_taught = item.get("sessions_taught", payroll.sessions_taught)
            payroll.rate_per_session = Decimal(str(item.get("rate_per_session", payroll.rate_per_session)))
            payroll.bonus = Decimal(str(item.get("bonus", payroll.bonus)))
            payroll.deduction = Decimal(str(item.get("deduction", payroll.deduction)))
            payroll.save()
        created_or_updated.append(payroll)
    return created_or_updated

