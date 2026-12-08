import sqlite3
from pathlib import Path
from flask import Flask, jsonify, request, send_from_directory
from models import SQLITE_SCHEMA

BASE_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = BASE_DIR / "frontend"
DB_PATH = BASE_DIR / "backend" / "center_python.db"

app = Flask(__name__, static_folder=str(FRONTEND_DIR), static_url_path="")


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def seed_sample_data(conn):
    if conn.execute("SELECT COUNT(*) AS cnt FROM course_classes").fetchone()["cnt"] == 0:
        conn.execute(
            "INSERT INTO course_classes (id, name, teacher_name, schedule_rule, room) VALUES (?, ?, ?, ?, ?)",
            (1, "Toán 10A1", "Thầy Minh", "Thứ 2 - Thứ 4 - Thứ 6 (17:30 - 19:00)", "Phòng 201"),
        )
    if conn.execute("SELECT COUNT(*) AS cnt FROM lesson_sessions").fetchone()["cnt"] == 0:
        conn.executemany(
            "INSERT INTO lesson_sessions (id, class_id, session_date, time_slot, room, is_completed) VALUES (?, ?, ?, ?, ?, ?)",
            [
                (1, 1, "2026-12-07", "17:30 - 19:00", "Phòng 201", 0),
                (2, 1, "2026-12-09", "17:30 - 19:00", "Phòng 201", 0),
                (3, 1, "2026-12-11", "17:30 - 19:00", "Phòng 201", 0),
            ],
        )
    if conn.execute("SELECT COUNT(*) AS cnt FROM students").fetchone()["cnt"] == 0:
        conn.executemany(
            "INSERT INTO students (id, class_id, full_name, phone) VALUES (?, ?, ?, ?)",
            [
                (1, 1, "Nguyễn Minh Anh", "0901111222"),
                (2, 1, "Trần Gia Huy", "0902222333"),
                (3, 1, "Lê Thu Thảo", "0903333444"),
            ],
        )
    conn.commit()


def init_database():
    conn = get_connection()
    conn.executescript(SQLITE_SCHEMA)
    seed_sample_data(conn)
    conn.close()


@app.route("/")
def serve_frontend():
    return send_from_directory(FRONTEND_DIR, "index.html")


@app.route("/api/health")
def health_check():
    return jsonify({"status": "ok", "language": "python", "framework": "flask"})


@app.route("/api/overview")
def get_overview():
    conn = get_connection()
    classes = [dict(row) for row in conn.execute("SELECT * FROM course_classes").fetchall()]
    sessions = [dict(row) for row in conn.execute("SELECT * FROM lesson_sessions ORDER BY session_date").fetchall()]
    students = [dict(row) for row in conn.execute("SELECT * FROM students").fetchall()]
    attendances = [dict(row) for row in conn.execute("SELECT * FROM attendances").fetchall()]
    scores = [dict(row) for row in conn.execute("SELECT * FROM exam_scores").fetchall()]
    conn.close()
    return jsonify({
        "classes": classes,
        "sessions": sessions,
        "students": students,
        "attendances": attendances,
        "scores": scores,
    })


@app.route("/api/attendance", methods=["POST"])
def save_attendance():
    payload = request.get_json(silent=True) or {}
    session_id = int(payload.get("session_id", 0))
    records = payload.get("records", [])
    if not session_id:
        return jsonify({"message": "Thiếu mã buổi học."}), 400

    conn = get_connection()
    for rec in records:
        student_id = int(rec["student_id"])
        status = rec.get("status", "present")
        note = rec.get("note", "")
        conn.execute(
            """
            INSERT INTO attendances (session_id, student_id, status, note)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(session_id, student_id)
            DO UPDATE SET status = excluded.status, note = excluded.note
            """,
            (session_id, student_id, status, note),
        )
    conn.execute("UPDATE lesson_sessions SET is_completed = 1 WHERE id = ?", (session_id,))
    conn.commit()
    conn.close()
    return jsonify({"message": "Đã lưu sổ điểm danh thành công."})


@app.route("/api/scores", methods=["POST"])
def save_scores():
    payload = request.get_json(silent=True) or {}
    class_id = int(payload.get("class_id", 1))
    exam_name = str(payload.get("exam_name", "")).strip()
    items = payload.get("scores", [])

    if not exam_name:
        return jsonify({"message": "Vui lòng nhập tên bài kiểm tra."}), 400

    conn = get_connection()
    for item in items:
        student_id = int(item["student_id"])
        score_val = float(item["score"])
        comment = item.get("comment", "")
        if score_val < 0 or score_val > 10:
            conn.close()
            return jsonify({"message": "Điểm phải nằm trong khoảng 0 đến 10."}), 400
        conn.execute(
            "INSERT INTO exam_scores (class_id, student_id, exam_name, score, comment) VALUES (?, ?, ?, ?, ?)",
            (class_id, student_id, exam_name, score_val, comment),
        )
    conn.commit()
    conn.close()
    return jsonify({"message": "Đã lưu bảng điểm lớp thành công."})


if __name__ == "__main__":
    init_database()
    app.run(host="127.0.0.1", port=5000, debug=True)