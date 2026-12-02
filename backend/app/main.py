from fastapi import FastAPI
from sqlalchemy import text
from backend.app.core.database import engine

app = FastAPI(title="Tutoring Center API")


@app.get("/health/db")
def health_db():
    with engine.connect() as conn:
        db_name = conn.execute(text("SELECT DB_NAME()")).scalar()
    return {"status": "ok", "database": db_name}