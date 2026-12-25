# app/main.py
from __future__ import annotations

import os
from contextlib import asynccontextmanager
from collections.abc import AsyncIterator
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles

from .db import init_db
from .api.routes import router as api_router
from .security import whoami  # Import the whoami function instead of router
from app.config import settings
from starlette.middleware.sessions import SessionMiddleware

@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    # Startup
    init_db()
    if os.environ.get("DEMO_SEED") == "1":
        # Public demo: rebuild the invented demo data (fresh dates) on every start.
        from .demo_seed import seed_demo_data
        seed_demo_data(reset=True)
    yield
    # Shutdown (optional) — add cleanup here if needed


app = FastAPI(title="Clinic Management System", lifespan=lifespan)

# Add session middleware once, using the configured secret from .env
app.add_middleware(
    SessionMiddleware,
    secret_key=settings.session_secret_key,
    session_cookie="clinic_session",  # optional: gives your cookie a clear name
)

templates = Jinja2Templates(directory="templates")

# Mount /static only if the directory exists (prevents runtime error)
if Path("static").exists():
    app.mount("/static", StaticFiles(directory="static"), name="static")

# Home page route - redirect to student dashboard
@app.get("/")
def home_page():
    """Home page redirects to student dashboard"""
    return RedirectResponse(url="/student")

@app.get("/staff/login")
def staff_login_page(request: Request):
    return templates.TemplateResponse("staff-login.html", {"request": request})

# @app.get("/test-login")
# def test_login_page(request: Request):
    # return templates.TemplateResponse("test-login.html", {"request": request})

@app.get("/staff")
def staff_dashboard(request: Request):
    return templates.TemplateResponse("staff.html", {"request": request})

@app.get("/student")
def student_dashboard(request: Request):
    return templates.TemplateResponse("student.html", {"request": request})

# Add the whoami endpoint directly to the main app
@app.get("/api/whoami")
def whoami_endpoint(request: Request):
    """
    Returns the current user role and email from session.
    """
    return whoami(request)

# API router
app.include_router(api_router, prefix="/api")