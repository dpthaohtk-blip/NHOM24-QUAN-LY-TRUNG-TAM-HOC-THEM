from django.urls import path
from . import views

app_name = "attendance"

urlpatterns = [
    path("sessions/", views.session_list, name="session_list"),
    path("sessions/<int:session_id>/mark/", views.mark_attendance, name="mark_attendance"),
    path("scores/", views.score_entry, name="score_entry"),
    path("scores/<int:class_id>/", views.score_entry, name="score_entry_class"),
    path("portal/", views.student_portal, name="student_portal"),
]