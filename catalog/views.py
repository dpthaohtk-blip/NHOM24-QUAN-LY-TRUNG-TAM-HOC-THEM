from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render

from .forms import RoomForm, StudentProfileForm, SubjectForm
from .models import Room, StudentProfile, Subject


# ==================== MÔN HỌC (SUBJECT) ====================
@login_required
def subject_list(request):
    subjects = Subject.objects.all()
    return render(request, "catalog/subject_list.html", {"subjects": subjects})


@login_required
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


@login_required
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


@login_required
def subject_delete(request, pk):
    subject = get_object_or_404(Subject, pk=pk)
    if request.method == "POST":
        subject.delete()
        messages.success(request, "Đã xóa môn học!")
        return redirect("catalog:subject_list")
    return render(
        request,
        "catalog/confirm_delete.html",
        {"object": subject, "title": "Xóa môn học", "back_url": "catalog:subject_list"},
    )


# ==================== PHÒNG HỌC (ROOM) ====================
@login_required
def room_list(request):
    rooms = Room.objects.all()
    return render(request, "catalog/room_list.html", {"rooms": rooms})


@login_required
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


@login_required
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


@login_required
def room_delete(request, pk):
    room = get_object_or_404(Room, pk=pk)
    if request.method == "POST":
        room.delete()
        messages.success(request, "Đã xóa phòng học!")
        return redirect("catalog:room_list")
    return render(
        request,
        "catalog/confirm_delete.html",
        {"object": room, "title": "Xóa phòng học", "back_url": "catalog:room_list"},
    )


# ==================== HỒ SƠ HỌC VIÊN (STUDENT PROFILE) ====================
@login_required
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
        students = students.filter(school_name__icontains=school)
    if grade:
        students = students.filter(grade_level=grade)

    schools = (
        StudentProfile.objects.exclude(school_name="")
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


@login_required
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


@login_required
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


@login_required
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