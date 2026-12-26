# Thiết kế Cơ sở dữ liệu & Sơ đồ ERD (Cập nhật Django)

```mermaid
erDiagram
    AUTH_USER ||--|| USER_PROFILE : "có vai trò"
    AUTH_USER ||--o| STUDENT_PROFILE : "liên kết tài khoản HV"
    AUTH_USER ||--o| TEACHER_PROFILE : "liên kết hồ sơ GV"
    AUTH_USER ||--o{ COURSE_CLASS : "giảng dạy"
    AUTH_USER ||--o{ LESSON_SESSION : "phụ trách buổi"

    SUBJECT ||--o{ COURSE_CLASS : "thuộc môn"
    ROOM ||--o{ COURSE_CLASS : "phòng cố định"
    ROOM ||--o{ LESSON_SESSION : "tổ chức tại"

    COURSE_CLASS ||--o{ ENROLLMENT : "ghi danh"
    STUDENT_PROFILE ||--o{ ENROLLMENT : "tham gia"
    COURSE_CLASS ||--o{ LESSON_SESSION : "gồm các buổi"
    COURSE_CLASS ||--o{ EXAM_SCORE : "bảng điểm"
    COURSE_CLASS ||--o{ INVOICE : "liên kết hóa đơn"

    LESSON_SESSION ||--o{ ATTENDANCE : "điểm danh"
    STUDENT_PROFILE ||--o{ ATTENDANCE : "trạng thái chuyên cần"
    STUDENT_PROFILE ||--o{ EXAM_SCORE : "điểm kiểm tra"

    INVOICE ||--o{ PAYMENT : "giao dịch thu (PROTECT)"

    USER_PROFILE {
        int id PK
        int user_id FK
        string role
        string phone
        string address
    }
    SUBJECT {
        int id PK
        string code UK
        string name
        boolean is_active
    }
    ROOM {
        int id PK
        string name UK
        int capacity
        string equipment_note
    }
    STUDENT_PROFILE {
        int id PK
        int user_id FK
        string student_code UK
        string full_name
        string grade_level
        string parent_name
        string parent_phone
    }
    TEACHER_PROFILE {
        int id PK
        int user_id FK
        string teacher_code UK
        string full_name
        string specialization
        decimal hourly_rate
    }
    COURSE_CLASS {
        int id PK
        string code UK
        string name
        int subject_id FK
        int room_id FK
        int teacher_id FK
        decimal tuition_fee
        string status
    }
    ENROLLMENT {
        int id PK
        int course_class_id FK
        int student_id FK
        string status
        int discount_percent
    }
    LESSON_SESSION {
        int id PK
        int course_class_id FK
        date lesson_date
        time start_time
        time end_time
        int teacher_id FK
        int room_id FK
        string status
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
        int course_class_id FK
        int student_id FK
        string exam_name
        decimal score
        string comment
    }
    INVOICE {
        int id PK
        string invoice_code UK
        string student_code
        int course_class_id FK
        string billing_month
        decimal tuition_fee
        decimal discount
        decimal total_amount
        decimal paid_amount
        date due_date
        string status
    }
    PAYMENT {
        int id PK
        int invoice_id FK
        decimal amount
        string payment_method
        datetime payment_date
        int collected_by_id FK
    }
    TEACHER_PAYROLL {
        int id PK
        string payroll_code UK
        string teacher_code
        string billing_month
        int sessions_taught
        decimal rate_per_session
        decimal total_salary
        string status
    }
```

## Ghi chú toàn vẹn dữ liệu (QLTTHT-39)
- `Invoice`: `UniqueConstraint` chống trùng theo `(student_code, course_class, billing_month)`; `CheckConstraint` chặn `tuition_fee < 0`, `discount < 0`, `discount > tuition_fee`, `total_amount < 0`, `paid_amount < 0`.
- `Payment`: `on_delete=PROTECT` không cho xóa hóa đơn đã có giao dịch; `CheckConstraint` chặn `amount <= 0`.
- `Attendance`: `UniqueConstraint(session, student)`.
- `ExamScore`: `UniqueConstraint(course_class, student, exam_name)`.