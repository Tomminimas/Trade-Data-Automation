"""Ingestion run-related API routes."""

import uuid
from datetime import datetime, timedelta
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import desc, func
from sqlalchemy.orm import Session

from app.auth import require_admin, require_analyst_or_admin
from app.db import get_db
from app.models import IngestionError, IngestionRun, User
from app.schemas import IngestionError as IngestionErrorSchema, IngestionRun as IngestionRunSchema

router = APIRouter()


@router.get("/runs", response_model=List[IngestionRunSchema])
async def get_ingestion_runs(
    status: Optional[str] = Query(None, description="Filter by run status"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum number of runs to return"),
    offset: int = Query(0, ge=0, description="Number of runs to skip"),
    current_user: User = Depends(require_analyst_or_admin),
    db: Session = Depends(get_db)
):
    """Get ingestion runs with optional filtering.
    
    Returns paginated list of ingestion runs with their statistics.
    """
    try:
        query = db.query(IngestionRun)
        
        if status:
            query = query.filter(IngestionRun.status == status)
        
        runs = query.order_by(desc(IngestionRun.started_at)).offset(offset).limit(limit).all()
        
        return runs
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error retrieving ingestion runs: {str(e)}"
        )


@router.get("/runs/{run_id}", response_model=IngestionRunSchema)
async def get_ingestion_run(run_id: uuid.UUID, db: Session = Depends(get_db)):
    """Get a specific ingestion run by ID."""
    run = db.query(IngestionRun).filter(IngestionRun.run_id == run_id).first()
    
    if not run:
        raise HTTPException(status_code=404, detail="Ingestion run not found")
    
    return run


@router.get("/runs/latest", response_model=IngestionRunSchema)
async def get_latest_ingestion_run(db: Session = Depends(get_db)):
    """Get the most recent ingestion run."""
    run = db.query(IngestionRun).order_by(desc(IngestionRun.started_at)).first()
    
    if not run:
        raise HTTPException(status_code=404, detail="No ingestion runs found")
    
    return run


@router.get("/runs/{run_id}/errors", response_model=List[IngestionErrorSchema])
async def get_ingestion_run_errors(
    run_id: uuid.UUID,
    error_type: Optional[str] = Query(None, description="Filter by error type"),
    limit: int = Query(1000, ge=1, le=5000, description="Maximum number of errors to return"),
    offset: int = Query(0, ge=0, description="Number of errors to skip"),
    db: Session = Depends(get_db)
):
    """Get errors for a specific ingestion run."""
    try:
        # Verify run exists
        run = db.query(IngestionRun).filter(IngestionRun.run_id == run_id).first()
        if not run:
            raise HTTPException(status_code=404, detail="Ingestion run not found")
        
        query = db.query(IngestionError).filter(IngestionError.run_id == run_id)
        
        if error_type:
            query = query.filter(IngestionError.error_type == error_type)
        
        errors = query.order_by(desc(IngestionError.created_at)).offset(offset).limit(limit).all()
        
        return errors
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error retrieving ingestion run errors: {str(e)}"
        )


@router.get("/runs/stats/summary")
async def get_ingestion_runs_summary(
    days: int = Query(7, ge=1, le=365, description="Number of days to look back"),
    db: Session = Depends(get_db)
):
    """Get summary statistics for ingestion runs."""
    try:
        # Calculate date threshold
        date_threshold = datetime.utcnow() - datetime.timedelta(days=days)
        
        # Get basic counts
        total_runs = db.query(IngestionRun).filter(
            IngestionRun.started_at >= date_threshold
        ).count()
        
        # Get counts by status
        completed_runs = db.query(IngestionRun).filter(
            IngestionRun.started_at >= date_threshold,
            IngestionRun.status == "completed"
        ).count()
        
        failed_runs = db.query(IngestionRun).filter(
            IngestionRun.started_at >= date_threshold,
            IngestionRun.status == "failed"
        ).count()
        
        running_runs = db.query(IngestionRun).filter(
            IngestionRun.started_at >= date_threshold,
            IngestionRun.status == "running"
        ).count()
        
        # Get aggregated statistics
        stats = db.query(
            func.sum(IngestionRun.rows_total).label("total_rows"),
            func.sum(IngestionRun.rows_loaded).label("loaded_rows"),
            func.sum(IngestionRun.rows_failed).label("failed_rows"),
            func.avg(IngestionRun.rows_total).label("avg_rows_per_run"),
            func.avg(
                func.extract("epoch", IngestionRun.ended_at - IngestionRun.started_at)
            ).label("avg_duration_seconds")
        ).filter(
            IngestionRun.started_at >= date_threshold,
            IngestionRun.ended_at.isnot(None)
        ).first()
        
        # Calculate error rate
        total_rows = stats.total_rows or 0
        failed_rows = stats.failed_rows or 0
        error_rate = (failed_rows / total_rows * 100) if total_rows > 0 else 0
        
        # Calculate throughput
        avg_duration = stats.avg_duration_seconds or 0
        loaded_rows = stats.loaded_rows or 0
        throughput = (loaded_rows / avg_duration * 60) if avg_duration > 0 else 0
        
        return {
            "period_days": days,
            "total_runs": total_runs,
            "completed_runs": completed_runs,
            "failed_runs": failed_runs,
            "running_runs": running_runs,
            "success_rate": (completed_runs / total_runs * 100) if total_runs > 0 else 0,
            "total_rows_processed": total_rows,
            "total_rows_loaded": loaded_rows,
            "total_rows_failed": failed_rows,
            "error_rate": error_rate,
            "avg_rows_per_run": float(stats.avg_rows_per_run) if stats.avg_rows_per_run else 0,
            "avg_duration_seconds": float(avg_duration),
            "avg_throughput_rows_per_minute": throughput
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error retrieving ingestion runs summary: {str(e)}"
        )


@router.get("/runs/errors/analysis")
async def get_error_analysis(
    days: int = Query(30, ge=1, le=365, description="Number of days to look back"),
    db: Session = Depends(get_db)
):
    """Get error analysis and trends."""
    try:
        # Calculate date threshold
        date_threshold = datetime.utcnow() - datetime.timedelta(days=days)
        
        # Get error counts by type
        error_types = db.query(
            IngestionError.error_type,
            func.count(IngestionError.error_id).label("count"),
            func.count(func.distinct(IngestionError.run_id)).label("affected_runs")
        ).filter(
            IngestionError.created_at >= date_threshold
        ).group_by(IngestionError.error_type).all()
        
        # Get error counts by column
        column_errors = db.query(
            IngestionError.column,
            func.count(IngestionError.error_id).label("count")
        ).filter(
            IngestionError.created_at >= date_threshold,
            IngestionError.column.isnot(None)
        ).group_by(IngestionError.column).order_by(
            desc(func.count(IngestionError.error_id))
        ).limit(10).all()
        
        # Get daily error trends
        daily_errors = db.query(
            func.date(IngestionError.created_at).label("date"),
            func.count(IngestionError.error_id).label("error_count")
        ).filter(
            IngestionError.created_at >= date_threshold
        ).group_by(
            func.date(IngestionError.created_at)
        ).order_by(
            func.date(IngestionError.created_at)
        ).all()
        
        return {
            "period_days": days,
            "error_types": [
                {
                    "error_type": error_type,
                    "count": count,
                    "affected_runs": affected_runs
                }
                for error_type, count, affected_runs in error_types
            ],
            "top_error_columns": [
                {
                    "column": column,
                    "count": count
                }
                for column, count in column_errors
            ],
            "daily_error_trends": [
                {
                    "date": date,
                    "error_count": error_count
                }
                for date, error_count in daily_errors
            ]
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error retrieving error analysis: {str(e)}"
        )


@router.delete("/runs/{run_id}")
async def delete_ingestion_run(
    run_id: uuid.UUID, 
    current_user: User = Depends(require_admin),  # Only admins can delete runs
    db: Session = Depends(get_db)
):
    """Delete an ingestion run and all associated data.
    
    WARNING: This will permanently delete the run and all associated trades and errors.
    """
    try:
        # Get the run
        run = db.query(IngestionRun).filter(IngestionRun.run_id == run_id).first()
        
        if not run:
            raise HTTPException(status_code=404, detail="Ingestion run not found")
        
        # Check if run is still running
        if run.status == "running":
            raise HTTPException(
                status_code=400,
                detail="Cannot delete a running ingestion run"
            )
        
        # Delete associated errors first (due to foreign key constraint)
        db.query(IngestionError).filter(IngestionError.run_id == run_id).delete()
        
        # Delete the run
        db.delete(run)
        db.commit()
        
        return {"message": "Ingestion run deleted successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail=f"Error deleting ingestion run: {str(e)}"
        )


@router.get("/runs/{run_id}/status")
async def get_ingestion_run_status(run_id: uuid.UUID, db: Session = Depends(get_db)):
    """Get the current status of an ingestion run."""
    try:
        run = db.query(IngestionRun).filter(IngestionRun.run_id == run_id).first()
        
        if not run:
            raise HTTPException(status_code=404, detail="Ingestion run not found")
        
        # Calculate progress percentage
        progress = 0
        if run.rows_total > 0:
            progress = (run.rows_loaded + run.rows_failed) / run.rows_total * 100
        
        return {
            "run_id": str(run.run_id),
            "status": run.status,
            "progress_percentage": round(progress, 2),
            "started_at": run.started_at,
            "ended_at": run.ended_at,
            "files_processed": run.files_processed,
            "rows_total": run.rows_total,
            "rows_loaded": run.rows_loaded,
            "rows_failed": run.rows_failed,
            "error_rate": run.error_rate,
            "duration_seconds": run.duration_seconds,
            "throughput_rows_per_minute": run.throughput_rows_per_minute,
            "error_message": run.error_message
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error retrieving run status: {str(e)}"
        )
