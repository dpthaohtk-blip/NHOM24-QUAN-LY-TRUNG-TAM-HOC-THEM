import csv
import uuid
from datetime import date
from decimal import Decimal, InvalidOperation

from django.apps import apps
from django.contrib import messages
from django.db import IntegrityError, transaction
from django.db.models import Count, F, Sum
from django.db.models.functions import Greatest
from django.http import HttpResponse, HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from catalog.models import CourseClass, Enrollment, StudentProfile
from user_accounts.decorators import role_required
from .models import Invoice, Payment, TeacherPayroll


def _parse_billing_month(billing_month: str):
    """Tách chuỗi kỳ 'YYYY-MM' thành (year, month) dạng int; trả về None nếu sai định dạng."""
    try:
        year_str, month_str = billing_month.split("-", 1)
        year, month = int(year_str), int(month_str)
        if 1 <= month <= 12:
            return year, month
    except (ValueError, AttributeError):
        return None
    return None


@role_required(allowed_roles=['admin', 'staff'])
def invoice_list(request):
    """Hiển thị danh sách hóa đơn học phí và tổng hợp phải thu / đã thu / còn nợ theo bộ lọc."""
    Invoice.refresh_statuses()
    status_filter = request.GET.get('status', '').strip()
    month_filter = request.GET.get('month', '').strip()
    class_filter = request.GET.get('class_name', '').strip()
    # Hóa đơn lưu tên lớp tại thời điểm lập, kể cả khi lớp đã đổi tên.
    class_names = CourseClass.objects.order_by().values_list('name', flat=True).union(
        Invoice.objects.order_by().values_list('class_name', flat=True)
    ).order_by('name')

    # Bổ sung prefetch_related('payments') để tối ưu truy vấn SQL
    invoices = Invoice.objects.prefetch_related('payments').all()
    if class_filter:
        invoices = invoices.filter(class_name=class_filter)
    if status_filter == 'DEBT':
        invoices = invoices.filter(paid_amount__lt=F('total_amount'))
    elif status_filter:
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
        'overdue': invoices.filter(status='OVERDUE').aggregate(
            students=Count('student_code', distinct=True),
            amount=Sum(
                F('total_amount') - F('paid_amount'),
                default=0
            ),
        ),
        'class_filter': class_filter,
        'status_filter': status_filter,
        'month_filter': month_filter,
        'summary': summary,
    }
    return render(request, 'finance/invoice_list.html', context)


@role_required(allowed_roles=['admin', 'staff'])
def export_invoices_csv(request):
    """Xuất danh sách hóa đơn học phí & công nợ ra file CSV chuẩn UTF-8 BOM mở trực tiếp bằng Excel."""
    Invoice.refresh_statuses()
    status_filter = request.GET.get('status', '').strip()
    month_filter = request.GET.get('month', '').strip()
    class_filter = request.GET.get('class_name', '').strip()

    invoices = Invoice.objects.all()
    if class_filter:
        invoices = invoices.filter(class_name=class_filter)
    if status_filter == 'DEBT':
        invoices = invoices.filter(paid_amount__lt=F('total_amount'))
    elif status_filter:
        invoices = invoices.filter(status=status_filter)
    if month_filter:
        invoices = invoices.filter(billing_month=month_filter)

    safe_month = (
        month_filter
        if len(month_filter) == 7 and _parse_billing_month(month_filter)
        else ""
    )
    filename_suffix = f"_{safe_month}" if safe_month else "_tat_ca"
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="bao_cao_hoc_phi{filename_suffix}.csv"'
    # Ghi BOM UTF-8 để Microsoft Excel trên Windows hiển thị đúng tiếng Việt có dấu
    response.write("\ufeff")

    writer = csv.writer(response)
    writer.writerow([
        "Mã hóa đơn",
        "Mã học viên",
        "Họ tên học viên",
        "Lớp học",
        "Kỳ thu",
        "Học phí gốc (VNĐ)",
        "Miễn giảm (VNĐ)",
        "Tổng phải thu (VNĐ)",
        "Đã thu (VNĐ)",
        "Còn nợ (VNĐ)",
        "Hạn thanh toán",
        "Trạng thái",
    ])
    for inv in invoices:
        writer.writerow([
            inv.invoice_code,
            inv.student_code,
            inv.student_name,
            inv.class_name,
            inv.billing_month,
            int(inv.tuition_fee),
            int(inv.discount),
            int(inv.total_amount),
            int(inv.paid_amount),
            int(inv.remaining_amount),
            inv.due_date.strftime("%d/%m/%Y") if inv.due_date else "",
            inv.get_status_display(),
        ])
    return response


def _parse_positive_money(raw_value):
    amount = Decimal(raw_value)

    if (
        not amount.is_finite()
        or amount <= 0
        or amount > Decimal("999999999999")
        or amount != amount.to_integral_value()
    ):
        raise ValueError("Số tiền không hợp lệ.")

    return amount


@role_required(allowed_roles=['admin', 'staff'])
@require_POST
def generate_monthly_invoices(request):
    """
    Sinh hóa đơn hàng loạt cho kỳ thu (YYYY-MM) từ dữ liệu ghi danh Enrollment thật trong DB,
    tự động áp dụng tỷ lệ miễn giảm học phí (discount_percent) của từng học viên.
    """
    billing_month = request.POST.get('billing_month', '').strip()
    due_date_str = request.POST.get('due_date', '').strip()
    default_fee_raw = request.POST.get('default_tuition_fee', '800000').strip()

    if (
        len(billing_month) != 7
        or not _parse_billing_month(billing_month)
        or not due_date_str
    ):
        messages.error(request, "Kỳ thu hoặc hạn thanh toán không hợp lệ.")
        return redirect('finance:invoice_list')

    try:
        due_date = date.fromisoformat(due_date_str)
        default_fee = _parse_positive_money(
              default_fee_raw or '800000'
        )
    except (ValueError, InvalidOperation):
        messages.error(request, "Hạn thanh toán hoặc mức học phí mặc định không hợp lệ.")
        return redirect('finance:invoice_list')

    active_enrollments = (
        Enrollment.objects
        .select_related('student', 'course_class')
        .filter(status='active', course_class__is_active=True)
    )

    if not active_enrollments.exists():
        messages.warning(request, "Chưa có học viên nào đang ghi danh học để sinh hóa đơn.")
        return redirect('finance:invoice_list')

    
    if Invoice.objects.filter(
        billing_month=billing_month,
        course_class__isnull=True
    ).exists():
        messages.error(
            request,
            "Kỳ thu còn hóa đơn chưa liên kết lớp học."
        )
        return redirect('finance:invoice_list')

    created_count = 0

    # Bọc transaction.atomic để tránh sinh dở dang khi xảy ra lỗi giữa vòng lặp (QLTTHT-39)
    with transaction.atomic():
        for enrollment in active_enrollments:
            student = enrollment.student
            course_class = enrollment.course_class

            class_fee = getattr(course_class, 'tuition_fee', None)
            tuition_fee = Decimal(str(class_fee)) if (class_fee and class_fee > 0) else default_fee

            # Kẹp tỷ lệ miễn giảm trong khoảng [0, 100] để tránh giảm âm hoặc vượt học phí gốc
            raw_pct = getattr(enrollment, 'discount_percent', 0) or 0
            discount_pct = min(max(Decimal(str(raw_pct)), Decimal('0')), Decimal('100'))

            discount_amount = (
                tuition_fee * discount_pct / Decimal('100')
            ).quantize(Decimal('1'))

            # Tăng từ 5 lên 8 ký tự hex để giảm tối đa nguy cơ trùng mã hóa đơn
            code = f"HD-{billing_month.replace('-', '')}-{uuid.uuid4().hex[:8].upper()}"

            try:
                # Savepoint riêng để nếu 2 nhân viên bấm cùng lúc không làm rollback toàn bộ kỳ
                with transaction.atomic():
                    invoice, created = Invoice.objects.get_or_create(
                        student_code=student.student_code,
                        course_class=course_class,
                        billing_month=billing_month,
                        defaults={
                            'invoice_code': code,
                            'student_name': student.full_name,
                            'class_name': course_class.name,
                            'tuition_fee': tuition_fee,
                            'discount': discount_amount,
                            'due_date': due_date,
                        },
                    )
            except IntegrityError:
                continue

            if created:
                created_count += 1


    messages.success(request, f"Đã sinh tự động {created_count} hóa đơn cho kỳ {billing_month}.")
    return redirect('finance:invoice_list')



@role_required(allowed_roles=['admin', 'staff'])
@require_POST
def record_payment(request, invoice_id):
    """Ghi nhận giao dịch thanh toán học phí."""

    try:
        amount = _parse_positive_money(
            request.POST.get('amount', '').strip()
        )
    except (ValueError, InvalidOperation):
        messages.error(
            request, "Số tiền thanh toán không hợp lệ."
        )
        return redirect('finance:invoice_list')

    payment_method = request.POST.get(
        'payment_method', 'CASH'
    ).strip()

    valid_methods = {
        code for code, _ in Payment.METHOD_CHOICES
    }

    if payment_method not in valid_methods:
        messages.error(
            request, "Phương thức thanh toán không hợp lệ."
        )
        return redirect('finance:invoice_list')

    note = request.POST.get('note', '').strip()

    if len(note) > 255:
        messages.error(
            request, "Ghi chú không được vượt quá 255 ký tự."
        )
        return redirect('finance:invoice_list')
       # Khóa dòng Invoice và tính lại tổng đã thu từ Payment thật để chặn thu dư ngay cả khi
    # trường paid_amount bị lệch dữ liệu (QLTTHT-39)
    with transaction.atomic():
        invoice = get_object_or_404(
            Invoice.objects.select_for_update(),
            pk=invoice_id,
        )
        actual_paid = invoice.payments.aggregate(
            total=Sum("amount", default=Decimal("0"))
        )["total"]
        remaining = max(invoice.total_amount - actual_paid, Decimal("0"))

        if amount > remaining:
            messages.error(
                request,
                f"Số tiền thanh toán ({amount:,.0f}đ) vượt quá số tiền còn nợ ({remaining:,.0f}đ).",
            )
            return redirect("finance:invoice_list")

        Payment.objects.create(
            invoice=invoice,
            amount=amount,
            payment_method=payment_method,
            collected_by=request.user,
            note=note,
        )

    messages.success(
        request,
        f"Đã ghi nhận thu {amount:,.0f}đ cho hóa đơn {invoice.invoice_code}."
    )

    return redirect('finance:invoice_list')


@transaction.atomic
def generate_monthly_payrolls(billing_month, teacher_records):
    """Tạo hoặc cập nhật hàng loạt bảng lương tháng từ danh sách dict teacher_records."""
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


def sync_payrolls_from_lesson_sessions(billing_month: str, default_rate: Decimal):
    """
    Đếm số buổi dạy đã hoàn thành (COMPLETED) trong tháng của từng giáo viên,
    ưu tiên lấy đơn giá riêng từ TeacherProfile rồi tính bảng lương tự động.
    """
    parsed = _parse_billing_month(billing_month)
    if not parsed:
        return 0, "Kỳ lương phải đúng định dạng YYYY-MM."
    year, month = parsed

    lesson_model = None
    for app_label in ("catalog", "lichhoc", "schedule", "attendance"):
        try:
            lesson_model = apps.get_model(app_label, "LessonSession")
            if lesson_model is not None:
                break
        except LookupError:
            continue

    if lesson_model is None:
        return 0, "Chưa có bảng LessonSession trong Django DB; vui lòng nhập số buổi thủ công ở form bên dưới."

    rows = (
        lesson_model.objects
        .select_related("teacher")
        .filter(lesson_date__year=year, lesson_date__month=month, status="COMPLETED")
        .values("teacher__id", "teacher__username", "teacher__first_name", "teacher__last_name")
        .annotate(sessions_taught=Count("id"))
    )

    teacher_ids = [r["teacher__id"] for r in rows if r["teacher__id"]]
    profile_by_user = {}
    try:
        teacher_profile_model = apps.get_model("catalog", "TeacherProfile")
        profile_by_user = {
            tp.user_id: tp
            for tp in teacher_profile_model.objects.filter(user_id__in=teacher_ids)
        }
    except LookupError:
        pass

    teacher_records = []
    for row in rows:
        tid = row["teacher__id"]
        if not tid:
            continue
        tp = profile_by_user.get(tid)
        full_name = f"{row['teacher__first_name']} {row['teacher__last_name']}".strip()
        rate = tp.hourly_rate if (tp and tp.hourly_rate > 0) else default_rate
        teacher_records.append({
            "teacher_code": tp.teacher_code if tp else f"GV{tid:02d}",
            "teacher_name": (tp.full_name if tp else full_name) or row["teacher__username"],
            "sessions_taught": row["sessions_taught"],
            "rate_per_session": rate,
        })

    if not teacher_records:
        return 0, f"Chưa có buổi dạy nào hoàn thành (đã điểm danh) trong kỳ {billing_month}."

    payrolls = generate_monthly_payrolls(billing_month, teacher_records)
    return len(payrolls), None


@role_required(allowed_roles=['admin', 'staff'])
def payroll_list(request):
    """Hiển thị danh sách bảng lương giáo viên và thống kê tổng quỹ lương."""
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
    """Lập/cập nhật bảng lương: hỗ trợ tổng hợp tự động từ lịch dạy (mode='auto') hoặc nhập tay."""
    billing_month = request.POST.get("billing_month", "").strip()
    mode = request.POST.get("mode", "manual").strip()

    if mode == "auto":
        try:
            default_rate = Decimal(request.POST.get("default_rate", "250000") or "250000")
            if not default_rate.is_finite() or default_rate <= 0:
                raise InvalidOperation
        except InvalidOperation:
            messages.error(request, "Đơn giá mặc định phải là số dương hợp lệ.")
            return redirect("finance:payroll_list")
        count, error_msg = sync_payrolls_from_lesson_sessions(billing_month, default_rate)
        if error_msg:
            messages.warning(request, error_msg)
        else:
            messages.success(request, f"Đã tự động tổng hợp bảng lương cho {count} giáo viên kỳ {billing_month}.")
        return redirect(f"{reverse('finance:payroll_list')}?month={billing_month}")

    teacher_code = request.POST.get("teacher_code", "").strip()
    teacher_name = request.POST.get("teacher_name", "").strip()
    sessions_raw = request.POST.get("sessions_taught", "0").strip()
    rate_raw = request.POST.get("rate_per_session", "0").strip()
    bonus_raw = request.POST.get("bonus", "0").strip()
    deduction_raw = request.POST.get("deduction", "0").strip()

    if not billing_month or not teacher_code or not teacher_name:
        messages.error(request, "Vui lòng nhập đầy đủ kỳ lương, mã giáo viên và tên giáo viên.")
        return redirect("finance:payroll_list")

    if len(billing_month) != 7 or not _parse_billing_month(billing_month):
        messages.error(request, "Kỳ lương phải đúng định dạng YYYY-MM (tháng từ 01 đến 12).")
        return redirect("finance:payroll_list")

    try:
        sessions_taught = int(sessions_raw or 0)
        rate_per_session = Decimal(rate_raw or "0")
        bonus = Decimal(bonus_raw or "0")
        deduction = Decimal(deduction_raw or "0")
        if (
            sessions_taught < 0
            or not rate_per_session.is_finite()
            or not bonus.is_finite()
            or not deduction.is_finite()
            or rate_per_session < 0
            or bonus < 0
            or deduction < 0
        ):
            raise ValueError
    except (ValueError, InvalidOperation):
        messages.error(request, "Số buổi và các mức tiền không được âm hoặc sai định dạng.")
        return redirect("finance:payroll_list")
    generate_monthly_payrolls(
        billing_month,
        [{
            "teacher_code": teacher_code,
            "teacher_name": teacher_name,
            "sessions_taught": sessions_taught,
            "rate_per_session": rate_per_session,
            "bonus": bonus,
            "deduction": deduction,
        }],
    )
    messages.success(request, f"Đã lưu bảng lương giáo viên {teacher_name} ({billing_month}).")
    return redirect(f"{reverse('finance:payroll_list')}?month={billing_month}")


@role_required(allowed_roles=['admin', 'staff'])
@require_POST
def update_payroll_status(request, payroll_id):
    """Cập nhật trạng thái bảng lương (Nháp / Đã duyệt / Đã chi lương)."""
    payroll = get_object_or_404(TeacherPayroll, pk=payroll_id)
    new_status = request.POST.get("status", "").strip()
    valid_statuses = {code for code, _ in TeacherPayroll.STATUS_CHOICES}

    if new_status in valid_statuses:
        payroll.status = new_status
        payroll.save()
        messages.success(request, f"Đã cập nhật trạng thái cho {payroll.payroll_code}.")
    else:
        messages.error(request, "Trạng thái bảng lương không hợp lệ.")

        referer = request.META.get("HTTP_REFERER", "")
    if referer and url_has_allowed_host_and_scheme(
        url=referer,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return redirect(referer)
    return redirect("finance:payroll_list")


def _get_attendance_rate(selected_month: str):
    """Tính tỷ lệ chuyên cần (%) từ model Attendance."""
    for app_label in ("catalog", "attendance", "academics", "lichhoc"):
        try:
            attendance_model = apps.get_model(app_label, "Attendance")
            if attendance_model is not None:
                qs = attendance_model.objects.all()
                parsed = _parse_billing_month(selected_month) if selected_month else None
                if parsed and hasattr(attendance_model, "session"):
                    year, month = parsed
                    qs = qs.filter(session__lesson_date__year=year, session__lesson_date__month=month)
                total = qs.count()
                if total == 0:
                    return 0.0
                present_count = qs.filter(status__in=["present", "PRESENT", "late", "LATE"]).count()
                return round(present_count * 100 / total, 1)
        except LookupError:
            continue
    return None


@role_required(allowed_roles=['admin', 'staff'])
def finance_dashboard(request):
    """
    Dashboard tổng quan Tài chính & Học vụ:
    - Doanh thu, công nợ, lương giáo viên, chênh lệch thu-chi
    - Biểu đồ cột Thu học phí & Lương GV theo tháng
    - Biểu đồ đường Tăng trưởng học viên mới theo tháng
    - Bảng các lớp sắp khai giảng & Cảnh báo học viên vắng học nhiều
    """
    selected_month = request.GET.get("month", "").strip()

    invoices_qs = Invoice.objects.all()
    payments_qs = Payment.objects.select_related("invoice")
    payrolls_qs = TeacherPayroll.objects.all()
    students_qs = StudentProfile.objects.all()

    if selected_month:
        invoices_qs = invoices_qs.filter(billing_month=selected_month)
        payments_qs = payments_qs.filter(invoice__billing_month=selected_month)
        payrolls_qs = payrolls_qs.filter(billing_month=selected_month)
        parsed = _parse_billing_month(selected_month)
        if parsed:
            year, month = parsed
            students_qs = students_qs.filter(created_at__year=year, created_at__month=month)
    else:
        now = timezone.localdate()
        students_qs = students_qs.filter(created_at__year=now.year, created_at__month=now.month)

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

    new_students_count = students_qs.count()
    attendance_rate = _get_attendance_rate(selected_month)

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

    # Thống kê biểu đồ tăng trưởng học viên mới theo tháng (6 kỳ gần nhất)
    growth_counter = {}
    for dt in StudentProfile.objects.values_list("created_at", flat=True):
        if dt:
            key = timezone.localtime(dt).strftime("%Y-%m")
            growth_counter[key] = growth_counter.get(key, 0) + 1
    student_growth_labels = sorted(growth_counter.keys())[-6:]
    student_growth_counts = [growth_counter[m] for m in student_growth_labels]

    # Danh sách các lớp sắp khai giảng (status='planned')
    upcoming_classes = (
        CourseClass.objects.select_related("room", "subject")
        .filter(status="planned", is_active=True)
        .order_by("start_date", "code")[:10]
    )

    # Cảnh báo học viên vắng học nhiều (gồm vắng có phép, không phép và mã absent cũ)
    high_absence_students = []
    try:
        attendance_model = apps.get_model("attendance", "Attendance")
        abs_qs = attendance_model.objects.filter(
            status__in=["absent", "absent_excused", "absent_unexcused"]
        )
        if selected_month:
            parsed = _parse_billing_month(selected_month)
            if parsed:
                year, month = parsed
                abs_qs = abs_qs.filter(
                    session__lesson_date__year=year,
                    session__lesson_date__month=month,
                )
        high_absence_students = list(
            abs_qs.values(
                "student__student_code",
                "student__full_name",
                "student__parent_name",
                "student__parent_phone",
            )
            .annotate(absent_count=Count("id"))
            .order_by("-absent_count", "student__student_code")[:10]
        )
    except LookupError:
        pass

    context = {
        "selected_month": selected_month,
        "default_month": timezone.now().strftime("%Y-%m"),
        "total_billed": total_billed,
        "total_collected": total_collected,
        "total_unpaid": total_unpaid,
        "total_payroll": total_payroll,
        "net_balance": net_balance,
        "new_students_count": new_students_count,
        "attendance_rate": attendance_rate,
        "chart_labels": chart_labels,
        "chart_revenue": chart_revenue,
        "chart_payroll": chart_payroll,
        "student_growth_labels": student_growth_labels,
        "student_growth_counts": student_growth_counts,
        "upcoming_classes": upcoming_classes,
        "high_absence_students": high_absence_students,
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
    Invoice.refresh_statuses(invoices)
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


@role_required(allowed_roles=["admin", "staff", "student"])
def invoice_receipt(request, invoice_id):
    """Trang biên lai / phiếu thu học phí chuẩn in ấn (HTML Print / Save PDF) tích hợp mã VietQR."""
    invoice = get_object_or_404(Invoice.objects.prefetch_related("payments"), pk=invoice_id)

    if not request.user.is_superuser:
        role = getattr(getattr(request.user, "userprofile", None), "role", None)
        if role == "student":
            student = StudentProfile.objects.filter(user=request.user).first()
            if not student or student.student_code != invoice.student_code:
                return HttpResponseForbidden("Bạn chỉ được xem biên lai học phí của chính mình.")
    Invoice.refresh_statuses(
        Invoice.objects.filter(pk=invoice.pk)
    )
    invoice.refresh_from_db(fields=["status"])
    return render(
        request,
        "finance/invoice_receipt.html",
        {
            "invoice": invoice,
            "payments": invoice.payments.select_related("collected_by").all(),
            "printed_at": timezone.now(),
        },
    )


@role_required(allowed_roles=["admin", "staff", "teacher"])
def teacher_income_portal(request):
    """Cổng theo dõi số buổi dạy và thu nhập dự kiến / thực lĩnh dành cho Giáo viên."""
    from django.contrib.auth import get_user_model

    User = get_user_model()
    selected_month = request.GET.get("month", "").strip() or timezone.now().strftime("%Y-%m")
    role = "admin" if request.user.is_superuser else getattr(getattr(request.user, "userprofile", None), "role", None)

    all_teachers = None
    target_user = request.user
    if role in ("admin", "staff"):
        all_teachers = User.objects.filter(userprofile__role="teacher").order_by("username")
        tid = request.GET.get("teacher_id", "").strip()
        if tid.isdigit():
            target_user = all_teachers.filter(pk=int(tid)).first() or request.user
        elif all_teachers.exists():
            target_user = all_teachers.first()

    teacher_profile = None
    try:
        teacher_profile = apps.get_model("catalog", "TeacherProfile").objects.filter(user=target_user).first()
    except LookupError:
        pass

    rate_per_session = teacher_profile.hourly_rate if (teacher_profile and teacher_profile.hourly_rate > 0) else Decimal("250000")
    teacher_code = teacher_profile.teacher_code if teacher_profile else f"GV{target_user.id:02d}"

    completed_sessions = []
    scheduled_count = 0
    parsed = _parse_billing_month(selected_month)
    if parsed:
        year, month = parsed
        try:
            lesson_model = apps.get_model("attendance", "LessonSession")
            month_qs = (
                lesson_model.objects
                .select_related("course_class", "room")
                .filter(teacher=target_user, lesson_date__year=year, lesson_date__month=month)
                .order_by("lesson_date", "start_time")
            )
            completed_sessions = list(month_qs.filter(status="COMPLETED"))
            scheduled_count = month_qs.filter(status="SCHEDULED").count()
        except LookupError:
            pass

    completed_count = len(completed_sessions)
    estimated_income = Decimal(completed_count) * rate_per_session
    payrolls = TeacherPayroll.objects.filter(teacher_code=teacher_code).order_by("-billing_month")

    return render(
        request,
        "finance/teacher_income.html",
        {
            "target_user": target_user,
            "teacher_profile": teacher_profile,
            "teacher_code": teacher_code,
            "all_teachers": all_teachers,
            "selected_month": selected_month,
            "rate_per_session": rate_per_session,
            "completed_sessions": completed_sessions,
            "completed_count": completed_count,
            "scheduled_count": scheduled_count,
            "estimated_income": estimated_income,
            "payrolls": payrolls,
        },
    )