from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from contextlib import asynccontextmanager
import os

from app.database.connection import engine, Base
from app.routers import auth, url, web
from app.utils.rate_limiter import limiter

# Lifespan events to create database tables
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Automatically create tables in the database if they don't exist
    Base.metadata.create_all(bind=engine)
    yield

app = FastAPI(
    title="Smart URL Shortener",
    description="A secure and high-performance URL shortening application with analytics.",
    version="1.0.0",
    lifespan=lifespan
)

# SlowAPI Rate Limiting Setup
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# CORS middleware configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files directory
# Ensures static files (CSS, JS, images) are served from app/static/
static_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
if not os.path.exists(static_dir):
    os.makedirs(static_dir)

app.mount("/static", StaticFiles(directory=static_dir), name="static")

# Include Routers
# Note: Auth and URL management routers must be included BEFORE web router
# because the web router contains a wildcard path "/{code}" which would otherwise
# match API endpoints.
app.include_router(auth.router)
app.include_router(url.router)
app.include_router(web.router)

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    # Clean global error handler for any unexpected errors
    return JSONResponse(
        status_code=500,
        content={"detail": "An internal server error occurred. Please try again later."}
    )
