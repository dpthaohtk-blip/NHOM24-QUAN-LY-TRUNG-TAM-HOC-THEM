# Thiết kế Cơ sở dữ liệu & Sơ đồ ERD (TCM-6)

```mermaid
erDiagram
    COURSE_CLASS {
        int id PK
        string name
        string teacher_name
        string schedule_rule
        string room
    }

    LESSON_SESSION {
        int id PK
        int class_id FK
        date session_date
        string time_slot
        string room
        boolean is_completed
    }

    STUDENT {
        int id PK
        string full_name
        int class_id FK
        string phone
    }

    ATTENDANCE {
        int id PK
        int session_id FK
        int student_id FK
        string status
        string note
    }

    EXAM_SCORE {
        int id PK
        int class_id FK
        int student_id FK
        string exam_name
        float score
        string comment
    }

    COURSE_CLASS ||--o{ LESSON_SESSION : "có các buổi học"
    COURSE_CLASS ||--o{ STUDENT : "gồm học viên"
    COURSE_CLASS ||--o{ EXAM_SCORE : "có bảng điểm"
    LESSON_SESSION ||--o{ ATTENDANCE : "ghi điểm danh"
    STUDENT ||--o{ ATTENDANCE : "có bản ghi điểm danh"
    STUDENT ||--o{ EXAM_SCORE : "có điểm kiểm tra"
```