from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlmodel import Session, select
from app.config import settings
from app.database import engine, init_db
from app.models import Account
from app.routers import calendar, envelopes, transactions

STATIC_DIR = Path(__file__).resolve().parent.parent / "static"


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    with Session(engine) as session:
        if session.exec(select(Account)).first() is None:
            session.add(Account(name="Primary Checking", account_type="checking", current_balance=0.0))
            session.commit()
    yield


app = FastAPI(title=settings.app_name, lifespan=lifespan)

app.include_router(envelopes.router)
app.include_router(transactions.router)
app.include_router(calendar.router)

if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "app": settings.app_name}


@app.get("/")
def serve_pwa() -> FileResponse:
    index_path = STATIC_DIR / "index.html"
    return FileResponse(index_path)