from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.db.session import Base, engine, SessionLocal
from app.db.bootstrap import ensure_core_safety_rules
from app.api import auth, hospitals, patients, doctors, beds, resources, agents, conflicts, safety, analytics, xai, integrations, rl
from app.websocket import ws


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Phase 1 uses create_all for a fast local bootstrap. A hand-written
    # Alembic initial revision matching these models also ships in
    # alembic/versions/ for environments that require managed migrations.
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        ensure_core_safety_rules(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title="MediOrchestrAI API",
    description="Research Simulation Prototype — Not for Clinical Use",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.FRONTEND_ORIGIN],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(hospitals.router)
app.include_router(patients.router)
app.include_router(doctors.router)
app.include_router(beds.router)
app.include_router(resources.router)
app.include_router(agents.router)
app.include_router(conflicts.router)
app.include_router(safety.router)
app.include_router(analytics.router)
app.include_router(xai.router)
app.include_router(integrations.router)
app.include_router(rl.router)
app.include_router(ws.router)


@app.get("/api/health")
def health():
    return {"status": "ok", "environment": settings.ENVIRONMENT}
