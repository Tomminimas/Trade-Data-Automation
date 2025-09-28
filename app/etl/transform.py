"""Data transformation module for cleaning and normalizing trade data."""

from decimal import Decimal
from typing import Any, Dict, List, Optional

import pandas as pd
from prefect import task
from prefect.logging import get_run_logger

from app.schemas import TradeCreate


@task(name="transform_dataframe")
def transform_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """Transform and clean the DataFrame.
    
    Args:
        df: Raw DataFrame to transform
        
    Returns:
        Transformed DataFrame
    """
    logger = get_run_logger()
    
    logger.info(f"Starting transformation of {len(df)} rows")
    
    # Create a copy to avoid modifying the original
    transformed_df = df.copy()
    
    # Apply transformations
    transformed_df = _normalize_strings(transformed_df)
    transformed_df = _convert_data_types(transformed_df)
    transformed_df = _clean_numeric_fields(transformed_df)
    transformed_df = _standardize_datetime(transformed_df)
    transformed_df = _add_derived_fields(transformed_df)
    
    logger.info(f"Transformation complete. Final shape: {transformed_df.shape}")
    return transformed_df


def _normalize_strings(df: pd.DataFrame) -> pd.DataFrame:
    """Normalize string fields."""
    logger = get_run_logger()
    
    string_columns = ['symbol', 'side', 'broker', 'trader', 'source_file']
    
    for col in string_columns:
        if col in df.columns:
            # Convert to string and strip whitespace
            df[col] = df[col].astype(str).str.strip()
            
            # Handle specific normalizations
            if col == 'symbol':
                # Convert to uppercase
                df[col] = df[col].str.upper()
            elif col == 'side':
                # Normalize to uppercase
                df[col] = df[col].str.upper()
            elif col in ['broker', 'trader']:
                # Title case for names
                df[col] = df[col].str.title()
    
    logger.info("String normalization complete")
    return df


def _convert_data_types(df: pd.DataFrame) -> pd.DataFrame:
    """Convert data types to appropriate formats."""
    logger = get_run_logger()
    
    # Convert execution_ts to datetime
    if 'execution_ts' in df.columns:
        df['execution_ts'] = pd.to_datetime(df['execution_ts'], errors='coerce')
        logger.info("Converted execution_ts to datetime")
    
    # Convert numeric fields
    numeric_columns = ['quantity', 'price']
    for col in numeric_columns:
        if col in df.columns:
            # Convert to Decimal for precision
            df[col] = df[col].apply(lambda x: _safe_decimal_conversion(x))
            logger.info(f"Converted {col} to Decimal")
    
    return df


def _safe_decimal_conversion(value: Any) -> Optional[Decimal]:
    """Safely convert a value to Decimal."""
    if pd.isna(value) or value is None:
        return None
    
    try:
        # Handle string representations
        if isinstance(value, str):
            # Remove common currency symbols and formatting
            cleaned = value.replace('$', '').replace(',', '').replace(' ', '')
            return Decimal(cleaned)
        elif isinstance(value, (int, float)):
            return Decimal(str(value))
        else:
            return Decimal(str(value))
    except (ValueError, TypeError, Decimal.InvalidOperation):
        logger = get_run_logger()
        logger.warning(f"Could not convert {value} to Decimal")
        return None


def _clean_numeric_fields(df: pd.DataFrame) -> pd.DataFrame:
    """Clean and validate numeric fields."""
    logger = get_run_logger()
    
    # Remove rows with invalid numeric values
    numeric_columns = ['quantity', 'price']
    for col in numeric_columns:
        if col in df.columns:
            # Count invalid values before cleaning
            invalid_before = df[col].isnull().sum()
            
            # Remove rows where numeric conversion failed
            df = df[df[col].notnull()]
            
            invalid_after = df[col].isnull().sum()
            removed = invalid_before - invalid_after
            if removed > 0:
                logger.info(f"Removed {removed} rows with invalid {col} values")
    
    return df


def _standardize_datetime(df: pd.DataFrame) -> pd.DataFrame:
    """Standardize datetime formatting."""
    logger = get_run_logger()
    
    if 'execution_ts' in df.columns:
        # Ensure timezone awareness
        if df['execution_ts'].dt.tz is None:
            # Assume UTC if no timezone
            df['execution_ts'] = df['execution_ts'].dt.tz_localize('UTC')
            logger.info("Added UTC timezone to execution_ts")
        else:
            # Convert to UTC
            df['execution_ts'] = df['execution_ts'].dt.tz_convert('UTC')
            logger.info("Converted execution_ts to UTC")
    
    return df


def _add_derived_fields(df: pd.DataFrame) -> pd.DataFrame:
    """Add derived fields for analysis."""
    logger = get_run_logger()
    
    # Calculate trade value
    if 'quantity' in df.columns and 'price' in df.columns:
        df['trade_value'] = df['quantity'] * df['price']
        logger.info("Added trade_value field")
    
    # Add date fields for partitioning
    if 'execution_ts' in df.columns:
        df['execution_date'] = df['execution_ts'].dt.date
        df['execution_hour'] = df['execution_ts'].dt.hour
        df['execution_day_of_week'] = df['execution_ts'].dt.day_name()
        logger.info("Added date partition fields")
    
    # Add trade size category
    if 'quantity' in df.columns:
        df['trade_size_category'] = pd.cut(
            df['quantity'],
            bins=[0, 100, 1000, 10000, float('inf')],
            labels=['Small', 'Medium', 'Large', 'Block'],
            include_lowest=True
        )
        logger.info("Added trade_size_category field")
    
    return df


@task(name="validate_transformed_data")
def validate_transformed_data(df: pd.DataFrame) -> List[Dict[str, Any]]:
    """Validate the transformed data."""
    logger = get_run_logger()
    
    errors = []
    
    # Check for null values in required fields
    required_fields = ['execution_ts', 'symbol', 'side', 'quantity', 'price', 'broker', 'trader']
    for field in required_fields:
        if field in df.columns:
            null_count = df[field].isnull().sum()
            if null_count > 0:
                errors.append({
                    'error_type': 'transformation',
                    'column': field,
                    'message': f"Found {null_count} null values after transformation",
                    'row_number': None
                })
    
    # Check data types
    if 'execution_ts' in df.columns:
        if not pd.api.types.is_datetime64_any_dtype(df['execution_ts']):
            errors.append({
                'error_type': 'transformation',
                'column': 'execution_ts',
                'message': "execution_ts is not datetime type after transformation",
                'row_number': None
            })
    
    # Check for negative values
    numeric_fields = ['quantity', 'price']
    for field in numeric_fields:
        if field in df.columns:
            negative_count = (df[field] <= 0).sum()
            if negative_count > 0:
                errors.append({
                    'error_type': 'transformation',
                    'column': field,
                    'message': f"Found {negative_count} non-positive values in {field}",
                    'row_number': None
                })
    
    logger.info(f"Transformation validation found {len(errors)} errors")
    return errors


@task(name="create_transformation_report")
def create_transformation_report(
    original_df: pd.DataFrame,
    transformed_df: pd.DataFrame,
    errors: List[Dict[str, Any]]
) -> Dict[str, Any]:
    """Create a transformation report."""
    logger = get_run_logger()
    
    report = {
        'original_shape': original_df.shape,
        'transformed_shape': transformed_df.shape,
        'rows_removed': len(original_df) - len(transformed_df),
        'columns_added': list(set(transformed_df.columns) - set(original_df.columns)),
        'columns_removed': list(set(original_df.columns) - set(transformed_df.columns)),
        'transformation_errors': len(errors),
        'data_quality_metrics': {
            'null_values': transformed_df.isnull().sum().to_dict(),
            'duplicate_rows': transformed_df.duplicated().sum(),
            'memory_usage_mb': round(transformed_df.memory_usage(deep=True).sum() / 1024 / 1024, 2)
        }
    }
    
    logger.info(f"Created transformation report: {report}")
    return report


@task(name="prepare_for_database")
def prepare_for_database(df: pd.DataFrame) -> pd.DataFrame:
    """Prepare DataFrame for database insertion."""
    logger = get_run_logger()
    
    # Create a copy
    db_df = df.copy()
    
    # Select only the columns that match the database schema
    db_columns = [
        'execution_ts', 'symbol', 'side', 'quantity', 
        'price', 'broker', 'trader', 'source_file'
    ]
    
    # Keep only existing columns
    available_columns = [col for col in db_columns if col in db_df.columns]
    db_df = db_df[available_columns]
    
    # Ensure proper data types for database
    if 'execution_ts' in db_df.columns:
        # Ensure timezone-aware datetime
        if db_df['execution_ts'].dt.tz is None:
            db_df['execution_ts'] = db_df['execution_ts'].dt.tz_localize('UTC')
    
    # Convert Decimal to float for database storage
    numeric_columns = ['quantity', 'price']
    for col in numeric_columns:
        if col in db_df.columns:
            db_df[col] = db_df[col].astype(float)
    
    logger.info(f"Prepared {len(db_df)} rows for database insertion")
    return db_df

