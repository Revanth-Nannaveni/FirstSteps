from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from sqlalchemy import inspect, text
from sqlalchemy.orm import Session

from .auth import give_sample_users_a_login
from .db import Base, engine
from .routers import blocks, compare, flow, masters, styles, users


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(engine)
    _add_new_columns()
    styles.stop_interrupted_readings(engine)
    with Session(engine) as db:
        give_sample_users_a_login(db)
    yield


# Columns added after a database was first created: create_all makes new tables only, so add these to an
# existing database (SQLite keeps the data; the new column starts empty).
NEW_COLUMNS = {"styles": {"product_draft": "JSON", "reading": "JSON"},
               "users": {"email": "VARCHAR(120)", "password_hash": "VARCHAR(200)"}}


def _add_new_columns() -> None:
    have = inspect(engine)
    with engine.begin() as conn:
        for table, columns in NEW_COLUMNS.items():
            existing = {c["name"] for c in have.get_columns(table)}
            for name, kind in columns.items():
                if name not in existing:
                    conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {name} {kind}"))


app = FastAPI(title="First Steps Costing API", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(masters.router)
app.include_router(styles.router)
app.include_router(users.router)
app.include_router(blocks.router)
app.include_router(compare.router)
app.include_router(flow.router)


@app.get("/api/health")
def health():
    return {"status": "ok"}
