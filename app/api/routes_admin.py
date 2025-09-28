"""Admin-only API routes for error overrides and system management."""

import uuid
from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.auth import require_admin
from app.db import get_db
from app.models import AuditLog, ErrorOverride, IngestionError, Trade, User
from app.schemas import (
    ErrorOverride as ErrorOverrideSchema,
    ErrorOverrideCreate,
    TradeCreate,
)

router = APIRouter()


@router.post("/admin/errors/{error_id}/override", response_model=ErrorOverrideSchema)
async def override_error(
    error_id: uuid.UUID,
    override_data: ErrorOverrideCreate,
    request: Request,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """Override an ingestion error (Admin only).
    
    This allows admins to manually override validation errors and optionally
    provide corrected data that will be inserted as a new trade record.
    """
    # Check if error exists
    error = db.query(IngestionError).filter(IngestionError.error_id == error_id).first()
    
    if not error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ingestion error not found"
        )
    
    # Check if error is already overridden
    existing_override = db.query(ErrorOverride).filter(
        ErrorOverride.error_id == error_id,
        ErrorOverride.status == "applied"
    ).first()
    
    if existing_override:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Error has already been overridden"
        )
    
    try:
        # Create error override record
        error_override = ErrorOverride(
            error_id=error_id,
            user_id=current_user.user_id,
            override_reason=override_data.override_reason,
            corrected_data=override_data.corrected_data,
            status="applied",
            applied_at=datetime.utcnow()
        )
        
        db.add(error_override)
        db.flush()  # Get the ID
        
        # If corrected data is provided, create a new trade record
        trade_created = False
        if override_data.corrected_data:
            try:
                # Merge original error data with corrections
                original_data = error.raw_payload or {}
                corrected_data = {**original_data, **override_data.corrected_data}
                
                # Validate and create trade
                trade_data = TradeCreate(**corrected_data)
                
                new_trade = Trade(
                    execution_ts=trade_data.execution_ts,
                    symbol=trade_data.symbol,
                    side=trade_data.side,
                    quantity=trade_data.quantity,
                    price=trade_data.price,
                    broker=trade_data.broker,
                    trader=trade_data.trader,
                    source_file=f"admin_override_{error_override.override_id}"
                )
                
                db.add(new_trade)
                db.flush()
                trade_created = True
                
            except Exception as trade_error:
                # If trade creation fails, note it but don't fail the override
                error_override.status = "applied_with_errors"
                error_override.corrected_data = {
                    **override_data.corrected_data,
                    "trade_creation_error": str(trade_error)
                }
        
        # Log the action
        audit_log = AuditLog(
            user_id=current_user.user_id,
            action="override_error",
            resource_type="ingestion_error",
            resource_id=str(error_id),
            details={
                "override_id": str(error_override.override_id),
                "original_error_type": error.error_type,
                "original_message": error.message,
                "override_reason": override_data.override_reason,
                "trade_created": trade_created,
                "corrected_fields": list(override_data.corrected_data.keys()) if override_data.corrected_data else []
            },
            ip_address=request.client.host,
            user_agent=request.headers.get("user-agent")
        )
        db.add(audit_log)
        
        db.commit()
        db.refresh(error_override)
        
        return error_override
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error creating override: {str(e)}"
        )


@router.get("/admin/errors/{error_id}/overrides", response_model=List[ErrorOverrideSchema])
async def get_error_overrides(
    error_id: uuid.UUID,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """Get all overrides for a specific error (Admin only)."""
    overrides = db.query(ErrorOverride).filter(
        ErrorOverride.error_id == error_id
    ).order_by(ErrorOverride.created_at.desc()).all()
    
    return overrides


@router.post("/admin/overrides/{override_id}/revert")
async def revert_error_override(
    override_id: uuid.UUID,
    request: Request,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """Revert an error override (Admin only).
    
    This marks the override as reverted and optionally removes any trades
    that were created as part of the override.
    """
    override = db.query(ErrorOverride).filter(
        ErrorOverride.override_id == override_id
    ).first()
    
    if not override:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Error override not found"
        )
    
    if override.status == "reverted":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Override has already been reverted"
        )
    
    try:
        # Mark override as reverted
        override.status = "reverted"
        
        # Find and remove any trades created by this override
        trades_removed = 0
        source_file_pattern = f"admin_override_{override_id}"
        
        trades_to_remove = db.query(Trade).filter(
            Trade.source_file == source_file_pattern
        ).all()
        
        for trade in trades_to_remove:
            db.delete(trade)
            trades_removed += 1
        
        # Log the action
        audit_log = AuditLog(
            user_id=current_user.user_id,
            action="revert_override",
            resource_type="error_override",
            resource_id=str(override_id),
            details={
                "original_error_id": str(override.error_id),
                "trades_removed": trades_removed,
                "reverted_by": current_user.username
            },
            ip_address=request.client.host,
            user_agent=request.headers.get("user-agent")
        )
        db.add(audit_log)
        
        db.commit()
        
        return {
            "message": "Override reverted successfully",
            "trades_removed": trades_removed
        }
        
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error reverting override: {str(e)}"
        )


@router.get("/admin/overrides", response_model=List[ErrorOverrideSchema])
async def get_all_overrides(
    skip: int = 0,
    limit: int = 100,
    status_filter: Optional[str] = None,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """Get all error overrides (Admin only)."""
    query = db.query(ErrorOverride)
    
    if status_filter:
        query = query.filter(ErrorOverride.status == status_filter)
    
    overrides = query.order_by(
        ErrorOverride.created_at.desc()
    ).offset(skip).limit(limit).all()
    
    return overrides


@router.get("/admin/overrides/stats")
async def get_override_stats(
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """Get error override statistics (Admin only)."""
    from sqlalchemy import func
    
    # Get override counts by status
    status_counts = db.query(
        ErrorOverride.status,
        func.count(ErrorOverride.override_id).label("count")
    ).group_by(ErrorOverride.status).all()
    
    # Get override counts by user
    user_counts = db.query(
        User.username,
        func.count(ErrorOverride.override_id).label("count")
    ).join(
        ErrorOverride, User.user_id == ErrorOverride.user_id
    ).group_by(User.username).order_by(
        func.count(ErrorOverride.override_id).desc()
    ).limit(10).all()
    
    # Get recent overrides
    recent_overrides = db.query(ErrorOverride).order_by(
        ErrorOverride.created_at.desc()
    ).limit(5).all()
    
    return {
        "status_breakdown": {status: count for status, count in status_counts},
        "top_users": [{"username": username, "count": count} for username, count in user_counts],
        "recent_overrides": [
            {
                "override_id": str(override.override_id),
                "error_id": str(override.error_id),
                "created_at": override.created_at,
                "status": override.status,
                "user_id": override.user_id
            }
            for override in recent_overrides
        ]
    }


@router.post("/admin/system/cleanup-overrides")
async def cleanup_old_overrides(
    request: Request,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
    days_old: int = 90
):
    """Clean up old error overrides (Admin only).
    
    Removes error overrides older than specified days that are in 'reverted' status.
    """
    from datetime import timedelta
    
    cutoff_date = datetime.utcnow() - timedelta(days=days_old)
    
    try:
        # Find old reverted overrides
        old_overrides = db.query(ErrorOverride).filter(
            ErrorOverride.status == "reverted",
            ErrorOverride.created_at < cutoff_date
        ).all()
        
        override_count = len(old_overrides)
        
        # Delete them
        for override in old_overrides:
            db.delete(override)
        
        # Log the action
        audit_log = AuditLog(
            user_id=current_user.user_id,
            action="cleanup_overrides",
            resource_type="system",
            resource_id="cleanup",
            details={
                "days_old": days_old,
                "overrides_removed": override_count,
                "cutoff_date": cutoff_date.isoformat()
            },
            ip_address=request.client.host,
            user_agent=request.headers.get("user-agent")
        )
        db.add(audit_log)
        
        db.commit()
        
        return {
            "message": f"Cleaned up {override_count} old error overrides",
            "overrides_removed": override_count,
            "cutoff_date": cutoff_date
        }
        
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error during cleanup: {str(e)}"
        )


@router.get("/admin/system/health")
async def get_system_health_admin(
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """Get detailed system health information (Admin only)."""
    from sqlalchemy import func, text
    
    try:
        # Database statistics
        db_stats = {}
        
        # Table row counts
        tables = [
            ("users", User),
            ("trades", Trade),
            ("ingestion_errors", IngestionError),
            ("error_overrides", ErrorOverride),
            ("audit_logs", AuditLog)
        ]
        
        for table_name, model in tables:
            count = db.query(func.count(getattr(model, f"{table_name[:-1]}_id" if table_name.endswith('s') else f"{table_name}_id"))).scalar()
            db_stats[f"{table_name}_count"] = count
        
        # Database size (PostgreSQL specific)
        try:
            db_size_result = db.execute(text("SELECT pg_size_pretty(pg_database_size(current_database()))")).fetchone()
            db_stats["database_size"] = db_size_result[0] if db_size_result else "Unknown"
        except:
            db_stats["database_size"] = "Unknown"
        
        # Recent activity
        recent_activity = {
            "recent_logins": db.query(func.count(AuditLog.log_id)).filter(
                AuditLog.action == "successful_login",
                AuditLog.timestamp >= func.now() - text("interval '24 hours'")
            ).scalar(),
            "recent_overrides": db.query(func.count(ErrorOverride.override_id)).filter(
                ErrorOverride.created_at >= func.now() - text("interval '24 hours'")
            ).scalar(),
            "recent_trades": db.query(func.count(Trade.trade_id)).filter(
                Trade.ingested_at >= func.now() - text("interval '24 hours'")
            ).scalar()
        }
        
        return {
            "database_statistics": db_stats,
            "recent_activity_24h": recent_activity,
            "system_status": "healthy",
            "checked_at": datetime.utcnow()
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error retrieving system health: {str(e)}"
        )

