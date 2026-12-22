from django.contrib import admin
from .models import CourseClass, Enrollment, Room, StudentProfile, Subject, TeacherProfile


@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "is_active")
    search_fields = ("code", "name")


@admin.register(Room)
class RoomAdmin(admin.ModelAdmin):
    list_display = ("name", "capacity", "is_active")
    search_fields = ("name",)


@admin.register(StudentProfile)
class StudentProfileAdmin(admin.ModelAdmin):
    list_display = ("student_code", "full_name", "school_name", "grade_level", "parent_phone", "user")
    list_filter = ("grade_level", "school_name")
    search_fields = ("student_code", "full_name", "parent_name", "parent_phone")


@admin.register(TeacherProfile)
class TeacherProfileAdmin(admin.ModelAdmin):
    list_display = ("teacher_code", "full_name", "specialization", "degree", "hourly_rate", "user", "is_active")
    list_filter = ("is_active", "specialization")
    search_fields = ("teacher_code", "full_name", "specialization", "phone")


@admin.register(CourseClass)
class CourseClassAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "subject", "room", "teacher", "tuition_fee", "status", "is_active")
    list_filter = ("status", "subject")
    search_fields = ("code", "name")


@admin.register(Enrollment)
class EnrollmentAdmin(admin.ModelAdmin):
    list_display = ("student", "course_class", "status", "enrolled_at")
    list_filter = ("status", "course_class")