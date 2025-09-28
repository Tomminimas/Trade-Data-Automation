"""Data loading module for inserting trade data into PostgreSQL."""

import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd
from prefect import task
from prefect.logging import get_run_logger
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.db import SessionLocal
from app.models import IngestionError, IngestionRun, Trade
from app.schemas import TradeCreate


@task(name="create_ingestion_run")
def create_ingestion_run(
    source_files: List[str],
    total_rows: int
) -> uuid.UUID:
    """Create a new ingestion run record.
    
    Args:
        source_files: List of source file names
        total_rows: Total number of rows to process
        
    Returns:
        Ingestion run ID
    """
    logger = get_run_logger()
    
    db = SessionLocal()
    try:
        ingestion_run = IngestionRun(
            files_processed=len(source_files),
            rows_total=total_rows,
            status='running',
            source_files=source_files
        )
        
        db.add(ingestion_run)
        db.commit()
        db.refresh(ingestion_run)
        
        run_id = ingestion_run.run_id
        logger.info(f"Created ingestion run: {run_id}")
        return run_id
        
    except Exception as e:
        db.rollback()
        logger.error(f"Error creating ingestion run: {e}")
        raise
    finally:
        db.close()


@task(name="load_trades_to_database")
def load_trades_to_database(
    df: pd.DataFrame,
    run_id: uuid.UUID,
    batch_size: int = 1000
) -> Tuple[int, int, List[Dict[str, Any]]]:
    """Load trades to database with error handling.
    
    Args:
        df: DataFrame containing trade data
        run_id: Ingestion run ID
        batch_size: Number of rows to process in each batch
        
    Returns:
        Tuple of (successful_rows, failed_rows, errors)
    """
    logger = get_run_logger()
    
    successful_rows = 0
    failed_rows = 0
    errors = []
    
    db = SessionLocal()
    try:
        # Process in batches
        for i in range(0, len(df), batch_size):
            batch_df = df.iloc[i:i + batch_size]
            batch_errors = _process_batch(db, batch_df, run_id, i)
            
            successful_rows += len(batch_df) - len(batch_errors)
            failed_rows += len(batch_errors)
            errors.extend(batch_errors)
            
            logger.info(f"Processed batch {i//batch_size + 1}: {len(batch_df)} rows")
        
        db.commit()
        logger.info(f"Database load complete: {successful_rows} successful, {failed_rows} failed")
        
    except Exception as e:
        db.rollback()
        logger.error(f"Error loading trades to database: {e}")
        raise
    finally:
        db.close()
    
    return successful_rows, failed_rows, errors


def _process_batch(
    db: Session,
    batch_df: pd.DataFrame,
    run_id: uuid.UUID,
    start_index: int
) -> List[Dict[str, Any]]:
    """Process a batch of trades."""
    logger = get_run_logger()
    errors = []
    
    for idx, row in batch_df.iterrows():
        try:
            # Create trade record
            trade = Trade(
                execution_ts=row['execution_ts'],
                symbol=row['symbol'],
                side=row['side'],
                quantity=row['quantity'],
                price=row['price'],
                broker=row['broker'],
                trader=row['trader'],
                source_file=row.get('source_file')
            )
            
            db.add(trade)
            db.flush()  # Flush to get the ID but don't commit yet
            
        except Exception as e:
            # Log the error and continue
            error_info = {
                'error_type': 'database',
                'column': None,
                'message': str(e),
                'row_number': start_index + idx,
                'raw_payload': row.to_dict()
            }
            errors.append(error_info)
            
            # Create error record
            ingestion_error = IngestionError(
                run_id=run_id,
                row_number=start_index + idx,
                message=str(e),
                error_type='database',
                raw_payload=row.to_dict()
            )
            db.add(ingestion_error)
            
            logger.warning(f"Error processing row {start_index + idx}: {e}")
    
    return errors


@task(name="update_ingestion_run")
def update_ingestion_run(
    run_id: uuid.UUID,
    successful_rows: int,
    failed_rows: int,
    errors: List[Dict[str, Any]],
    status: str = 'completed'
) -> None:
    """Update ingestion run with final statistics.
    
    Args:
        run_id: Ingestion run ID
        successful_rows: Number of successfully loaded rows
        failed_rows: Number of failed rows
        errors: List of errors
        status: Final status of the run
    """
    logger = get_run_logger()
    
    db = SessionLocal()
    try:
        ingestion_run = db.query(IngestionRun).filter(IngestionRun.run_id == run_id).first()
        
        if not ingestion_run:
            raise ValueError(f"Ingestion run not found: {run_id}")
        
        # Update statistics
        ingestion_run.rows_loaded = successful_rows
        ingestion_run.rows_failed = failed_rows
        ingestion_run.status = status
        ingestion_run.ended_at = datetime.utcnow()
        
        # Add error message if there were failures
        if failed_rows > 0:
            error_summary = f"Failed to process {failed_rows} rows. See ingestion_errors table for details."
            ingestion_run.error_message = error_summary
        
        db.commit()
        logger.info(f"Updated ingestion run {run_id}: {successful_rows} successful, {failed_rows} failed")
        
    except Exception as e:
        db.rollback()
        logger.error(f"Error updating ingestion run: {e}")
        raise
    finally:
        db.close()


@task(name="upsert_trades")
def upsert_trades(
    df: pd.DataFrame,
    run_id: uuid.UUID,
    batch_size: int = 1000
) -> Tuple[int, int, List[Dict[str, Any]]]:
    """Upsert trades using PostgreSQL's ON CONFLICT clause.
    
    Args:
        df: DataFrame containing trade data
        run_id: Ingestion run ID
        batch_size: Number of rows to process in each batch
        
    Returns:
        Tuple of (successful_rows, failed_rows, errors)
    """
    logger = get_run_logger()
    
    successful_rows = 0
    failed_rows = 0
    errors = []
    
    db = SessionLocal()
    try:
        # Use bulk upsert for better performance
        for i in range(0, len(df), batch_size):
            batch_df = df.iloc[i:i + batch_size]
            batch_successful, batch_failed, batch_errors = _bulk_upsert_batch(
                db, batch_df, run_id, i
            )
            
            successful_rows += batch_successful
            failed_rows += batch_failed
            errors.extend(batch_errors)
            
            logger.info(f"Upserted batch {i//batch_size + 1}: {batch_successful} successful, {batch_failed} failed")
        
        db.commit()
        logger.info(f"Bulk upsert complete: {successful_rows} successful, {failed_rows} failed")
        
    except Exception as e:
        db.rollback()
        logger.error(f"Error in bulk upsert: {e}")
        raise
    finally:
        db.close()
    
    return successful_rows, failed_rows, errors


def _bulk_upsert_batch(
    db: Session,
    batch_df: pd.DataFrame,
    run_id: uuid.UUID,
    start_index: int
) -> Tuple[int, int, List[Dict[str, Any]]]:
    """Perform bulk upsert for a batch of trades."""
    logger = get_run_logger()
    
    successful_rows = 0
    failed_rows = 0
    errors = []
    
    # Convert DataFrame to list of dictionaries
    trades_data = batch_df.to_dict('records')
    
    try:
        # Use PostgreSQL's ON CONFLICT for upsert
        upsert_query = text("""
            INSERT INTO trades (
                execution_ts, symbol, side, quantity, price, 
                broker, trader, source_file, ingested_at
            ) VALUES (
                :execution_ts, :symbol, :side, :quantity, :price,
                :broker, :trader, :source_file, NOW()
            )
            ON CONFLICT (execution_ts, symbol, side, quantity, price, broker)
            DO UPDATE SET
                trader = EXCLUDED.trader,
                source_file = EXCLUDED.source_file,
                ingested_at = NOW()
        """)
        
        # Execute bulk upsert
        result = db.execute(upsert_query, trades_data)
        successful_rows = len(trades_data)
        
        logger.info(f"Bulk upsert successful for {successful_rows} rows")
        
    except Exception as e:
        # If bulk upsert fails, fall back to individual inserts
        logger.warning(f"Bulk upsert failed, falling back to individual inserts: {e}")
        
        for idx, trade_data in enumerate(trades_data):
            try:
                trade = Trade(**trade_data)
                db.add(trade)
                successful_rows += 1
                
            except Exception as row_error:
                error_info = {
                    'error_type': 'database',
                    'column': None,
                    'message': str(row_error),
                    'row_number': start_index + idx,
                    'raw_payload': trade_data
                }
                errors.append(error_info)
                failed_rows += 1
                
                # Create error record
                ingestion_error = IngestionError(
                    run_id=run_id,
                    row_number=start_index + idx,
                    message=str(row_error),
                    error_type='database',
                    raw_payload=trade_data
                )
                db.add(ingestion_error)
    
    return successful_rows, failed_rows, errors


@task(name="validate_database_constraints")
def validate_database_constraints(df: pd.DataFrame) -> List[Dict[str, Any]]:
    """Validate data against database constraints before loading."""
    logger = get_run_logger()
    
    errors = []
    
    # Check for duplicate trades (based on unique constraint)
    duplicate_mask = df.duplicated(
        subset=['execution_ts', 'symbol', 'side', 'quantity', 'price', 'broker'],
        keep=False
    )
    
    if duplicate_mask.any():
        duplicate_indices = df[duplicate_mask].index.tolist()
        for idx in duplicate_indices:
            errors.append({
                'error_type': 'validation',
                'column': None,
                'message': "Duplicate trade detected (violates unique constraint)",
                'row_number': idx,
                'raw_payload': df.loc[idx].to_dict()
            })
    
    # Check for null values in required fields
    required_fields = ['execution_ts', 'symbol', 'side', 'quantity', 'price', 'broker', 'trader']
    for field in required_fields:
        if field in df.columns:
            null_mask = df[field].isnull()
            if null_mask.any():
                null_indices = df[null_mask].index.tolist()
                for idx in null_indices:
                    errors.append({
                        'error_type': 'validation',
                        'column': field,
                        'message': f"Required field {field} cannot be null",
                        'row_number': idx,
                        'raw_payload': df.loc[idx].to_dict()
                    })
    
    logger.info(f"Database constraint validation found {len(errors)} errors")
    return errors


@task(name="get_ingestion_run_status")
def get_ingestion_run_status(run_id: uuid.UUID) -> Dict[str, Any]:
    """Get the current status of an ingestion run."""
    logger = get_run_logger()
    
    db = SessionLocal()
    try:
        ingestion_run = db.query(IngestionRun).filter(IngestionRun.run_id == run_id).first()
        
        if not ingestion_run:
            raise ValueError(f"Ingestion run not found: {run_id}")
        
        status = {
            'run_id': str(ingestion_run.run_id),
            'status': ingestion_run.status,
            'started_at': ingestion_run.started_at,
            'ended_at': ingestion_run.ended_at,
            'files_processed': ingestion_run.files_processed,
            'rows_total': ingestion_run.rows_total,
            'rows_loaded': ingestion_run.rows_loaded,
            'rows_failed': ingestion_run.rows_failed,
            'error_rate': ingestion_run.error_rate,
            'success_rate': ingestion_run.success_rate,
            'duration_seconds': ingestion_run.duration_seconds,
            'throughput_rows_per_minute': ingestion_run.throughput_rows_per_minute,
            'error_message': ingestion_run.error_message
        }
        
        logger.info(f"Retrieved status for run {run_id}: {status['status']}")
        return status
        
    except Exception as e:
        logger.error(f"Error getting ingestion run status: {e}")
        raise
    finally:
        db.close()

