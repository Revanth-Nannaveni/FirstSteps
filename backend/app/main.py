from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .db import Base, engine
from .routers import blocks, compare, flow, masters, styles, users


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(engine)
    yield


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
