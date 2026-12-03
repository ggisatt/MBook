from fastapi import Depends, FastAPI
from sqlalchemy import text
from sqlmodel import Session

from app.db import get_session

app = FastAPI(title="MBook API", version="0.1.0")


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/db-check")
def db_check(session: Session = Depends(get_session)):
    row = session.execute(text("SELECT VERSION(), DATABASE()")).one()
    return {"mysql_version": row[0], "database": row[1]}
