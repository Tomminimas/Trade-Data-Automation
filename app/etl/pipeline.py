"""Main ETL pipeline orchestration using Prefect."""

import argparse
import sys
from pathlib import Path
from typing import List, Optional

import pandas as pd
from prefect import flow, task
from prefect.logging import get_run_logger

from app.etl.ingest import combine_dataframes, read_files
from app.etl.load import (
    create_ingestion_run,
    load_trades_to_database,
    update_ingestion_run,
    validate_database_constraints,
)
from app.etl.transform import prepare_for_database, transform_dataframe
from app.etl.validate import create_validation_report, validate_dataframe


@flow(name="trade_data_etl_pipeline")
def trade_data_etl_pipeline(
    input_paths: List[str],
    export_dir: Optional[str] = None,
    batch_size: int = 1000,
    validate_only: bool = False
) -> dict:
    """Main ETL pipeline for processing trade data.
    
    Args:
        input_paths: List of file paths or glob patterns to process
        export_dir: Directory to export processed data (optional)
        batch_size: Batch size for database operations
        validate_only: If True, only validate data without loading to database
        
    Returns:
        Dictionary containing pipeline results
    """
    logger = get_run_logger()
    
    logger.info(f"Starting ETL pipeline with {len(input_paths)} input paths")
    logger.info(f"Export directory: {export_dir}")
    logger.info(f"Batch size: {batch_size}")
    logger.info(f"Validate only: {validate_only}")
    
    try:
        # Step 1: Ingest data
        logger.info("Step 1: Ingesting data files")
        dataframes = read_files(input_paths)
        combined_df = combine_dataframes(dataframes)
        
        logger.info(f"Ingested {len(combined_df)} rows from {len(dataframes)} files")
        
        # Step 2: Validate data
        logger.info("Step 2: Validating data")
        validated_df, validation_errors = validate_dataframe(combined_df)
        
        validation_report = create_validation_report(
            validation_errors, len(combined_df), len(validated_df)
        )
        
        logger.info(f"Validation complete: {len(validated_df)} valid rows, {len(validation_errors)} errors")
        
        # Step 3: Transform data
        logger.info("Step 3: Transforming data")
        transformed_df = transform_dataframe(validated_df)
        
        # Step 4: Prepare for database
        logger.info("Step 4: Preparing data for database")
        db_ready_df = prepare_for_database(transformed_df)
        
        # Step 5: Validate database constraints
        logger.info("Step 5: Validating database constraints")
        constraint_errors = validate_database_constraints(db_ready_df)
        
        # Combine all errors
        all_errors = validation_errors + constraint_errors
        
        # Step 6: Export data (if requested)
        if export_dir:
            logger.info("Step 6: Exporting processed data")
            export_path = export_processed_data(transformed_df, export_dir)
            logger.info(f"Exported data to: {export_path}")
        else:
            export_path = None
        
        # Step 7: Load to database (if not validate_only)
        if not validate_only and len(db_ready_df) > 0:
            logger.info("Step 7: Loading data to database")
            
            # Create ingestion run
            source_files = [Path(path).name for path in input_paths]
            run_id = create_ingestion_run(source_files, len(combined_df))
            
            # Load data
            successful_rows, failed_rows, load_errors = load_trades_to_database(
                db_ready_df, run_id, batch_size
            )
            
            # Update ingestion run
            final_status = 'completed' if failed_rows == 0 else 'completed_with_errors'
            update_ingestion_run(
                run_id, successful_rows, failed_rows + len(all_errors), 
                all_errors + load_errors, final_status
            )
            
            logger.info(f"Database load complete: {successful_rows} successful, {failed_rows} failed")
            
        else:
            run_id = None
            successful_rows = 0
            failed_rows = len(all_errors)
            load_errors = []
            logger.info("Skipping database load (validate_only mode)")
        
        # Create final report
        pipeline_results = {
            'run_id': str(run_id) if run_id else None,
            'input_files': len(input_paths),
            'total_rows_ingested': len(combined_df),
            'valid_rows': len(validated_df),
            'transformed_rows': len(transformed_df),
            'successful_rows': successful_rows,
            'failed_rows': failed_rows,
            'validation_errors': len(validation_errors),
            'constraint_errors': len(constraint_errors),
            'load_errors': len(load_errors),
            'export_path': export_path,
            'validation_report': validation_report,
            'all_errors': all_errors + load_errors
        }
        
        logger.info("ETL pipeline completed successfully")
        logger.info(f"Results: {pipeline_results}")
        
        return pipeline_results
        
    except Exception as e:
        logger.error(f"ETL pipeline failed: {e}")
        raise


@task(name="export_processed_data")
def export_processed_data(df: pd.DataFrame, export_dir: str) -> str:
    """Export processed data to CSV and Parquet formats.
    
    Args:
        df: DataFrame to export
        export_dir: Directory to export to
        
    Returns:
        Path to the exported file
    """
    logger = get_run_logger()
    
    export_path = Path(export_dir)
    export_path.mkdir(parents=True, exist_ok=True)
    
    # Generate filename with timestamp
    timestamp = pd.Timestamp.now().strftime("%Y%m%d_%H%M%S")
    base_filename = f"processed_trades_{timestamp}"
    
    # Export to CSV
    csv_path = export_path / f"{base_filename}.csv"
    df.to_csv(csv_path, index=False)
    logger.info(f"Exported CSV: {csv_path}")
    
    # Export to Parquet
    parquet_path = export_path / f"{base_filename}.parquet"
    df.to_parquet(parquet_path, index=False)
    logger.info(f"Exported Parquet: {parquet_path}")
    
    return str(csv_path)


@flow(name="validate_trade_data")
def validate_trade_data(input_paths: List[str]) -> dict:
    """Validation-only flow for trade data.
    
    Args:
        input_paths: List of file paths to validate
        
    Returns:
        Validation results
    """
    logger = get_run_logger()
    
    logger.info(f"Starting validation flow for {len(input_paths)} files")
    
    try:
        # Ingest and validate data
        dataframes = read_files(input_paths)
        combined_df = combine_dataframes(dataframes)
        
        validated_df, validation_errors = validate_dataframe(combined_df)
        
        validation_report = create_validation_report(
            validation_errors, len(combined_df), len(validated_df)
        )
        
        results = {
            'total_files': len(input_paths),
            'total_rows': len(combined_df),
            'valid_rows': len(validated_df),
            'error_count': len(validation_errors),
            'validation_report': validation_report,
            'errors': validation_errors
        }
        
        logger.info(f"Validation complete: {results}")
        return results
        
    except Exception as e:
        logger.error(f"Validation failed: {e}")
        raise


@flow(name="bulk_upload_trades")
def bulk_upload_trades(trades_data: List[dict]) -> dict:
    """Flow for bulk uploading trades via API.
    
    Args:
        trades_data: List of trade dictionaries
        
    Returns:
        Upload results
    """
    logger = get_run_logger()
    
    logger.info(f"Starting bulk upload of {len(trades_data)} trades")
    
    try:
        # Convert to DataFrame
        df = pd.DataFrame(trades_data)
        
        # Validate data
        validated_df, validation_errors = validate_dataframe(df)
        
        # Transform data
        transformed_df = transform_dataframe(validated_df)
        
        # Prepare for database
        db_ready_df = prepare_for_database(transformed_df)
        
        # Create ingestion run
        run_id = create_ingestion_run(['api_upload'], len(trades_data))
        
        # Load to database
        successful_rows, failed_rows, load_errors = load_trades_to_database(
            db_ready_df, run_id
        )
        
        # Update ingestion run
        final_status = 'completed' if failed_rows == 0 else 'completed_with_errors'
        update_ingestion_run(
            run_id, successful_rows, failed_rows + len(validation_errors),
            validation_errors + load_errors, final_status
        )
        
        results = {
            'run_id': str(run_id),
            'total_trades': len(trades_data),
            'successful_trades': successful_rows,
            'failed_trades': failed_rows,
            'error_rate': (failed_rows / len(trades_data) * 100) if trades_data else 0,
            'errors': validation_errors + load_errors
        }
        
        logger.info(f"Bulk upload complete: {results}")
        return results
        
    except Exception as e:
        logger.error(f"Bulk upload failed: {e}")
        raise


def main():
    """Command-line interface for the ETL pipeline."""
    parser = argparse.ArgumentParser(description="Trade Data ETL Pipeline")
    parser.add_argument(
        "--input",
        nargs="+",
        required=True,
        help="Input file paths or glob patterns"
    )
    parser.add_argument(
        "--export",
        help="Export directory for processed data"
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=1000,
        help="Batch size for database operations"
    )
    parser.add_argument(
        "--validate-only",
        action="store_true",
        help="Only validate data, don't load to database"
    )
    parser.add_argument(
        "--flow-name",
        default="trade_data_etl_pipeline",
        help="Prefect flow name"
    )
    
    args = parser.parse_args()
    
    try:
        if args.validate_only:
            # Run validation flow
            result = validate_trade_data(args.input)
        else:
            # Run full ETL pipeline
            result = trade_data_etl_pipeline(
                input_paths=args.input,
                export_dir=args.export,
                batch_size=args.batch_size,
                validate_only=args.validate_only
            )
        
        print(f"Pipeline completed successfully!")
        print(f"Results: {result}")
        
    except Exception as e:
        print(f"Pipeline failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()

