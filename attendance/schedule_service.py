from django.contrib.auth import get_user_model

from backend.tu_dong_sinh_lich import (
    LessonSession as ScheduleSessionDTO,
    generate_lesson_sessions,
    reschedule_lesson_session,
)
from catalog.models import Room
from .models import LessonSession

User = get_user_model()


def _to_dto(db_session: LessonSession) -> ScheduleSessionDTO:
    """Chuyển bản ghi LessonSession từ Django ORM sang dataclass của thuật toán Phương Thảo."""
    return ScheduleSessionDTO(
        id=f"#{db_session.id} ({db_session.course_class.code})",
        class_id=str(db_session.course_class_id),
        lesson_date=db_session.lesson_date,
        start_time=db_session.start_time,
        end_time=db_session.end_time,
        teacher_id=str(db_session.teacher_id) if db_session.teacher_id else f"NONE_{db_session.id}",
        room_id=str(db_session.room_id),
        status=db_session.status,
    )


def _format_conflicts(raw_conflicts: list[str], room_map: dict, teacher_map: dict) -> list[str]:
    """Làm rõ thông báo trùng phòng / trùng giáo viên cho người dùng trên giao diện web."""
    return raw_conflicts


def auto_generate_sessions_for_class(
    course_class,
    start_date,
    end_date,
    weekdays: set[int],
    start_time,
    end_time,
    room: Room,
    teacher,
):
    """
    Gọi thuật toán generate_lesson_sessions + find_conflicts của Phương Thảo
    để tự động sinh các buổi học không bị trùng và lưu vào database.
    Trả về: (danh_sách_LessonSession_đã_lưu, danh_sách_cảnh_báo_trùng_lịch)
    """
    existing_qs = (
        LessonSession.objects
        .select_related("course_class")
        .filter(lesson_date__gte=start_date, lesson_date__lte=end_date)
        .exclude(status="CANCELLED")
    )
    existing_dtos = [_to_dto(s) for s in existing_qs]

    teacher_key = str(teacher.id) if teacher else f"CLASS_NO_TEACHER_{course_class.id}"

    created_dtos, conflict_errors = generate_lesson_sessions(
        class_id=str(course_class.id),
        start_date=start_date,
        end_date=end_date,
        weekdays=weekdays,
        start_time=start_time,
        end_time=end_time,
        teacher_id=teacher_key,
        room_id=str(room.id),
        existing_sessions=existing_dtos,
    )

    saved_sessions = []
    for dto in created_dtos:
        saved_sessions.append(
            LessonSession.objects.create(
                course_class=course_class,
                lesson_date=dto.lesson_date,
                start_time=dto.start_time,
                end_time=dto.end_time,
                room=room,
                teacher=teacher,
                status="SCHEDULED",
            )
        )

    return saved_sessions, _format_conflicts(conflict_errors, {}, {})


def reschedule_db_session(
    session: LessonSession,
    new_date,
    new_start_time,
    new_end_time,
    new_room: Room,
    new_teacher,
    new_status: str,
):
    """
    Xếp lịch dạy bù / đổi giờ / đổi phòng / đổi giáo viên cho 1 buổi học cụ thể,
    kiểm tra trùng lịch bằng reschedule_lesson_session trước khi lưu.
    Trả về: (buổi_học_đã_cập_nhật_hoặc_None, danh_sách_lỗi_trùng_lịch)
    """
    target_dto = _to_dto(session)
    same_day_qs = (
        LessonSession.objects
        .select_related("course_class")
        .filter(lesson_date=new_date)
        .exclude(pk=session.pk)
        .exclude(status="CANCELLED")
    )
    all_dtos = [target_dto] + [_to_dto(s) for s in same_day_qs]
    teacher_key = str(new_teacher.id) if new_teacher else f"SESSION_NO_TEACHER_{session.id}"

    updated_dto, conflicts = reschedule_lesson_session(
        session=target_dto,
        all_sessions=all_dtos,
        new_date=new_date,
        new_start_time=new_start_time,
        new_end_time=new_end_time,
        new_teacher_id=teacher_key,
        new_room_id=str(new_room.id),
        new_status=new_status,
    )

    if conflicts:
        return None, conflicts

    session.lesson_date = new_date
    session.start_time = new_start_time
    session.end_time = new_end_time
    session.room = new_room
    session.teacher = new_teacher
    session.status = new_status
    session.save()
    return session, []