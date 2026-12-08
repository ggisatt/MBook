from fastapi import FastAPI
from sqlalchemy import text
from sqlmodel import Session, select

from app.api.auth import router as auth_router
from app.api.categories import router as categories_router
from app.api.tags import router as tags_router
from app.api.transactions import router as transactions_router
from app.db import engine
from app.models import Category

app = FastAPI(title="MBook API", version="0.1.0")

app.include_router(auth_router)
app.include_router(categories_router)
app.include_router(tags_router)
app.include_router(transactions_router)


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/db-check")
def db_check():
    with Session(engine) as session:
        row = session.execute(text("SELECT VERSION(), DATABASE()")).one()
        count = session.exec(select(Category)).all()
    return {
        "mysql_version": row[0],
        "database": row[1],
        "categories": len(count),
    }
