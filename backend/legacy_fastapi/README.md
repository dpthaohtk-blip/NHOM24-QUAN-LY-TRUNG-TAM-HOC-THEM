# Bản thử kết nối SQL Server bằng FastAPI

Thư mục này lưu bản thử nghiệm có đường dẫn `GET /health/db`. Django không nạp ứng dụng này khi chạy `python manage.py runserver`. Các thư viện FastAPI, SQLAlchemy, pyodbc và python-dotenv không nằm trong bộ phụ thuộc Django của dự án.

Nếu còn duy trì dịch vụ thử nghiệm, thay đường dẫn khởi chạy `backend.app.main:app` bằng `backend.legacy_fastapi.main:app` từ thư mục gốc dự án. Vị trí tệp cấu hình vẫn là `backend/.env`. Không đưa tệp này lên Git.
