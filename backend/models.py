from dataclasses import dataclass

SQLITE_SCHEMA = """
CREATE TABLE IF NOT EXISTS course_classes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    teacher_name TEXT NOT NULL,
    schedule_rule TEXT NOT NULL,
    room TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS lesson_sessions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    class_id INTEGER NOT NULL,
    session_date TEXT NOT NULL,
    time_slot TEXT NOT NULL,
    room TEXT NOT NULL,
    is_completed INTEGER NOT NULL DEFAULT 0,
    FOREIGN KEY (class_id) REFERENCES course_classes(id)
);

CREATE TABLE IF NOT EXISTS students (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name TEXT NOT NULL,
    class_id INTEGER NOT NULL,
    phone TEXT DEFAULT '',
    FOREIGN KEY (class_id) REFERENCES course_classes(id)
);

CREATE TABLE IF NOT EXISTS attendances (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id INTEGER NOT NULL,
    student_id INTEGER NOT NULL,
    status TEXT NOT NULL,
    note TEXT DEFAULT '',
    UNIQUE(session_id, student_id),
    FOREIGN KEY (session_id) REFERENCES lesson_sessions(id),
    FOREIGN KEY (student_id) REFERENCES students(id)
);

CREATE TABLE IF NOT EXISTS exam_scores (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    class_id INTEGER NOT NULL,
    student_id INTEGER NOT NULL,
    exam_name TEXT NOT NULL,
    score REAL NOT NULL,
    comment TEXT DEFAULT '',
    FOREIGN KEY (class_id) REFERENCES course_classes(id),
    FOREIGN KEY (student_id) REFERENCES students(id)
);
"""


@dataclass
class CourseClassModel:
    id: int
    name: str
    teacher_name: str
    schedule_rule: str
    room: str


@dataclass
class LessonSessionModel:
    id: int
    class_id: int
    session_date: str
    time_slot: str
    room: str
    is_completed: int = 0


@dataclass
class StudentModel:
    id: int
    full_name: str
    class_id: int
    phone: str = ""


@dataclass
class AttendanceModel:
    id: int
    session_id: int
    student_id: int
    status: str
    note: str = ""


@dataclass
class ExamScoreModel:
    id: int
    class_id: int
    student_id: int
    exam_name: str
    score: float
    comment: str = ""