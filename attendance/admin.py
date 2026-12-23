from django.contrib import admin
from .models import Attendance, ExamScore, LessonSession


@admin.register(LessonSession)
class LessonSessionAdmin(admin.ModelAdmin):
    list_display = ("course_class", "lesson_date", "start_time", "end_time", "room", "teacher", "status")
    list_filter = ("status", "lesson_date", "course_class")


@admin.register(Attendance)
class AttendanceAdmin(admin.ModelAdmin):
    list_display = ("session", "student", "status", "note", "marked_by", "updated_at")
    list_filter = ("status", "session__course_class")


@admin.register(ExamScore)
class ExamScoreAdmin(admin.ModelAdmin):
    list_display = ("course_class", "student", "exam_name", "score", "graded_by", "updated_at")
    list_filter = ("course_class", "exam_name")