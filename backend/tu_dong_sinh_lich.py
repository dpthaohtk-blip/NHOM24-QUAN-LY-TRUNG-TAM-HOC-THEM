from dataclasses import dataclass, replace
from datetime import date, time, datetime, timedelta
from uuid import uuid4


@dataclass
class LessonSession:
    id: str
    class_id: str
    lesson_date: date
    start_time: time
    end_time: time
    teacher_id: str
    room_id: str
    status: str = "SCHEDULED"


def has_time_overlap(a: LessonSession, b: LessonSession) -> bool:
    """Kiểm tra hai buổi học có giao nhau về thời gian không."""
    a_start = datetime.combine(a.lesson_date, a.start_time)
    a_end = datetime.combine(a.lesson_date, a.end_time)
    b_start = datetime.combine(b.lesson_date, b.start_time)
    b_end = datetime.combine(b.lesson_date, b.end_time)

    return a_start < b_end and b_start < a_end


def find_conflicts(
    candidate: LessonSession,
    sessions: list[LessonSession],
    exclude_session_id: str | None = None
) -> list[str]:
    """Trả về lý do trùng phòng hoặc trùng giáo viên."""
    if candidate.start_time >= candidate.end_time:
        return ["Giờ bắt đầu phải trước giờ kết thúc."]

    conflicts = []

    for existing in sessions:
        if existing.id == exclude_session_id:
            continue

        if existing.status == "CANCELLED":
            continue

        if not has_time_overlap(candidate, existing):
            continue

        if candidate.class_id == existing.class_id:
            conflicts.append(f"Lớp đã có buổi học {existing.id} trong khung giờ này")

        if candidate.room_id == existing.room_id:
            conflicts.append(f"Trùng phòng với buổi học {existing.id}")

        if candidate.teacher_id == existing.teacher_id:
            conflicts.append(f"Trùng giáo viên với buổi học {existing.id}")

    return conflicts


def generate_lesson_sessions(
    class_id: str,
    start_date: date,
    end_date: date,
    weekdays: set[int],
    start_time: time,
    end_time: time,
    teacher_id: str,
    room_id: str,
    existing_sessions: list[LessonSession]
) -> tuple[list[LessonSession], list[str]]:
    """
    Tự động sinh buổi học theo các thứ trong tuần.
    Monday=0, Tuesday=1, ..., Sunday=6.
    """
    if start_date > end_date:
        raise ValueError("Ngày bắt đầu phải trước hoặc bằng ngày kết thúc.")

    if start_time >= end_time:
        raise ValueError("Giờ bắt đầu phải trước giờ kết thúc.")

    if any(not isinstance(d, int) or d < 0 or d > 6 for d in weekdays):
        raise ValueError("Danh sách thứ trong tuần phải nằm trong khoảng 0..6.")

    created_sessions = []
    errors = []
    current_date = start_date

    while current_date <= end_date:
        if current_date.weekday() in weekdays:
            session = LessonSession(
                id=str(uuid4()),
                class_id=class_id,
                lesson_date=current_date,
                start_time=start_time,
                end_time=end_time,
                teacher_id=teacher_id,
                room_id=room_id
            )

            conflicts = find_conflicts(
                session,
                existing_sessions + created_sessions
            )

            if conflicts:
                errors.append(
                    f"{current_date}: " + "; ".join(conflicts)
                )
            else:
                created_sessions.append(session)

        current_date += timedelta(days=1)

    return created_sessions, errors


def reschedule_lesson_session(
    session: LessonSession,
    all_sessions: list[LessonSession],
    new_date: date | None = None,
    new_start_time: time | None = None,
    new_end_time: time | None = None,
    new_teacher_id: str | None = None,
    new_room_id: str | None = None,
    new_status: str | None = None
) -> tuple[LessonSession | None, list[str]]:
    """
    Cập nhật lịch dạy bù / đổi giờ / đổi giáo viên / đổi phòng cho một buổi học.
    Nếu bị trùng lịch thì trả về (None, conflicts) và không làm hỏng buổi gốc.
    """
    updated = replace(
        session,
        lesson_date=new_date if new_date is not None else session.lesson_date,
        start_time=new_start_time if new_start_time is not None else session.start_time,
        end_time=new_end_time if new_end_time is not None else session.end_time,
        teacher_id=new_teacher_id if new_teacher_id is not None else session.teacher_id,
        room_id=new_room_id if new_room_id is not None else session.room_id,
        status=new_status if new_status is not None else session.status,
    )

    if updated.status == "CANCELLED":
        return updated, []

    conflicts = find_conflicts(
        updated,
        all_sessions,
        exclude_session_id=session.id
    )

    if conflicts:
        return None, conflicts

    return updated, []