from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.db import transaction
from django.db.models import Count
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render

from catalog.models import CourseClass, Enrollment, StudentProfile
from user_accounts.decorators import role_required

from .models import Attendance, ExamScore, LessonSession


def _get_user_role(user):
    """Lấy vai trò hiện tại của người dùng; superuser luôn là admin."""
    if user.is_superuser:
        return "admin"
    profile = getattr(user, "userprofile", None)
    return profile.role if profile else None


@role_required(allowed_roles=["admin", "staff", "teacher"])
def session_list(request):
    """Danh sách các buổi học để giáo viên/nhân viên chọn và điểm danh."""
    role = _get_user_role(request.user)
    sessions = (
        LessonSession.objects
        .select_related("course_class", "room", "teacher")
        .annotate(attendance_count=Count("attendances"))
    )

    # Giáo viên chỉ xem các buổi học thuộc lớp mình phụ trách
    if role == "teacher":
        sessions = sessions.filter(teacher=request.user)

    class_id = request.GET.get("class_id", "").strip()
    if class_id.isdigit():
        sessions = sessions.filter(course_class_id=int(class_id))

    classes = CourseClass.objects.all()
    if role == "teacher":
        classes = classes.filter(teacher=request.user)

    return render(
        request,
        "attendance/session_list.html",
        {
            "sessions": sessions,
            "classes": classes,
            "selected_class_id": class_id,
        },
    )


@role_required(allowed_roles=["admin", "staff", "teacher"])
def mark_attendance(request, session_id):
    """Trang điểm danh nhanh theo từng buổi học (Có mặt / Vắng / Đi muộn + ghi chú)."""
    session = get_object_or_404(
        LessonSession.objects.select_related("course_class", "room", "teacher"),
        pk=session_id,
    )
    role = _get_user_role(request.user)

    # Ngăn giáo viên này điểm danh nhầm buổi học của giáo viên khác
    if role == "teacher" and session.teacher_id != request.user.id:
        return HttpResponseForbidden("Bạn không phụ trách buổi học này.")

    # Chỉ lấy học viên đang ghi danh hoạt động (status='active') trong lớp
    enrollments = (
        Enrollment.objects
        .select_related("student")
        .filter(course_class=session.course_class, status="active")
        .order_by("student__full_name")
    )
    valid_statuses = {code for code, _ in Attendance.STATUS_CHOICES}

    if request.method == "POST":
        if not enrollments.exists():
            messages.warning(request, "Lớp chưa có học viên đang học để điểm danh.")
            return redirect("attendance:mark_attendance", session_id=session.id)

        saved_count = 0
        # Dùng transaction.atomic để đảm bảo lưu toàn bộ danh sách an toàn
        with transaction.atomic():
            for enrollment in enrollments:
                student = enrollment.student
                status = request.POST.get(f"status_{student.id}", "present").strip()
                note = request.POST.get(f"note_{student.id}", "").strip()

                # Bảo vệ nếu request gửi giá trị status không hợp lệ
                if status not in valid_statuses:
                    status = "present"

                Attendance.objects.update_or_create(
                    session=session,
                    student=student,
                    defaults={
                        "status": status,
                        "note": note,
                        "marked_by": request.user,
                    },
                )
                saved_count += 1

            # Chỉ đánh dấu COMPLETED khi đã lưu ít nhất 1 học viên
            if saved_count > 0 and session.status == "SCHEDULED":
                session.status = "COMPLETED"
                session.save(update_fields=["status", "updated_at"])

        messages.success(request, f"Đã lưu điểm danh cho {saved_count} học viên.")
        return redirect("attendance:mark_attendance", session_id=session.id)

    # Nạp bản ghi điểm danh đã lưu (nếu mở lại để sửa)
    existing = {
        att.student_id: att
        for att in Attendance.objects.filter(session=session)
    }
    rows = [
        {
            "student": enrollment.student,
            "status": existing[enrollment.student_id].status if enrollment.student_id in existing else "present",
            "note": existing[enrollment.student_id].note if enrollment.student_id in existing else "",
        }
        for enrollment in enrollments
    ]

    return render(
        request,
        "attendance/mark_attendance.html",
        {
            "session": session,
            "rows": rows,
            "status_choices": Attendance.STATUS_CHOICES,
        },
    )


@role_required(allowed_roles=["admin", "staff", "teacher"])
def score_entry(request, class_id=None):
    """Màn hình nhập bảng điểm định kỳ hàng loạt cho cả lớp."""
    role = _get_user_role(request.user)
    classes = CourseClass.objects.select_related("subject", "teacher").all()
    if role == "teacher":
        classes = classes.filter(teacher=request.user)

    selected_class = None
    if class_id is not None:
        selected_class = get_object_or_404(classes, pk=class_id)
    elif classes.exists():
        selected_class = classes.first()

    enrollments = (
        Enrollment.objects
        .select_related("student")
        .filter(course_class=selected_class, status="active")
        .order_by("student__full_name")
        if selected_class
        else Enrollment.objects.none()
    )

    if request.method == "POST" and selected_class:
        exam_name = request.POST.get("exam_name", "").strip()
        exam_date = request.POST.get("exam_date", "").strip() or None

        if not exam_name:
            messages.error(request, "Vui lòng nhập tên bài kiểm tra.")
            return redirect("attendance:score_entry_class", class_id=selected_class.id)

        saved_count = 0
        errors = []

        with transaction.atomic():
            for enrollment in enrollments:
                student = enrollment.student
                raw_score = request.POST.get(f"score_{student.id}", "").strip()
                comment = request.POST.get(f"comment_{student.id}", "").strip()

                # Cho phép để trống nếu học viên vắng thi
                if raw_score == "":
                    continue

                try:
                    score_val = Decimal(raw_score)
                    if score_val < 0 or score_val > 10:
                        raise InvalidOperation
                except InvalidOperation:
                    errors.append(f"Điểm của {student.full_name} phải là số từ 0 đến 10.")
                    continue

                # update_or_create tránh tạo trùng dòng khi lưu lại cùng tên bài kiểm tra
                ExamScore.objects.update_or_create(
                    course_class=selected_class,
                    student=student,
                    exam_name=exam_name,
                    defaults={
                        "score": score_val,
                        "comment": comment,
                        "exam_date": exam_date,
                        "graded_by": request.user,
                    },
                )
                saved_count += 1

        for err in errors:
            messages.error(request, err)

        if saved_count == 0 and not errors:
            messages.warning(request, "Bạn chưa nhập điểm cho học viên nào.")
        elif saved_count > 0:
            messages.success(request, f"Đã lưu điểm bài '{exam_name}' cho {saved_count} học viên.")

        return redirect("attendance:score_entry_class", class_id=selected_class.id)

    recent_scores = (
        ExamScore.objects
        .select_related("student")
        .filter(course_class=selected_class)
        .order_by("-updated_at")[:50]
        if selected_class
        else []
    )

    return render(
        request,
        "attendance/score_entry.html",
        {
            "classes": classes,
            "selected_class": selected_class,
            "enrollments": enrollments,
            "recent_scores": recent_scores,
        },
    )


@role_required(allowed_roles=["admin", "staff", "student"])
def student_portal(request):
    """
    Cổng thông tin cá nhân cho Học viên / Phụ huynh:
    - Thời khóa biểu các lớp đang học
    - Điểm số các bài kiểm tra
    - Tỷ lệ chuyên cần (đồng bộ quy tắc với finance/views.py: present + late)
    """
    role = _get_user_role(request.user)
    student = None
    all_students = None

    if role == "student":
        # Học viên chỉ được xem dữ liệu của chính mình
        student = StudentProfile.objects.filter(user=request.user).first()
        if not student:
            return render(
                request,
                "attendance/student_portal.html",
                {"student": None, "error_msg": "Tài khoản chưa được liên kết với hồ sơ học viên."},
            )
    else:
        # Admin/Staff được chọn học viên để tra cứu hỗ trợ phụ huynh
        all_students = StudentProfile.objects.all().order_by("full_name")
        student_id = request.GET.get("student_id", "").strip()
        if student_id.isdigit():
            student = all_students.filter(pk=int(student_id)).first()
        elif all_students.exists():
            student = all_students.first()

    if not student:
        return render(
            request,
            "attendance/student_portal.html",
            {"student": None, "all_students": all_students},
        )

    # Lấy các lớp học viên đang ghi danh hoạt động
    active_class_ids = list(
        Enrollment.objects.filter(student=student, status="active")
        .values_list("course_class_id", flat=True)
    )

    # Chỉ lấy buổi học thuộc các lớp của học viên này (sửa lỗi lộ lịch lớp khác)
    sessions = (
        LessonSession.objects
        .select_related("course_class", "room", "teacher")
        .filter(course_class_id__in=active_class_ids)
        .order_by("lesson_date", "start_time")
    )

    attendances = Attendance.objects.select_related("session").filter(student=student)
    attendance_by_session = {att.session_id: att for att in attendances}

    total_marked = attendances.count()
    # Thống nhất với finance/views.py: tính cả 'present' và 'late' là có mặt
    attended_count = attendances.filter(status__in=["present", "late"]).count()
    attendance_rate = round(attended_count * 100 / total_marked, 1) if total_marked else 0.0

    schedule_rows = [
        {
            "session": s,
            "attendance": attendance_by_session.get(s.id),
        }
        for s in sessions
    ]

    scores = (
        ExamScore.objects
        .select_related("course_class")
        .filter(student=student)
        .order_by("-updated_at")
    )

    from finance.models import Invoice
    invoices = (
        Invoice.objects
        .prefetch_related("payments")
        .filter(student_code=student.student_code)
        .order_by("-billing_month", "-created_at")
    )

    return render(
        request,
        "attendance/student_portal.html",
        {
            "student": student,
            "all_students": all_students,
            "schedule_rows": schedule_rows,
            "scores": scores,
            "invoices": invoices,
            "total_marked": total_marked,
            "attended_count": attended_count,
            "attendance_rate": attendance_rate,
        },
    )
    
from .forms import GenerateScheduleForm, RescheduleSessionForm
from .schedule_service import auto_generate_sessions_for_class, reschedule_db_session


@role_required(allowed_roles=["admin", "staff"])
def generate_schedule_view(request):
    """Màn hình tự động sinh các buổi học cho lớp và kiểm tra trùng phòng / giáo viên."""
    class_id = request.GET.get("class_id", "").strip()
    initial = {}
    if class_id.isdigit():
        cls = CourseClass.objects.filter(pk=int(class_id)).first()
        if cls:
            initial["course_class"] = cls
            if cls.start_date:
                initial["start_date"] = cls.start_date.isoformat()
            if cls.end_date:
                initial["end_date"] = cls.end_date.isoformat()

    form = GenerateScheduleForm(request.POST or None, initial=initial)
    generated = None
    conflicts = []

    if request.method == "POST" and form.is_valid():
        data = form.cleaned_data
        course_class = data["course_class"]
        room = data["room"] or course_class.room
        teacher = data["teacher"] or course_class.teacher

        try:
            generated, conflicts = auto_generate_sessions_for_class(
                course_class=course_class,
                start_date=data["start_date"],
                end_date=data["end_date"],
                weekdays=set(data["weekdays"]),
                start_time=data["start_time"],
                end_time=data["end_time"],
                room=room,
                teacher=teacher,
            )
            if not generated and not conflicts:
                form.add_error(None, "Không có ngày nào khớp với các thứ đã chọn trong khoảng thời gian này.")
        except ValueError as exc:
            form.add_error(None, str(exc))

    return render(
        request,
        "attendance/generate_schedule.html",
        {
            "form": form,
            "generated": generated,
            "conflicts": conflicts,
        },
    )


@role_required(allowed_roles=["admin", "staff"])
def reschedule_session_view(request, session_id):
    """Màn hình xếp lịch dạy bù, đổi phòng hoặc đổi giáo viên cho một buổi học."""
    session = get_object_or_404(
        LessonSession.objects.select_related("course_class", "room", "teacher"),
        pk=session_id,
    )
    form = RescheduleSessionForm(request.POST or None, session=session)
    conflicts = []

    if request.method == "POST" and form.is_valid():
        data = form.cleaned_data
        updated, conflicts = reschedule_db_session(
            session=session,
            new_date=data["lesson_date"],
            new_start_time=data["start_time"],
            new_end_time=data["end_time"],
            new_room=data["room"],
            new_teacher=data["teacher"],
            new_status=data["status"],
        )
        if updated is not None:
            messages.success(
                request,
                f"Đã cập nhật lịch buổi học lớp {session.course_class.code} sang ngày {updated.lesson_date:%d/%m/%Y}.",
            )
            return redirect("attendance:session_list")

    return render(
        request,
        "attendance/reschedule_session.html",
        {
            "session": session,
            "form": form,
            "conflicts": conflicts,
        },
    )