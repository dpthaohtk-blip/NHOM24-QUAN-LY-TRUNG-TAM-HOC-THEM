from django import forms
from .models import Room, StudentProfile, Subject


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