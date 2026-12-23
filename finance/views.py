from django.shortcuts import render
from django.http import HttpResponse
from user_accounts.decorators import role_required
import uuid
from datetime import date
from decimal import Decimal
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.db.models import F, Sum
from django.db.models.functions import Greatest
from catalog.models import CourseClass
from .models import Invoice, Payment


@role_required(allowed_roles=['admin', 'staff'])
def invoice_list(request):
    status_filter = request.GET.get('status', '')
    month_filter = request.GET.get('month', '')

    class_filter = request.GET.get('class_name', '')
    # Hóa đơn lưu tên lớp tại thời điểm lập, kể cả khi lớp đã đổi tên.
    class_names = CourseClass.objects.order_by().values_list('name', flat=True).union(
        Invoice.objects.order_by().values_list('class_name', flat=True)
    ).order_by('name')

    invoices = Invoice.objects.all()
    if class_filter:
        invoices = invoices.filter(class_name=class_filter)
    if status_filter:
        invoices = invoices.filter(status=status_filter)
    if month_filter:
        invoices = invoices.filter(billing_month=month_filter)

    summary = invoices.aggregate(
        total_expected=Sum('total_amount', default=0),
        total_collected=Sum('paid_amount', default=0),
        # Không bù tiền đóng dư của học viên này vào công nợ của học viên khác.
        total_remaining=Sum(
            Greatest(F('total_amount') - F('paid_amount'), Decimal('0')), default=0
        ),
    )

    context = {
        'invoices': invoices,
        'class_names': class_names,
        'class_filter': class_filter,
        'status_filter': status_filter,
        'month_filter': month_filter,
        'summary': summary,
    }
    return render(request, 'finance/invoice_list.html', context)

@role_required(allowed_roles=['admin', 'staff'])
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

@role_required(allowed_roles=['admin', 'staff'])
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

@role_required(allowed_roles=['admin', 'staff'])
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

from decimal import Decimal
from django.contrib import messages
from django.db.models import Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST
from .models import TeacherPayroll

@role_required(allowed_roles=['admin', 'staff'])
def payroll_list(request):
    selected_month = request.GET.get("month", "").strip()
    selected_status = request.GET.get("status", "").strip()

    queryset = TeacherPayroll.objects.all()
    if selected_month:
        queryset = queryset.filter(billing_month=selected_month)
    if selected_status:
        queryset = queryset.filter(status=selected_status)

    summary = queryset.aggregate(
        total_payroll=Sum("total_salary"),
        total_sessions=Sum("sessions_taught"),
    )

    context = {
        "payrolls": queryset,
        "selected_month": selected_month,
        "selected_status": selected_status,
        "status_choices": TeacherPayroll.STATUS_CHOICES,
        "total_payroll": summary["total_payroll"] or Decimal("0"),
        "total_sessions": summary["total_sessions"] or 0,
        "default_month": timezone.now().strftime("%Y-%m"),
    }
    return render(request, "finance/payroll_list.html", context)

@role_required(allowed_roles=['admin', 'staff'])
@require_POST
def generate_payroll_view(request):
    billing_month = request.POST.get("billing_month", "").strip()
    teacher_code = request.POST.get("teacher_code", "").strip()
    teacher_name = request.POST.get("teacher_name", "").strip()
    sessions_raw = request.POST.get("sessions_taught", "0").strip()
    rate_raw = request.POST.get("rate_per_session", "0").strip()
    bonus_raw = request.POST.get("bonus", "0").strip()
    deduction_raw = request.POST.get("deduction", "0").strip()

    if not billing_month or not teacher_code or not teacher_name:
        messages.error(request, "Vui lòng nhập đầy đủ kỳ lương, mã giáo viên và tên giáo viên.")
        return redirect("finance:payroll_list")

    try:
        sessions_taught = max(int(sessions_raw or 0), 0)
        rate_per_session = Decimal(rate_raw or "0")
        bonus = Decimal(bonus_raw or "0")
        deduction = Decimal(deduction_raw or "0")
    except Exception:
        messages.error(request, "Số buổi hoặc mức tiền không hợp lệ.")
        return redirect("finance:payroll_list")

    payroll_code = f"LUONG-{billing_month.replace('-', '')}-{teacher_code}"
    payroll, created = TeacherPayroll.objects.get_or_create(
        teacher_code=teacher_code,
        billing_month=billing_month,
        defaults={
            "payroll_code": payroll_code,
            "teacher_name": teacher_name,
            "sessions_taught": sessions_taught,
            "rate_per_session": rate_per_session,
            "bonus": bonus,
            "deduction": deduction,
        },
    )
    if not created:
        payroll.teacher_name = teacher_name
        payroll.sessions_taught = sessions_taught
        payroll.rate_per_session = rate_per_session
        payroll.bonus = bonus
        payroll.deduction = deduction
        payroll.save()
        messages.success(request, f"Đã cập nhật bảng lương {payroll.payroll_code}.")
    else:
        messages.success(request, f"Đã tạo bảng lương {payroll.payroll_code}.")

    return redirect(f"/finance/payrolls/?month={billing_month}")


@role_required(allowed_roles=['admin', 'staff'])
@require_POST
def update_payroll_status(request, payroll_id):
    payroll = get_object_or_404(TeacherPayroll, pk=payroll_id)
    new_status = request.POST.get("status", "").strip()
    valid_statuses = {code for code, _ in TeacherPayroll.STATUS_CHOICES}

    if new_status in valid_statuses:
        payroll.status = new_status
        payroll.save()
        messages.success(request, f"Đã cập nhật trạng thái cho {payroll.payroll_code}.")
    else:
        messages.error(request, "Trạng thái bảng lương không hợp lệ.")

    return redirect(request.META.get("HTTP_REFERER", "finance:payroll_list"))


import json
from decimal import Decimal
from django.db.models import Sum
from django.shortcuts import render
from django.utils import timezone
from .models import Invoice, Payment, TeacherPayroll


@role_required(allowed_roles=['admin', 'staff'])
def finance_dashboard(request):
    selected_month = request.GET.get("month", "").strip()

    invoices_qs = Invoice.objects.all()
    payments_qs = Payment.objects.select_related("invoice")
    payrolls_qs = TeacherPayroll.objects.all()

    if selected_month:
        invoices_qs = invoices_qs.filter(billing_month=selected_month)
        payments_qs = payments_qs.filter(invoice__billing_month=selected_month)
        payrolls_qs = payrolls_qs.filter(billing_month=selected_month)

    invoice_stats = invoices_qs.aggregate(
        total_billed=Sum("total_amount"),
        total_paid_invoice=Sum("paid_amount"),
    )
    payment_stats = payments_qs.aggregate(total_collected=Sum("amount"))
    payroll_stats = payrolls_qs.aggregate(total_payroll=Sum("total_salary"))

    total_billed = invoice_stats["total_billed"] or Decimal("0")
    total_collected = payment_stats["total_collected"] or invoice_stats["total_paid_invoice"] or Decimal("0")
    total_unpaid = max(total_billed - total_collected, Decimal("0"))
    total_payroll = payroll_stats["total_payroll"] or Decimal("0")
    net_balance = total_collected - total_payroll

    # Tổng hợp dữ liệu biểu đồ theo tháng (tối đa 6 kỳ gần nhất)
    months = sorted(
        set(Invoice.objects.values_list("billing_month", flat=True))
        | set(TeacherPayroll.objects.values_list("billing_month", flat=True))
    )[-6:]

    revenue_by_month = dict(
        Invoice.objects.filter(billing_month__in=months)
        .values("billing_month")
        .annotate(total=Sum("paid_amount"))
        .values_list("billing_month", "total")
    )
    payroll_by_month = dict(
        TeacherPayroll.objects.filter(billing_month__in=months)
        .values("billing_month")
        .annotate(total=Sum("total_salary"))
        .values_list("billing_month", "total")
    )

    chart_labels = months
    chart_revenue = [float(revenue_by_month.get(m) or 0) for m in months]
    chart_payroll = [float(payroll_by_month.get(m) or 0) for m in months]

    context = {
        "selected_month": selected_month,
        "default_month": timezone.now().strftime("%Y-%m"),
        "total_billed": total_billed,
        "total_collected": total_collected,
        "total_unpaid": total_unpaid,
        "total_payroll": total_payroll,
        "net_balance": net_balance,
        "chart_labels_json": json.dumps(chart_labels),
        "chart_revenue_json": json.dumps(chart_revenue),
        "chart_payroll_json": json.dumps(chart_payroll),
    }
    return render(request, "finance/dashboard.html", context)

@role_required(allowed_roles=['student'])
def my_invoices(request):
    """Trang tra cứu học phí, công nợ và lịch sử thanh toán dành riêng cho Học viên."""
    student_profile = getattr(request.user, 'student_profile', None)
    month_filter = request.GET.get('month', '').strip()
    status_filter = request.GET.get('status', '').strip()

    # Trường hợp tài khoản học viên chưa được gắn với hồ sơ StudentProfile -> hiển thị thông báo an toàn
    if student_profile is None:
        return render(
            request,
            'finance/my_invoices.html',
            {
                'student_profile': None,
                'invoices': Invoice.objects.none(),
                'summary': {'total_expected': 0, 'total_collected': 0, 'total_remaining': 0},
                'month_filter': month_filter,
                'status_filter': status_filter,
            },
        )

    # Chỉ lọc đúng hóa đơn thuộc mã học viên của người dùng đang đăng nhập
    invoices = (
        Invoice.objects
        .prefetch_related('payments')
        .filter(student_code=student_profile.student_code)
    )
    if month_filter:
        invoices = invoices.filter(billing_month=month_filter)
    if status_filter:
        invoices = invoices.filter(status=status_filter)

    summary = invoices.aggregate(
        total_expected=Sum('total_amount', default=0),
        total_collected=Sum('paid_amount', default=0),
        total_remaining=Sum(
            Greatest(F('total_amount') - F('paid_amount'), Decimal('0')),
            default=0,
        ),
    )

    return render(
        request,
        'finance/my_invoices.html',
        {
            'student_profile': student_profile,
            'invoices': invoices,
            'summary': summary,
            'month_filter': month_filter,
            'status_filter': status_filter,
        },
    )