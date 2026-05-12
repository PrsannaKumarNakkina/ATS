from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.routers import auth, users, jobs, candidates, applications, exams, interviews, scorecards, offers, onboarding, notifications, analytics


@asynccontextmanager
async def lifespan(app: FastAPI):
    import os
    os.makedirs(settings.upload_dir, exist_ok=True)
    yield


app = FastAPI(
    title="Recruitment ATS API",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/api/v1/auth", tags=["auth"])
app.include_router(users.router, prefix="/api/v1/users", tags=["users"])
app.include_router(jobs.router, prefix="/api/v1/jobs", tags=["jobs"])
app.include_router(candidates.router, prefix="/api/v1/candidates", tags=["candidates"])
app.include_router(applications.router, prefix="/api/v1/applications", tags=["applications"])
app.include_router(exams.router, prefix="/api/v1/exams", tags=["exams"])
app.include_router(interviews.router, prefix="/api/v1/interviews", tags=["interviews"])
app.include_router(scorecards.router, prefix="/api/v1/scorecards", tags=["scorecards"])
app.include_router(offers.router, prefix="/api/v1/offers", tags=["offers"])
app.include_router(onboarding.router, prefix="/api/v1/onboarding", tags=["onboarding"])
app.include_router(notifications.router, prefix="/api/v1/notifications", tags=["notifications"])
app.include_router(analytics.router, prefix="/api/v1/analytics", tags=["analytics"])


@app.get("/health")
async def health():
    return {"status": "ok"}
