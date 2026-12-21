from django import forms
from django.contrib.auth import get_user_model

from catalog.models import CourseClass, Room
from .models import LessonSession

User = get_user_model()

WEEKDAY_CHOICES = [
    (0, "Thứ 2"),
    (1, "Thứ 3"),
    (2, "Thứ 4"),
    (3, "Thứ 5"),
    (4, "Thứ 6"),
    (5, "Thứ 7"),
    (6, "Chủ nhật"),
]


def _get_teacher_queryset():
    qs = User.objects.filter(userprofile__role="teacher")
    return qs if qs.exists() else User.objects.all()


class GenerateScheduleForm(forms.Form):
    """Form tự động sinh lịch học theo khoảng ngày và các thứ trong tuần."""

    course_class = forms.ModelChoiceField(
        queryset=CourseClass.objects.filter(is_active=True).select_related("room", "teacher"),
        label="Lớp học",
    )
    room = forms.ModelChoiceField(
        queryset=Room.objects.filter(is_active=True),
        required=False,
        label="Phòng học (để trống sẽ lấy phòng mặc định của lớp)",
    )
    teacher = forms.ModelChoiceField(
        queryset=User.objects.none(),
        required=False,
        label="Giáo viên (để trống sẽ lấy giáo viên mặc định của lớp)",
    )
    start_date = forms.DateField(
        label="Từ ngày",
        widget=forms.DateInput(attrs={"type": "date"}),
    )
    end_date = forms.DateField(
        label="Đến ngày",
        widget=forms.DateInput(attrs={"type": "date"}),
    )
    weekdays = forms.TypedMultipleChoiceField(
        label="Các thứ học trong tuần",
        choices=WEEKDAY_CHOICES,
        coerce=int,
        widget=forms.CheckboxSelectMultiple,
    )
    start_time = forms.TimeField(
        label="Giờ bắt đầu",
        widget=forms.TimeInput(attrs={"type": "time"}),
    )
    end_time = forms.TimeField(
        label="Giờ kết thúc",
        widget=forms.TimeInput(attrs={"type": "time"}),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["teacher"].queryset = _get_teacher_queryset()


class RescheduleSessionForm(forms.Form):
    """Form xếp lịch dạy bù, đổi phòng, đổi giáo viên hoặc cập nhật trạng thái buổi học."""

    lesson_date = forms.DateField(
        label="Ngày học (hoặc ngày dạy bù)",
        widget=forms.DateInput(attrs={"type": "date"}),
    )
    start_time = forms.TimeField(
        label="Giờ bắt đầu",
        widget=forms.TimeInput(attrs={"type": "time"}),
    )
    end_time = forms.TimeField(
        label="Giờ kết thúc",
        widget=forms.TimeInput(attrs={"type": "time"}),
    )
    room = forms.ModelChoiceField(
        queryset=Room.objects.filter(is_active=True),
        label="Phòng học",
    )
    teacher = forms.ModelChoiceField(
        queryset=User.objects.none(),
        required=False,
        label="Giáo viên phụ trách",
    )
    status = forms.ChoiceField(
        choices=LessonSession.STATUS_CHOICES,
        label="Trạng thái buổi học",
    )

    def __init__(self, *args, session: LessonSession | None = None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["teacher"].queryset = _get_teacher_queryset()
        if session and not self.is_bound:
            self.initial = {
                "lesson_date": session.lesson_date.isoformat(),
                "start_time": session.start_time.strftime("%H:%M"),
                "end_time": session.end_time.strftime("%H:%M"),
                "room": session.room_id,
                "teacher": session.teacher_id,
                "status": session.status,
            }