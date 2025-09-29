from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarHTTPException

from app.db import init_db
from app.routers.health_router import router as health_router
from app.routers.predict_router import router as predict_router
from app.routers.notify_router import router as notify_router
from app.routers.users_router import router as users_router
from app.routers.alerts_router import router as alerts_router

import os

app = FastAPI(title="Violence Detection MVP", version="0.0.6")
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("CORS_ORIGINS", "*").split(","),
    allow_credentials=True, allow_methods=["*"], allow_headers=["*"],
)

@app.on_event("startup")
def _startup():
    init_db()


@app.exception_handler(StarHTTPException)
async def http_exc_handler(request: Request, exc: StarHTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": {"code": exc.status_code, "message": exc.detail}},
    )

@app.exception_handler(RequestValidationError)
async def validation_exc_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=422,
        content={"error": {"code": 422, "message": exc.errors()}},
    )

@app.exception_handler(Exception)
async def unhandled_exc_handler(request: Request, exc: Exception):
    # logea aquí si quieres: print/reporter/etc.
    return JSONResponse(
        status_code=500,
        content={"error": {"code": 500, "message": "Internal Server Error"}},
    )

# --- Routers ---
app.include_router(health_router,  prefix="/health",  tags=["health"])
app.include_router(predict_router, prefix="/predict", tags=["predict"])
app.include_router(notify_router,  prefix="/notify",  tags=["notify"])
app.include_router(users_router,   prefix="/users",   tags=["users"])
app.include_router(alerts_router,  prefix="/alerts",  tags=["alerts"])
