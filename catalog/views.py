from django.contrib import messages
from user_accounts.decorators import role_required
from django.db.models import ProtectedError, Q
from django.shortcuts import get_object_or_404, redirect, render

from .forms import RoomForm, StudentProfileForm, SubjectForm
from .models import Room, StudentProfile, Subject


# ==================== MÔN HỌC (SUBJECT) ====================
@role_required(allowed_roles=['admin', 'staff'])
def subject_list(request):
    subjects = Subject.objects.all()
    return render(request, "catalog/subject_list.html", {"subjects": subjects})


@role_required(allowed_roles=['admin', 'staff'])
def subject_create(request):
    form = SubjectForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Thêm môn học thành công!")
        return redirect("catalog:subject_list")
    return render(
        request,
        "catalog/form.html",
        {"form": form, "title": "Thêm môn học", "back_url": "catalog:subject_list"},
    )


@role_required(allowed_roles=['admin', 'staff'])
def subject_update(request, pk):
    subject = get_object_or_404(Subject, pk=pk)
    form = SubjectForm(request.POST or None, instance=subject)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Cập nhật môn học thành công!")
        return redirect("catalog:subject_list")
    return render(
        request,
        "catalog/form.html",
        {"form": form, "title": "Sửa môn học", "back_url": "catalog:subject_list"},
    )


@role_required(allowed_roles=['admin', 'staff'])
def subject_delete(request, pk):
    subject = get_object_or_404(Subject, pk=pk)
    if request.method == "POST":
        try:
            subject.delete()
        except ProtectedError:
            messages.error(request, "Không thể xóa môn học đang được sử dụng trong lớp học.")
        else:
            messages.success(request, "Đã xóa môn học!")
        return redirect("catalog:subject_list")
    return render(
        request,
        "catalog/confirm_delete.html",
        {"object": subject, "title": "Xóa môn học", "back_url": "catalog:subject_list"},
    )


# ==================== PHÒNG HỌC (ROOM) ====================
@role_required(allowed_roles=['admin', 'staff'])
def room_list(request):
    rooms = Room.objects.all()
    return render(request, "catalog/room_list.html", {"rooms": rooms})


@role_required(allowed_roles=['admin', 'staff'])
def room_create(request):
    form = RoomForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Thêm phòng học thành công!")
        return redirect("catalog:room_list")
    return render(
        request,
        "catalog/form.html",
        {"form": form, "title": "Thêm phòng học", "back_url": "catalog:room_list"},
    )


@role_required(allowed_roles=['admin', 'staff'])
def room_update(request, pk):
    room = get_object_or_404(Room, pk=pk)
    form = RoomForm(request.POST or None, instance=room)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Cập nhật phòng học thành công!")
        return redirect("catalog:room_list")
    return render(
        request,
        "catalog/form.html",
        {"form": form, "title": "Sửa phòng học", "back_url": "catalog:room_list"},
    )


@role_required(allowed_roles=['admin', 'staff'])
def room_delete(request, pk):
    room = get_object_or_404(Room, pk=pk)
    if request.method == "POST":
        try:
            room.delete()
        except ProtectedError:
            messages.error(request, "Không thể xóa phòng học đang được sử dụng trong lớp học.")
        else:
            messages.success(request, "Đã xóa phòng học!")
        return redirect("catalog:room_list")
    return render(
        request,
        "catalog/confirm_delete.html",
        {"object": room, "title": "Xóa phòng học", "back_url": "catalog:room_list"},
    )


# ==================== HỒ SƠ HỌC VIÊN (STUDENT PROFILE) ====================
@role_required(allowed_roles=['admin', 'staff'])
def student_list(request):
    students = StudentProfile.objects.all()

    q = request.GET.get("q", "").strip()
    school = request.GET.get("school", "").strip()
    grade = request.GET.get("grade", "").strip()

    if q:
        students = students.filter(
            Q(full_name__icontains=q)
            | Q(student_code__icontains=q)
            | Q(parent_name__icontains=q)
            | Q(parent_phone__icontains=q)
        )
    if school:
        students = students.filter(school_name=school)
    if grade:
        students = students.filter(grade_level=grade)

    schools = (
        StudentProfile.objects.exclude(school_name="")
        .order_by("school_name")
        .values_list("school_name", flat=True)
        .distinct()
    )

    context = {
        "students": students,
        "schools": schools,
        "grade_choices": StudentProfile.GRADE_CHOICES,
        "q": q,
        "selected_school": school,
        "selected_grade": grade,
    }
    return render(request, "catalog/student_list.html", context)


@role_required(allowed_roles=['admin', 'staff'])
def student_create(request):
    form = StudentProfileForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Thêm hồ sơ học viên thành công!")
        return redirect("catalog:student_list")
    return render(
        request,
        "catalog/form.html",
        {"form": form, "title": "Thêm hồ sơ học viên", "back_url": "catalog:student_list"},
    )


@role_required(allowed_roles=['admin', 'staff'])
def student_update(request, pk):
    student = get_object_or_404(StudentProfile, pk=pk)
    form = StudentProfileForm(request.POST or None, instance=student)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Cập nhật hồ sơ học viên thành công!")
        return redirect("catalog:student_list")
    return render(
        request,
        "catalog/form.html",
        {"form": form, "title": "Sửa hồ sơ học viên", "back_url": "catalog:student_list"},
    )


@role_required(allowed_roles=['admin', 'staff'])
def student_delete(request, pk):
    student = get_object_or_404(StudentProfile, pk=pk)
    if request.method == "POST":
        student.delete()
        messages.success(request, "Đã xóa hồ sơ học viên!")
        return redirect("catalog:student_list")
    return render(
        request,
        "catalog/confirm_delete.html",
        {"object": student, "title": "Xóa hồ sơ học viên", "back_url": "catalog:student_list"},
    )
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect, render

from .forms import CourseClassForm, EnrollmentForm, TransferEnrollmentForm
from .models import CourseClass, Enrollment

@role_required(allowed_roles=['admin', 'staff'])
def class_list_view(request):
    classes = CourseClass.objects.select_related("subject", "room", "teacher").prefetch_related("enrollments")
    return render(request, "catalog/class_list.html", {"classes": classes})

@role_required(allowed_roles=['admin', 'staff'])
def class_create_view(request):
    if request.method == "POST":
        form = CourseClassForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Tạo lớp học thành công.")
            return redirect("catalog:class_list")
    else:
        form = CourseClassForm()
    return render(request, "catalog/class_form.html", {"form": form, "title": "Thêm lớp học"})

@role_required(allowed_roles=['admin', 'staff'])
def class_update_view(request, pk):
    course_class = get_object_or_404(CourseClass, pk=pk)
    if request.method == "POST":
        form = CourseClassForm(request.POST, instance=course_class)
        if form.is_valid():
            try:
                form.full_clean()
                form.save()
                messages.success(request, "Cập nhật lớp học thành công.")
                return redirect("catalog:class_detail", pk=course_class.pk)
            except ValidationError as e:
                form.add_error(None, e.messages)
    else:
        form = CourseClassForm(instance=course_class)
    return render(
        request,
        "catalog/class_form.html",
        {"form": form, "title": f"Sửa lớp {course_class.code}"},
    )

@role_required(allowed_roles=['admin', 'staff'])
def class_detail_view(request, pk):
    course_class = get_object_or_404(
        CourseClass.objects.select_related("subject", "room", "teacher"),
        pk=pk,
    )
    enrollments = course_class.enrollments.select_related("student").all()

    if request.method == "POST":
        form = EnrollmentForm(request.POST, course_class=course_class)
        if form.is_valid():
            enrollment = form.save(commit=False)
            enrollment.course_class = course_class
            try:
                enrollment.save()
                messages.success(request, "Ghi danh học viên thành công.")
                return redirect("catalog:class_detail", pk=course_class.pk)
            except ValidationError as e:
                form.add_error(None, e.messages)
    else:
        form = EnrollmentForm(course_class=course_class)

    return render(
        request,
        "catalog/class_detail.html",
        {
            "course_class": course_class,
            "enrollments": enrollments,
            "form": form,
        },
    )

@role_required(allowed_roles=['admin', 'staff'])
def enrollment_reserve_view(request, pk):
    enrollment = get_object_or_404(Enrollment, pk=pk)
    if request.method == "POST":
        enrollment.status = "reserved"
        enrollment.note = request.POST.get("note", enrollment.note) or "Bảo lưu kết quả học tập"
        enrollment.save()
        messages.success(request, f"Đã chuyển trạng thái học viên {enrollment.student} sang Bảo lưu.")
    return redirect("catalog:class_detail", pk=enrollment.course_class.pk)

@role_required(allowed_roles=['admin', 'staff'])
def enrollment_drop_view(request, pk):
    """Cho học viên đang học hoặc đang bảo lưu nghỉ học."""
    enrollment = get_object_or_404(Enrollment, pk=pk)
    if request.method == "POST":
        if enrollment.status not in ("active", "reserved"):
            messages.error(request, "Chỉ học viên đang học hoặc bảo lưu mới có thể nghỉ học.")
        else:
            enrollment.status = "dropped"
            enrollment.note = "Nghỉ học"
            enrollment.save()
            messages.success(request, f"Đã cho học viên {enrollment.student} nghỉ học.")
    return redirect("catalog:class_detail", pk=enrollment.course_class.pk)

@role_required(allowed_roles=['admin', 'staff'])
def enrollment_resume_view(request, pk):
    """Cho học viên đã bảo lưu hoặc nghỉ học quay lại học, có kiểm tra trạng thái lớp và sức chứa."""
    enrollment = get_object_or_404(Enrollment, pk=pk)
    course_class = enrollment.course_class
    if request.method == "POST":
        if enrollment.status not in ("reserved", "dropped"):
            messages.error(request, "Chỉ học viên bảo lưu hoặc đã nghỉ mới có thể học lại.")
        elif course_class.status in ("completed", "cancelled"):
            messages.error(request, "Lớp đã kết thúc hoặc đã hủy, không thể học lại.")
        else:
            enrollment.status = "active"
            enrollment.note = "Đã quay lại học"
            try:
                enrollment.save()
                messages.success(request, f"Học viên {enrollment.student} đã học lại.")
            except ValidationError as e:
                messages.error(request, " ".join(e.messages))
    return redirect("catalog:class_detail", pk=course_class.pk)

@role_required(allowed_roles=['admin', 'staff'])
def enrollment_transfer_view(request, pk):
    enrollment = get_object_or_404(Enrollment, pk=pk)
    source_class_id = enrollment.course_class.pk

    if enrollment.status != "active":
        messages.error(request, "Chỉ có thể chuyển lớp cho học viên đang học.")
        return redirect("catalog:class_detail", pk=source_class_id)

    if request.method == "POST":
        form = TransferEnrollmentForm(request.POST)
        if form.is_valid():
            target_class = form.cleaned_data["target_class"]
            note_text = form.cleaned_data["note"] or f"Chuyển từ lớp {enrollment.course_class.code}"

            if target_class.pk == enrollment.course_class.pk:
                messages.warning(request, "Vui lòng chọn lớp khác lớp hiện tại.")
                return redirect("catalog:enrollment_transfer", pk=enrollment.pk)

            active_count_target = target_class.enrollments.filter(status="active").count()
            if active_count_target >= target_class.room.capacity:
                messages.error(
                    request,
                    f"Lớp {target_class.code} đã đủ sức chứa ({target_class.room.capacity} HV). Không thể chuyển lớp.",
                )
                return redirect("catalog:enrollment_transfer", pk=enrollment.pk)

            from django.db import transaction

            with transaction.atomic():
                enrollment.status = "transferred"
                enrollment.note = f"{note_text} -> {target_class.code}"
                enrollment.save()

                new_enroll, created = Enrollment.objects.get_or_create(
                    course_class=target_class,
                    student=enrollment.student,
                    defaults={
                        "status": "active",
                        "discount_percent": enrollment.discount_percent,
                        "note": f"Chuyển đến từ {enrollment.course_class.code}",
                    },
                )
                if not created:
                    new_enroll.status = "active"
                    new_enroll.discount_percent = enrollment.discount_percent
                    new_enroll.note = f"Chuyển đến từ {enrollment.course_class.code}"
                    new_enroll.save()

            messages.success(request, f"Đã chuyển {enrollment.student} sang lớp {target_class.code}.")
            return redirect("catalog:class_detail", pk=source_class_id)
    else:
        form = TransferEnrollmentForm()

    return render(
        request,
        "catalog/enrollment_transfer.html",
        {"enrollment": enrollment, "form": form},
    )
@role_required(allowed_roles=['admin', 'staff'])
def class_delete_view(request, pk):
    """Xóa lớp học; từ chối xóa nếu lớp vẫn đang có học viên ghi danh theo học."""
    course_class = get_object_or_404(CourseClass, pk=pk)
    if request.method == "POST":
        if course_class.active_enrollment_count() > 0:
            messages.error(
                request,
                f"Không thể xóa lớp {course_class.code} vì đang có học viên theo học. Vui lòng chuyển lớp hoặc bảo lưu trước.",
            )
            return redirect("catalog:class_list")
        
        if course_class.invoices.exists():
            messages.error(
                request,
                "Không thể xóa lớp học đã phát sinh hóa đơn."
            )
            return redirect("catalog:class_list")

        try:
            course_class.delete()
        except ProtectedError:
            messages.error(
                request,
                "Không thể xóa lớp học vì còn dữ liệu liên quan."
            )
            return redirect("catalog:class_list")

        messages.success(request, f"Đã xóa lớp học {course_class.code}!")
        return redirect("catalog:class_list")
    return render(
        request,
        "catalog/confirm_delete.html",
        {"object": course_class, "title": "Xóa lớp học", "back_url": "catalog:class_list"},
    )

# ==================== HỒ SƠ GIÁO VIÊN (TEACHER PROFILE) ====================
from .forms import TeacherProfileForm
from .models import TeacherProfile


@role_required(allowed_roles=['admin', 'staff'])
def teacher_list(request):
    """Danh sách hồ sơ giáo viên kèm tìm kiếm theo mã, tên hoặc chuyên môn."""
    teachers = TeacherProfile.objects.select_related("user").all()
    q = request.GET.get("q", "").strip()
    if q:
        teachers = teachers.filter(
            Q(teacher_code__icontains=q)
            | Q(full_name__icontains=q)
            | Q(specialization__icontains=q)
            | Q(phone__icontains=q)
        )
    return render(request, "catalog/teacher_list.html", {"teachers": teachers, "q": q})


@role_required(allowed_roles=['admin', 'staff'])
def teacher_create(request):
    """Thêm mới hồ sơ giáo viên."""
    form = TeacherProfileForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Thêm hồ sơ giáo viên thành công!")
        return redirect("catalog:teacher_list")
    return render(
        request,
        "catalog/form.html",
        {"form": form, "title": "Thêm hồ sơ giáo viên", "back_url": "catalog:teacher_list"},
    )


@role_required(allowed_roles=['admin', 'staff'])
def teacher_update(request, pk):
    """Cập nhật thông tin chuyên môn và đơn giá lương của giáo viên."""
    teacher = get_object_or_404(TeacherProfile, pk=pk)
    form = TeacherProfileForm(request.POST or None, instance=teacher)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Cập nhật hồ sơ giáo viên thành công!")
        return redirect("catalog:teacher_list")
    return render(
        request,
        "catalog/form.html",
        {"form": form, "title": "Sửa hồ sơ giáo viên", "back_url": "catalog:teacher_list"},
    )


@role_required(allowed_roles=['admin', 'staff'])
def teacher_delete(request, pk):
    """Xóa hồ sơ giáo viên."""
    teacher = get_object_or_404(TeacherProfile, pk=pk)
    if request.method == "POST":
        teacher.delete()
        messages.success(request, "Đã xóa hồ sơ giáo viên!")
        return redirect("catalog:teacher_list")
    return render(
        request,
        "catalog/confirm_delete.html",
        {"object": teacher, "title": "Xóa hồ sơ giáo viên", "back_url": "catalog:teacher_list"},
    )