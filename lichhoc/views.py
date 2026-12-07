from django.shortcuts import render
from datetime import date, time

from django.http import HttpResponse

from backend.tu_dong_sinh_lich import generate_lesson_sessions


from datetime import date, time

from django import forms
from django.shortcuts import render

from backend.tu_dong_sinh_lich import LessonSession, generate_lesson_sessions
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied

class SinhLichForm(forms.Form):
    class_id = forms.CharField(label="Mã lớp", max_length=30)
    teacher_id = forms.CharField(label="Mã giáo viên", max_length=30)
    room_id = forms.CharField(label="Mã phòng", max_length=30)

    start_date = forms.DateField(
        label="Từ ngày", widget=forms.DateInput(attrs={"type": "date"})
    )
    end_date = forms.DateField(
        label="Đến ngày", widget=forms.DateInput(attrs={"type": "date"})
    )
    weekdays = forms.TypedMultipleChoiceField(
        label="Thứ học",
        choices=[
            (0, "Thứ Hai"), (1, "Thứ Ba"), (2, "Thứ Tư"),
            (3, "Thứ Năm"), (4, "Thứ Sáu"), (5, "Thứ Bảy"),
            (6, "Chủ nhật"),
        ],
        coerce=int,
        widget=forms.CheckboxSelectMultiple,
    )
    start_time = forms.TimeField(
        label="Giờ bắt đầu", widget=forms.TimeInput(attrs={"type": "time"})
    )
    end_time = forms.TimeField(
        label="Giờ kết thúc", widget=forms.TimeInput(attrs={"type": "time"})
    )


@login_required(login_url="dang_nhap")
def sinh_lich(request):
    if not request.user.groups.filter(name="NhanVien").exists():
        raise PermissionDenied("Chỉ nhân viên mới được sinh lịch.")

    form = SinhLichForm(request.POST if request.method == "POST" else None)
    context = {"form": form}

    if form.is_valid():
    form = SinhLichForm(request.POST if request.method == "POST" else None)
    context = {"form": form}

    if form.is_valid():
        data = form.cleaned_data.copy()
        data["weekdays"] = set(data["weekdays"])

        # Buổi đã có để thử chức năng báo trùng.
        existing_sessions = [
            LessonSession(
                id="BUOI-MAU-01",
                class_id="TOAN8B",
                lesson_date=date(2026, 12, 7),
                start_time=time(9, 0),
                end_time=time(10, 0),
                teacher_id="GV01",
                room_id="P01",
            )
        ]

        try:
            sessions, errors = generate_lesson_sessions(
                **data, existing_sessions=existing_sessions
            )
        except ValueError as error:
            form.add_error(None, str(error))
        else:
            context.update(sessions=sessions, errors=errors, da_sinh_lich=True)

    return render(request, "lichhoc/sinh_lich.html", context)