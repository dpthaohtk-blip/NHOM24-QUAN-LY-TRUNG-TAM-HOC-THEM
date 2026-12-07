from django import forms
from .models import CourseClass, Enrollment, Room, StudentProfile, Subject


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
            "equipment_note": forms.Textarea(attrs={"class": "form-control", "rows": 3, "placeholder": "Máy chiếu, bảng từ, điều hòa..."}),
            "is_active": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }


class StudentProfileForm(forms.ModelForm):
    class Meta:
        model = StudentProfile
        fields = [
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
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError

User = get_user_model()


class CourseClassForm(forms.ModelForm):
    class Meta:
        model = CourseClass
        fields = [
            "code",
            "name",
            "subject",
            "room",
            "teacher",
            "schedule_text",
            "start_date",
            "end_date",
            "status",
            "is_active",
        ]
        widgets = {
            "start_date": forms.DateInput(attrs={"type": "date", "class": "form-control"}),
            "end_date": forms.DateInput(attrs={"type": "date", "class": "form-control"}),
            "code": forms.TextInput(attrs={"class": "form-control"}),
            "name": forms.TextInput(attrs={"class": "form-control"}),
            "subject": forms.Select(attrs={"class": "form-select"}),
            "room": forms.Select(attrs={"class": "form-select"}),
            "teacher": forms.Select(attrs={"class": "form-select"}),
            "schedule_text": forms.TextInput(attrs={"class": "form-control"}),
            "status": forms.Select(attrs={"class": "form-select"}),
            "is_active": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        teacher_qs = User.objects.filter(userprofile__role="teacher")
        if teacher_qs.exists():
            self.fields["teacher"].queryset = teacher_qs


class EnrollmentForm(forms.ModelForm):
    class Meta:
        model = Enrollment
        fields = ["student", "status", "note"]
        widgets = {
            "student": forms.Select(attrs={"class": "form-select"}),
            "status": forms.Select(attrs={"class": "form-select"}),
            "note": forms.Textarea(attrs={"class": "form-control", "rows": 2}),
        }

    def __init__(self, *args, course_class=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.course_class = course_class

    def clean(self):
        cleaned_data = super().clean()
        student = cleaned_data.get("student")
        status = cleaned_data.get("status")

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
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError

User = get_user_model()


class CourseClassForm(forms.ModelForm):
    class Meta:
        model = CourseClass
        fields = [
            "code",
            "name",
            "subject",
            "room",
            "teacher",
            "schedule_text",
            "start_date",
            "end_date",
            "status",
            "is_active",
        ]
        widgets = {
            "start_date": forms.DateInput(attrs={"type": "date", "class": "form-control"}),
            "end_date": forms.DateInput(attrs={"type": "date", "class": "form-control"}),
            "code": forms.TextInput(attrs={"class": "form-control"}),
            "name": forms.TextInput(attrs={"class": "form-control"}),
            "subject": forms.Select(attrs={"class": "form-select"}),
            "room": forms.Select(attrs={"class": "form-select"}),
            "teacher": forms.Select(attrs={"class": "form-select"}),
            "schedule_text": forms.TextInput(attrs={"class": "form-control"}),
            "status": forms.Select(attrs={"class": "form-select"}),
            "is_active": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        teacher_qs = User.objects.filter(userprofile__role="teacher")
        if teacher_qs.exists():
            self.fields["teacher"].queryset = teacher_qs


class EnrollmentForm(forms.ModelForm):
    class Meta:
        model = Enrollment
        fields = ["student", "status", "note"]
        widgets = {
            "student": forms.Select(attrs={"class": "form-select"}),
            "status": forms.Select(attrs={"class": "form-select"}),
            "note": forms.Textarea(attrs={"class": "form-control", "rows": 2}),
        }

    def __init__(self, *args, course_class=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.course_class = course_class
        self.fields["student"].queryset = StudentProfile.objects.all()

    def clean(self):
        cleaned_data = super().clean()
        student = cleaned_data.get("student")
        status = cleaned_data.get("status")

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