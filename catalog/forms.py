from django import forms
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError

from .models import CourseClass, Enrollment, Room, StudentProfile, Subject, TeacherProfile

User = get_user_model()


class SubjectForm(forms.ModelForm):
    class Meta:
        model = Subject
        fields = ["code", "name", "description", "is_active"]
        widgets = {
            "code": forms.TextInput(attrs={"class": "form-control", "placeholder": "VD: TOAN10"}),
            "name": forms.TextInput(attrs={"class": "form-control", "placeholder": "VD: Toán nâng cao 10"}),
            "description": forms.Textarea(attrs={"class": "form-control", "rows": 3}),
            "is_active": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }


class RoomForm(forms.ModelForm):
    class Meta:
        model = Room
        fields = ["name", "capacity", "equipment_note", "is_active"]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control", "placeholder": "VD: Phòng 101"}),
            "capacity": forms.NumberInput(attrs={"class": "form-control", "min": 1}),
            "equipment_note": forms.Textarea(
                attrs={"class": "form-control", "rows": 3, "placeholder": "Máy chiếu, bảng từ, điều hòa..."}
            ),
            "is_active": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }


class StudentProfileForm(forms.ModelForm):
    """Form hồ sơ học viên, hỗ trợ liên kết với tài khoản đăng nhập để tra cứu Cổng học viên."""

    class Meta:
        model = StudentProfile
        fields = [
            "user",
            "student_code",
            "full_name",
            "date_of_birth",
            "phone",
            "school_name",
            "grade_level",
            "parent_name",
            "parent_phone",
            "parent_relation",
        ]
        widgets = {
            "user": forms.Select(attrs={"class": "form-select"}),
            "student_code": forms.TextInput(attrs={"class": "form-control", "placeholder": "VD: HV001"}),
            "full_name": forms.TextInput(attrs={"class": "form-control"}),
            "date_of_birth": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
            "phone": forms.TextInput(attrs={"class": "form-control"}),
            "school_name": forms.TextInput(attrs={"class": "form-control", "placeholder": "VD: THPT Hai Bà Trưng"}),
            "grade_level": forms.Select(attrs={"class": "form-select"}),
            "parent_name": forms.TextInput(attrs={"class": "form-control"}),
            "parent_phone": forms.TextInput(attrs={"class": "form-control"}),
            "parent_relation": forms.TextInput(attrs={"class": "form-control", "placeholder": "Bố / Mẹ / Người giám hộ"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        qs = User.objects.filter(userprofile__role="student")
        if self.instance and self.instance.pk and self.instance.user_id:
            qs = (qs | User.objects.filter(pk=self.instance.user_id)).distinct()
        self.fields["user"].queryset = qs
        self.fields["user"].required = False


class TeacherProfileForm(forms.ModelForm):
    """Form quản lý hồ sơ Giáo viên, liên kết tài khoản vai trò teacher và cấu hình đơn giá dạy."""

    class Meta:
        model = TeacherProfile
        fields = [
            "user",
            "teacher_code",
            "full_name",
            "phone",
            "specialization",
            "degree",
            "hourly_rate",
            "bio",
            "is_active",
        ]
        widgets = {
            "user": forms.Select(attrs={"class": "form-select"}),
            "teacher_code": forms.TextInput(attrs={"class": "form-control", "placeholder": "VD: GV01"}),
            "full_name": forms.TextInput(attrs={"class": "form-control", "placeholder": "VD: Nguyễn Văn Minh"}),
            "phone": forms.TextInput(attrs={"class": "form-control"}),
            "specialization": forms.TextInput(attrs={"class": "form-control", "placeholder": "VD: Toán THPT, IELTS..."}),
            "degree": forms.TextInput(attrs={"class": "form-control", "placeholder": "VD: Thạc sĩ Sư phạm Toán"}),
            "hourly_rate": forms.NumberInput(attrs={"class": "form-control", "min": 0, "step": 10000}),
            "bio": forms.Textarea(attrs={"class": "form-control", "rows": 3}),
            "is_active": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        qs = User.objects.filter(userprofile__role="teacher")
        if self.instance and self.instance.pk and self.instance.user_id:
            qs = (qs | User.objects.filter(pk=self.instance.user_id)).distinct()
        self.fields["user"].queryset = qs
        self.fields["user"].required = False


class CourseClassForm(forms.ModelForm):
    """Form tạo/cập nhật Lớp học kèm học phí, giáo viên và phòng học."""

    class Meta:
        model = CourseClass
        fields = [
            "code",
            "name",
            "subject",
            "room",
            "teacher",
            "tuition_fee",
            "schedule_text",
            "start_date",
            "end_date",
            "status",
            "is_active",
        ]
        widgets = {
            "code": forms.TextInput(attrs={"class": "form-control"}),
            "name": forms.TextInput(attrs={"class": "form-control"}),
            "subject": forms.Select(attrs={"class": "form-select"}),
            "room": forms.Select(attrs={"class": "form-select"}),
            "teacher": forms.Select(attrs={"class": "form-select"}),
            "tuition_fee": forms.NumberInput(attrs={"class": "form-control", "min": 0, "step": 10000}),
            "schedule_text": forms.TextInput(attrs={"class": "form-control"}),
            "start_date": forms.DateInput(attrs={"type": "date", "class": "form-control"}),
            "end_date": forms.DateInput(attrs={"type": "date", "class": "form-control"}),
            "status": forms.Select(attrs={"class": "form-select"}),
            "is_active": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        teacher_qs = User.objects.filter(userprofile__role="teacher")
        if self.instance and self.instance.pk and self.instance.teacher_id:
            teacher_qs = (teacher_qs | User.objects.filter(pk=self.instance.teacher_id)).distinct()
        if teacher_qs.exists():
            self.fields["teacher"].queryset = teacher_qs


class EnrollmentForm(forms.ModelForm):
    """Form ghi danh học viên vào lớp kèm kiểm tra sức chứa phòng học và % miễn giảm học phí."""

    class Meta:
        model = Enrollment
        fields = ["student", "status", "discount_percent", "note"]
        widgets = {
            "student": forms.Select(attrs={"class": "form-select"}),
            "status": forms.Select(attrs={"class": "form-select"}),
            "discount_percent": forms.NumberInput(attrs={"class": "form-control", "min": 0, "max": 100}),
            "note": forms.Textarea(attrs={"class": "form-control", "rows": 2}),
        }

    def __init__(self, *args, course_class=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.course_class = course_class
        self.fields["student"].queryset = StudentProfile.objects.all()
        self.fields["discount_percent"].required = False

    def clean_discount_percent(self):
        return self.cleaned_data.get("discount_percent") or 0

    def clean(self):
        cleaned_data = super().clean()
        student = cleaned_data.get("student")
        status = cleaned_data.get("status")

        if self.course_class and self.course_class.status in ("completed", "cancelled"):
            raise forms.ValidationError("Lớp đã kết thúc hoặc đã hủy, không thể ghi danh.")

        if self.course_class and student:
            instance = Enrollment(
                course_class=self.course_class,
                student=student,
                status=status or "active",
                pk=self.instance.pk,
            )
            try:
                instance.full_clean()
            except ValidationError as e:
                raise forms.ValidationError(e.messages)
        return cleaned_data


class TransferEnrollmentForm(forms.Form):
    """Form chuyển lớp cho học viên đang học."""

    target_class = forms.ModelChoiceField(
        queryset=CourseClass.objects.filter(is_active=True),
        label="Chuyển sang lớp",
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    note = forms.CharField(
        label="Ghi chú chuyển lớp",
        required=False,
        widget=forms.TextInput(attrs={"class": "form-control"}),
    )