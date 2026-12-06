
from datetime import date, time

from tu_dong_sinh_lich import (
    LessonSession,
    generate_lesson_sessions
)


# Ngày 02/12/2026 là thứ 4
test_date = date(2026, 12, 2)

# Lịch đã tồn tại
existing_session = LessonSession(
    id="S01",
    class_id="L02",
    lesson_date=test_date,
    start_time=time(18, 0),
    end_time=time(19, 30),
    teacher_id="GV01",
    room_id="P101"
)


def run_test(name, teacher_id, room_id, start_time,
             end_time, existing_sessions, expected_created):

    sessions, errors = generate_lesson_sessions(
        class_id="L01",
        start_date=test_date,
        end_date=test_date,
        weekdays={2},
        start_time=start_time,
        end_time=end_time,
        teacher_id=teacher_id,
        room_id=room_id,
        existing_sessions=existing_sessions
    )

    passed = (
        len(sessions) == expected_created
    )

    print(
        f"{'PASS' if passed else 'FAIL'} - {name}"
    )
    print("  Số buổi tạo:", len(sessions))
    print("  Lỗi:", errors)

    return passed


print("===== KIỂM THỬ TRÙNG LỊCH =====")

results = []

# 1. Trùng giáo viên
results.append(run_test(
    "Trùng giáo viên",
    "GV01", "P102",
    time(18, 0), time(19, 30),
    [existing_session], 0
))

# 2. Trùng phòng
results.append(run_test(
    "Trùng phòng",
    "GV02", "P101",
    time(18, 0), time(19, 30),
    [existing_session], 0
))

# 3. Khác giáo viên và phòng
results.append(run_test(
    "Không trùng giáo viên và phòng",
    "GV02", "P102",
    time(18, 0), time(19, 30),
    [existing_session], 1
))

# 4. Hai buổi nối tiếp nhau
results.append(run_test(
    "Hai buổi nối tiếp nhau",
    "GV01", "P101",
    time(19, 30), time(21, 0),
    [existing_session], 1
))

print("\n===== TỔNG KẾT =====")
print(f"Đạt: {sum(results)}/{len(results)}")
print("Tất cả kiểm thử thành công:", all(results))
