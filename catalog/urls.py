from django.urls import path
from . import views

app_name = "catalog"

urlpatterns = [
    path("subjects/", views.subject_list, name="subject_list"),
    path("subjects/create/", views.subject_create, name="subject_create"),
    path("subjects/<int:pk>/edit/", views.subject_update, name="subject_update"),
    path("subjects/<int:pk>/delete/", views.subject_delete, name="subject_delete"),

    path("rooms/", views.room_list, name="room_list"),
    path("rooms/create/", views.room_create, name="room_create"),
    path("rooms/<int:pk>/edit/", views.room_update, name="room_update"),
    path("rooms/<int:pk>/delete/", views.room_delete, name="room_delete"),

    path("students/", views.student_list, name="student_list"),
    path("students/create/", views.student_create, name="student_create"),
    path("students/<int:pk>/edit/", views.student_update, name="student_update"),
    path("students/<int:pk>/delete/", views.student_delete, name="student_delete"),

    path("teachers/", views.teacher_list, name="teacher_list"),
    path("teachers/create/", views.teacher_create, name="teacher_create"),
    path("teachers/<int:pk>/edit/", views.teacher_update, name="teacher_update"),
    path("teachers/<int:pk>/delete/", views.teacher_delete, name="teacher_delete"),

    path("lop-hoc/", views.class_list_view, name="class_list"),
    path("lop-hoc/them/", views.class_create_view, name="class_create"),
    path("lop-hoc/<int:pk>/", views.class_detail_view, name="class_detail"),
    path("lop-hoc/<int:pk>/sua/", views.class_update_view, name="class_update"),
    path("lop-hoc/<int:pk>/xoa/", views.class_delete_view, name="class_delete"),
    path("ghi-danh/<int:pk>/bao-luu/", views.enrollment_reserve_view, name="enrollment_reserve"),
    path("ghi-danh/<int:pk>/nghi-hoc/", views.enrollment_drop_view, name="enrollment_drop"),
    path("ghi-danh/<int:pk>/hoc-lai/", views.enrollment_resume_view, name="enrollment_resume"),
    path("ghi-danh/<int:pk>/chuyen-lop/", views.enrollment_transfer_view, name="enrollment_transfer"),
]