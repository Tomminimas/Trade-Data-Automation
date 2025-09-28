"""FastAPI main application."""

import time
from datetime import datetime
from typing import Dict, Any

from fastapi import FastAPI, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.openapi.utils import get_openapi

from app.config import settings
from app.api.routes_trades import router as trades_router
from app.api.routes_runs import router as runs_router
from app.api.routes_auth import router as auth_router
from app.api.routes_admin import router as admin_router
from app.schemas import HealthCheck, ErrorResponse


# Create FastAPI application
app = FastAPI(
    title="Trade Data Automation API",
    description="Automated system for processing trade data with validation, transformation, and loading",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Add trusted host middleware for security
if settings.is_production:
    app.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=["*"]  # Configure with your actual domains
    )

# Include routers
app.include_router(auth_router, prefix=settings.api_v1_str, tags=["authentication"])
app.include_router(admin_router, prefix=settings.api_v1_str, tags=["admin"])
app.include_router(trades_router, prefix=settings.api_v1_str, tags=["trades"])
app.include_router(runs_router, prefix=settings.api_v1_str, tags=["runs"])

# Application startup time
startup_time = time.time()


@app.middleware("http")
async def add_process_time_header(request: Request, call_next):
    """Add processing time header to responses."""
    start_time = time.time()
    response = await call_next(request)
    process_time = time.time() - start_time
    response.headers["X-Process-Time"] = str(process_time)
    return response


@app.middleware("http")
async def add_request_id_header(request: Request, call_next):
    """Add request ID header for tracking."""
    import uuid
    request_id = str(uuid.uuid4())
    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    return response


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    """Custom HTTP exception handler."""
    return JSONResponse(
        status_code=exc.status_code,
        content=ErrorResponse(
            error=exc.detail,
            detail=f"Request failed with status {exc.status_code}",
            request_id=request.headers.get("X-Request-ID")
        ).dict()
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """General exception handler."""
    return JSONResponse(
        status_code=500,
        content=ErrorResponse(
            error="Internal server error",
            detail=str(exc) if settings.debug else "An unexpected error occurred",
            request_id=request.headers.get("X-Request-ID")
        ).dict()
    )


@app.get("/", response_model=Dict[str, Any])
async def root():
    """Root endpoint with API information."""
    return {
        "message": "Trade Data Automation API",
        "version": "1.0.0",
        "docs_url": "/docs",
        "health_url": "/health",
        "api_v1_url": settings.api_v1_str
    }


@app.get("/health", response_model=HealthCheck)
async def health_check():
    """Health check endpoint."""
    from app.db import engine
    
    # Check database connection
    try:
        with engine.connect() as conn:
            conn.execute("SELECT 1")
        database_status = "healthy"
    except Exception as e:
        database_status = f"unhealthy: {str(e)}"
    
    uptime_seconds = time.time() - startup_time
    
    return HealthCheck(
        status="healthy" if database_status == "healthy" else "unhealthy",
        timestamp=datetime.utcnow(),
        version="1.0.0",
        database_status=database_status,
        uptime_seconds=uptime_seconds
    )


@app.get("/metrics")
async def metrics():
    """Basic metrics endpoint."""
    from app.db import engine
    from sqlalchemy import text
    
    try:
        with engine.connect() as conn:
            # Get basic database metrics
            result = conn.execute(text("""
                SELECT 
                    COUNT(*) as total_trades,
                    COUNT(DISTINCT symbol) as unique_symbols,
                    COUNT(DISTINCT trader) as unique_traders,
                    COUNT(DISTINCT broker) as unique_brokers
                FROM trades
                WHERE ingested_at >= CURRENT_DATE - INTERVAL '7 days'
            """))
            db_metrics = result.fetchone()
            
            # Get ingestion run metrics
            result = conn.execute(text("""
                SELECT 
                    COUNT(*) as total_runs,
                    AVG(calculate_error_rate(rows_total, rows_failed)) as avg_error_rate,
                    AVG(calculate_throughput(rows_loaded, EXTRACT(EPOCH FROM (ended_at - started_at)))) as avg_throughput
                FROM ingestion_runs
                WHERE started_at >= CURRENT_DATE - INTERVAL '7 days'
            """))
            run_metrics = result.fetchone()
            
        return {
            "database_metrics": {
                "total_trades_7d": db_metrics.total_trades,
                "unique_symbols_7d": db_metrics.unique_symbols,
                "unique_traders_7d": db_metrics.unique_traders,
                "unique_brokers_7d": db_metrics.unique_brokers
            },
            "ingestion_metrics": {
                "total_runs_7d": run_metrics.total_runs,
                "avg_error_rate_7d": float(run_metrics.avg_error_rate) if run_metrics.avg_error_rate else 0,
                "avg_throughput_7d": float(run_metrics.avg_throughput) if run_metrics.avg_throughput else 0
            },
            "system_metrics": {
                "uptime_seconds": time.time() - startup_time,
                "environment": settings.app_env,
                "debug_mode": settings.debug
            }
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error retrieving metrics: {str(e)}")


def custom_openapi():
    """Custom OpenAPI schema."""
    if app.openapi_schema:
        return app.openapi_schema
    
    openapi_schema = get_openapi(
        title="Trade Data Automation API",
        version="1.0.0",
        description="""
        ## Trade Data Automation System
        
        A production-ready automated system for processing trade data with:
        
        * **CSV/Excel Ingestion** - Upload and process trade data files
        * **Data Validation** - Comprehensive validation using Great Expectations
        * **Data Transformation** - Clean and normalize trade data
        * **Database Loading** - Efficient loading into PostgreSQL
        * **Metrics & KPIs** - Real-time performance monitoring
        * **Error Tracking** - Detailed error logging and analysis
        
        ## Key Features
        
        * Bulk trade upload with validation
        * Real-time KPI calculation
        * Ingestion run tracking
        * Error analysis and reporting
        * RESTful API with OpenAPI documentation
        
        ## Authentication
        
        Currently no authentication is required. In production, implement proper authentication.
        """,
        routes=app.routes,
    )
    
    # Add custom tags
    openapi_schema["tags"] = [
        {
            "name": "trades",
            "description": "Trade data operations including bulk upload and querying"
        },
        {
            "name": "runs",
            "description": "Ingestion run tracking and monitoring"
        },
        {
            "name": "kpis",
            "description": "Key performance indicators and metrics"
        }
    ]
    
    app.openapi_schema = openapi_schema
    return app.openapi_schema


app.openapi = custom_openapi


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "app.api.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.reload,
        log_level=settings.log_level.lower()
    )
