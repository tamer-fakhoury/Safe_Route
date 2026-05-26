from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from app.core.config import get_settings
from app.core.logging import logger
from app.api import auth, trips, students, routes, buses, ws

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    await logger.info("starting", app=settings.app_name)
    yield
    await logger.info("shutting down", app=settings.app_name)


app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix=settings.api_v1_prefix)
app.include_router(students.router, prefix=settings.api_v1_prefix)
app.include_router(buses.router, prefix=settings.api_v1_prefix)
app.include_router(routes.router, prefix=settings.api_v1_prefix)
app.include_router(trips.router, prefix=settings.api_v1_prefix)
app.include_router(ws.router, prefix=settings.api_v1_prefix)


@app.exception_handler(ConnectionError)
async def db_unavailable(request: Request, exc: ConnectionError):
    await logger.error("db_unavailable", error=str(exc))
    return JSONResponse(status_code=503, content={"detail": "Service temporarily unavailable"})


@app.get("/health")
async def health():
    return {"status": "ok", "app": settings.app_name}
