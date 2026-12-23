from django.urls import path
from . import views

app_name = "attendance"

urlpatterns = [
    path("sessions/", views.session_list, name="session_list"),
    path("sessions/generate/", views.generate_schedule_view, name="generate_schedule"),
    path("sessions/<int:session_id>/reschedule/", views.reschedule_session_view, name="reschedule_session"),
    path("sessions/<int:session_id>/mark/", views.mark_attendance, name="mark_attendance"),
    path("scores/", views.score_entry, name="score_entry"),
    path("scores/<int:class_id>/", views.score_entry, name="score_entry_class"),
    path("portal/", views.student_portal, name="student_portal"),
]