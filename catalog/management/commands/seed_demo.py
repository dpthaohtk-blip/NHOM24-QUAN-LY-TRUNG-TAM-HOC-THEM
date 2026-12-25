from datetime import time, timedelta
from decimal import Decimal
from getpass import getpass

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from catalog.models import (
    Subject,
    Room,
    StudentProfile,
    TeacherProfile,
    CourseClass,
    Enrollment,
)

from attendance.models import (
    LessonSession,
    Attendance,
    ExamScore,
)

from finance.models import (
    Invoice,
    Payment,
    TeacherPayroll,
)
class Command(BaseCommand):
    help = "Tạo dữ liệu mẫu cho hệ thống quản lý trung tâm học thêm"

    @transaction.atomic
    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError(
                "Chỉ được tạo dữ liệu mẫu trong môi trường phát triển."
            )

        password = getpass("Nhập mật khẩu cho các tài khoản mẫu: ")

        if password != getpass("Nhập lại mật khẩu: "):
            raise CommandError("Hai mật khẩu không giống nhau.")

        try:
            validate_password(password)
        except ValidationError as e:
            raise CommandError("; ".join(e.messages))

        User = get_user_model()
        today = timezone.localdate()

        first_class = CourseClass.objects.filter(
            code="DEMO-L01"
        ).first()

        if first_class and not first_class.start_date:
            raise CommandError("Lớp DEMO-L01 chưa có ngày bắt đầu.")

        start_date = (
            first_class.start_date
            if first_class
            else today - timedelta(days=15)
        )

        reference_date = start_date + timedelta(days=15)
        billing_month = reference_date.strftime("%Y-%m")

        def create_user(username, full_name, role):
            email = f"{username}@example.invalid"

            user = User.objects.filter(
                username=username
            ).first()

            if user is None:
                user = User.objects.create_user(
                    username=username,
                    password=password,
                    first_name=full_name,
                    email=email,
                )

                user.userprofile.role = role
                user.userprofile.save(
                    update_fields=["role"]
                )

            elif (
                user.email != email
                or user.is_superuser
                or user.userprofile.role != role
            ):
                raise CommandError(
                    f"Tài khoản {username} đã tồn tại "
                    "nhưng không khớp dữ liệu mẫu."
                )

            return user

        admin = create_user(
            "tcm_demo_admin",
            "Quản trị viên mẫu",
            "admin",
        )

        for i in range(1, 3):
            create_user(
                f"tcm_demo_nv{i:02d}",
                f"Nhân viên mẫu {i:02d}",
                "staff",
            )

        self.stdout.write("Đã chuẩn bị tài khoản quản lý.")
        subject_names = [
             "Toán học",
             "Ngữ văn",
             "Tiếng Anh",
             "Vật lý",
             "Tin học",
            ]

        subjects = []

        for i, name in enumerate(subject_names, 1):
                subject, _ = Subject.objects.get_or_create(
                    code=f"DEMO-MH{i:02d}",
                    defaults={
                      "name": name,
                      "is_active": True,
                    },
                )

                subjects.append(subject)

        rooms = []

        for i, capacity in enumerate([12, 15, 20, 25], 1):
                room, _ = Room.objects.get_or_create(
                   name=f"Phòng DEMO-{i:02d}",
                   defaults={
                      "capacity": capacity,
                      "is_active": True,
                      "equipment_note": "Bảng, máy chiếu, điều hòa",
                    },
                )

                rooms.append(room)

        self.stdout.write("Đã chuẩn bị môn học và phòng học.")
        teachers = []

        for i in range(1, 6):
            user = create_user(
                f"tcm_demo_gv{i:02d}",
                f"Giáo viên mẫu {i:02d}",
                "teacher",
            )

            profile, _ = TeacherProfile.objects.get_or_create(
                teacher_code=f"DEMO-GV{i:02d}",
                defaults={
                    "user": user,
                    "full_name": f"Giáo viên mẫu {i:02d}",
                    "specialization": subject_names[i - 1],
                    "degree": "Cử nhân",
                    "hourly_rate": Decimal("250000"),
                    "is_active": True,
                },
            )

            if profile.user_id != user.pk:
                raise CommandError(
                    f"Hồ sơ {profile.teacher_code} không khớp tài khoản mẫu."
                )

            teachers.append(profile)

        self.stdout.write("Đã chuẩn bị 5 giáo viên.")\
        
        students = []

        for i in range(1, 21):
            user = create_user(
                f"tcm_demo_hv{i:02d}",
                f"Học viên mẫu {i:02d}",
                "student",
            )

            student, _ = StudentProfile.objects.get_or_create(
                student_code=f"DEMO-HV{i:02d}",
                defaults={
                    "user": user,
                    "full_name": f"Học viên mẫu {i:02d}",
                    "phone": f"000000{i:04d}",
                    "school_name": f"THPT Mẫu {i % 3 + 1}",
                    "grade_level": str(10 + i % 3),
                    "parent_name": f"Phụ huynh mẫu {i:02d}",
                    "parent_phone": f"000001{i:04d}",
                    "parent_relation": "Phụ huynh",
                },
            )

            if student.user_id != user.pk:
                raise CommandError(
                    f"Hồ sơ {student.student_code} không khớp tài khoản mẫu."
                )

            students.append(student)

        self.stdout.write("Đã chuẩn bị 20 học viên.")

        classes = []

        for i in range(6):
            hour = 7 + i * 2

            course_class, _ = CourseClass.objects.get_or_create(
                code=f"DEMO-L{i + 1:02d}",
                defaults={
                    "name": f"{subjects[i % 5].name} - Lớp mẫu {i + 1:02d}",
                    "subject": subjects[i % 5],
                    "room": rooms[i % 4],
                    "teacher": teachers[i % 5].user,
                    "tuition_fee": Decimal(800000 + i * 50000),
                    "schedule_text": f"{hour:02d}:00 - {hour + 1:02d}:30",
                    "start_date": start_date,
                    "end_date": start_date + timedelta(days=90),
                    "status": "active",
                    "is_active": True,
                },
            )

            classes.append(course_class)

        self.stdout.write("Đã chuẩn bị 6 lớp học.")
        enrollments = []

        for i, student in enumerate(students):
            enrollment, _ = Enrollment.objects.get_or_create(
                course_class=classes[i % 6],
                student=student,
                defaults={
                    "status": "active",
                    "discount_percent": (i % 3) * 10,
                    "note": "Dữ liệu mẫu",
                },
            )

            enrollments.append(enrollment)

        for i in range(10):
            enrollment, _ = Enrollment.objects.get_or_create(
                course_class=classes[(i + 1) % 6],
                student=students[i],
                defaults={
                    "status": "active",
                    "discount_percent": 0,
                    "note": "Ghi danh lớp thứ hai",
                },
            )

            enrollments.append(enrollment)

        self.stdout.write("Đã chuẩn bị 30 lượt ghi danh.")
        for i, course_class in enumerate(classes):
            hour = 7 + i * 2

            class_enrollments = [
                e for e in enrollments
                if e.course_class_id == course_class.pk
                and e.status == "active"
            ]

            for offset in [1, 4, 7, 10, 21]:
                lesson_date = start_date + timedelta(days=offset)

                session, _ = LessonSession.objects.get_or_create(
                    course_class=course_class,
                    lesson_date=lesson_date,
                    start_time=time(hour, 0),
                    defaults={
                        "end_time": time(hour + 1, 30),
                        "room": course_class.room,
                        "teacher": course_class.teacher,
                        "lesson_topic": "Ôn tập và luyện bài tập",
                        "status": (
                            "COMPLETED"
                            if offset <= 10
                            else "SCHEDULED"
                        ),
                    },
                )

                if session.status != "COMPLETED":
                    continue

                for j, enrollment in enumerate(class_enrollments):
                    statuses = [
                        "present",
                        "present",
                        "present",
                        "late",
                        "absent_excused",
                        "absent_unexcused",
                    ]

                    Attendance.objects.get_or_create(
                        session=session,
                        student=enrollment.student,
                        defaults={
                            "status": statuses[(i + j + offset) % 6],
                            "marked_by": course_class.teacher,
                        },
                    )

        self.stdout.write("Đã chuẩn bị lịch học và điểm danh.")
        for i, enrollment in enumerate(enrollments):
            if enrollment.status != "active":
                continue

            ExamScore.objects.get_or_create(
                course_class=enrollment.course_class,
                student=enrollment.student,
                exam_name="Kiểm tra định kỳ - DEMO",
                defaults={
                    "score": Decimal(60 + i % 41) / Decimal("10"),
                    "comment": "Tiếp tục ôn tập và phát huy.",
                    "exam_date": start_date + timedelta(days=10),
                    "graded_by": enrollment.course_class.teacher,
                },
            )

        self.stdout.write("Đã chuẩn bị bảng điểm.")
        for i, enrollment in enumerate(enrollments):
            if enrollment.status != "active":
                continue

            student = enrollment.student
            course_class = enrollment.course_class

            tuition_fee = Decimal(str(course_class.tuition_fee))

            discount = (
                tuition_fee
                * Decimal(enrollment.discount_percent)
                / Decimal("100")
            ).quantize(Decimal("1"))

            kind = i % 4

            due_date = reference_date + timedelta(
                days=-3 if kind == 3 else 7
            )

            invoice, created = Invoice.objects.get_or_create(
                student_code=student.student_code,
                course_class=course_class,
                billing_month=billing_month,
                defaults={
                    "invoice_code": f"DEMO-HD-{i + 1:03d}",
                    "student_name": student.full_name,
                    "class_name": course_class.name,
                    "tuition_fee": tuition_fee,
                    "discount": discount,
                    "due_date": due_date,
                    "note": "Hóa đơn mẫu",
                },
            )

            if created:
                amount = Decimal("0")

                if kind == 0:
                    amount = invoice.total_amount
                elif kind == 1:
                    amount = (
                        invoice.total_amount / Decimal("2")
                    ).quantize(Decimal("1"))

                if amount > 0:
                    Payment.objects.create(
                        invoice=invoice,
                        amount=amount,
                        payment_method="CASH",
                        collected_by=admin,
                        note="Giao dịch mẫu",
                    )

        self.stdout.write("Đã chuẩn bị hóa đơn và phiếu thu.")
        payroll_month = (
            start_date + timedelta(days=10)
        ).strftime("%Y-%m")

        year, month = map(int, payroll_month.split("-"))

        for i, teacher in enumerate(teachers):
            sessions_taught = LessonSession.objects.filter(
                teacher=teacher.user,
                course_class__code__startswith="DEMO-L",
                lesson_date__year=year,
                lesson_date__month=month,
                status="COMPLETED",
            ).count()

            TeacherPayroll.objects.get_or_create(
                teacher_code=teacher.teacher_code,
                billing_month=payroll_month,
                defaults={
                    "payroll_code": f"DEMO-LUONG-{i + 1:02d}",
                    "teacher_name": teacher.full_name,
                    "sessions_taught": sessions_taught,
                    "rate_per_session": teacher.hourly_rate,
                    "status": ["DRAFT", "APPROVED", "PAID"][i % 3],
                    "note": "Bảng lương mẫu",
                },
            )

        self.stdout.write(
            self.style.SUCCESS(
                "Hoàn thành tạo dữ liệu mẫu!"
            )
        )