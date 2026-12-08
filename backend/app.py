import sqlite3
from pathlib import Path
from flask import Flask, jsonify, send_from_directory
from models import SQLITE_SCHEMA

BASE_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = BASE_DIR / "frontend"
DB_PATH = BASE_DIR / "backend" / "center_python.db"

app = Flask(__name__, static_folder=str(FRONTEND_DIR), static_url_path="")


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_database():
    conn = get_connection()
    conn.executescript(SQLITE_SCHEMA)
    conn.commit()
    conn.close()


@app.route("/")
def serve_frontend():
    return send_from_directory(FRONTEND_DIR, "index.html")


@app.route("/api/health")
def health_check():
    return jsonify({"status": "ok", "language": "python", "framework": "flask"})


if __name__ == "__main__":
    init_database()
    app.run(host="127.0.0.1", port=5000, debug=True)