from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .db import init_db
from .routers import briefing, chat, materials, notes, plan, quiz, report, settings, sources, topics
from .scheduler import shutdown_scheduler, start_scheduler


@asynccontextmanager
async def lifespan(app: FastAPI):
    start_scheduler()
    yield
    shutdown_scheduler()


app = FastAPI(title="AFS · Agent For Students", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

init_db()

app.include_router(topics.router)
app.include_router(materials.router)
app.include_router(chat.router)
app.include_router(quiz.router)
app.include_router(report.router)
app.include_router(plan.router)
app.include_router(briefing.router)
app.include_router(sources.router)
app.include_router(notes.router)
app.include_router(settings.router)


@app.get("/api/health")
def health():
    return {"status": "ok"}
