"""FastAPI application entry point."""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pathlib import Path

from app.config import get_settings
from app.api.routes import router
from app.api.scheduler import ReportScheduler


# Global scheduler instance
scheduler = ReportScheduler()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler."""
    # Startup
    scheduler.start()
    print("Report scheduler started")

    yield

    # Shutdown
    scheduler.stop()
    print("Report scheduler stopped")


def create_app() -> FastAPI:
    """Create FastAPI application."""
    settings = get_settings()

    app = FastAPI(
        title="Automated Report Generator",
        description="AI-powered business report generation system",
        version="1.0.0",
        lifespan=lifespan,
    )

    # CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],  # Configure appropriately for production
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Include API routes
    app.include_router(router)

    # Serve generated reports as static files
    reports_path = Path(settings.reports_output_dir)
    reports_path.mkdir(parents=True, exist_ok=True)
    app.mount("/reports", StaticFiles(directory=reports_path), name="reports")

    return app


app = create_app()


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "service": "Automated Report Generator",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/api/v1/health",
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
