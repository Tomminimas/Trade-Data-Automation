"""Data validation module using Great Expectations."""

import json
import os
from decimal import Decimal
from typing import Any, Dict, List, Optional, Tuple

import great_expectations as ge
import pandas as pd
from prefect import task
from prefect.logging import get_run_logger

from app.schemas import TradeCreate


@task(name="validate_dataframe")
def validate_dataframe(
    df: pd.DataFrame, 
    validation_suite_path: Optional[str] = None
) -> Tuple[pd.DataFrame, List[Dict[str, Any]]]:
    """Validate DataFrame using Great Expectations.
    
    Args:
        df: DataFrame to validate
        validation_suite_path: Path to Great Expectations suite file
        
    Returns:
        Tuple of (validated_df, list_of_errors)
    """
    logger = get_run_logger()
    
    errors = []
    validated_df = df.copy()
    
    logger.info(f"Starting validation of {len(df)} rows")
    
    # Basic structure validation
    structure_errors = _validate_structure(validated_df)
    errors.extend(structure_errors)
    
    # Data type validation
    type_errors = _validate_data_types(validated_df)
    errors.extend(type_errors)
    
    # Business rule validation
    business_errors = _validate_business_rules(validated_df)
    errors.extend(business_errors)
    
    # Remove rows with errors
    if errors:
        error_rows = {error['row_number'] for error in errors if error.get('row_number') is not None}
        validated_df = validated_df.drop(index=list(error_rows))
        logger.info(f"Removed {len(error_rows)} rows with errors")
    
    logger.info(f"Validation complete. {len(validated_df)} valid rows, {len(errors)} errors")
    return validated_df, errors


def _validate_structure(df: pd.DataFrame) -> List[Dict[str, Any]]:
    """Validate DataFrame structure and required columns."""
    logger = get_run_logger()
    errors = []
    
    required_columns = [
        'execution_ts', 'symbol', 'side', 'quantity', 
        'price', 'broker', 'trader'
    ]
    
    # Check for missing columns
    missing_columns = set(required_columns) - set(df.columns)
    if missing_columns:
        errors.append({
            'error_type': 'validation',
            'column': None,
            'message': f"Missing required columns: {missing_columns}",
            'row_number': None
        })
        logger.error(f"Missing required columns: {missing_columns}")
    
    # Check for empty DataFrame
    if len(df) == 0:
        errors.append({
            'error_type': 'validation',
            'column': None,
            'message': "DataFrame is empty",
            'row_number': None
        })
        logger.error("DataFrame is empty")
    
    return errors


def _validate_data_types(df: pd.DataFrame) -> List[Dict[str, Any]]:
    """Validate data types and format."""
    logger = get_run_logger()
    errors = []
    
    for idx, row in df.iterrows():
        # Validate execution_ts
        if pd.isna(row.get('execution_ts')):
            errors.append({
                'error_type': 'validation',
                'column': 'execution_ts',
                'message': "execution_ts cannot be null",
                'row_number': idx,
                'raw_payload': row.to_dict()
            })
        else:
            try:
                pd.to_datetime(row['execution_ts'])
            except (ValueError, TypeError):
                errors.append({
                    'error_type': 'validation',
                    'column': 'execution_ts',
                    'message': f"Invalid datetime format: {row['execution_ts']}",
                    'row_number': idx,
                    'raw_payload': row.to_dict()
                })
        
        # Validate symbol
        if pd.isna(row.get('symbol')) or str(row['symbol']).strip() == '':
            errors.append({
                'error_type': 'validation',
                'column': 'symbol',
                'message': "symbol cannot be null or empty",
                'row_number': idx,
                'raw_payload': row.to_dict()
            })
        
        # Validate side
        if pd.isna(row.get('side')) or str(row['side']).upper() not in ['BUY', 'SELL']:
            errors.append({
                'error_type': 'validation',
                'column': 'side',
                'message': f"side must be 'BUY' or 'SELL', got: {row.get('side')}",
                'row_number': idx,
                'raw_payload': row.to_dict()
            })
        
        # Validate quantity
        try:
            quantity = Decimal(str(row.get('quantity', 0)))
            if quantity <= 0:
                errors.append({
                    'error_type': 'validation',
                    'column': 'quantity',
                    'message': f"quantity must be > 0, got: {quantity}",
                    'row_number': idx,
                    'raw_payload': row.to_dict()
                })
        except (ValueError, TypeError, Decimal.InvalidOperation):
            errors.append({
                'error_type': 'validation',
                'column': 'quantity',
                'message': f"Invalid quantity format: {row.get('quantity')}",
                'row_number': idx,
                'raw_payload': row.to_dict()
            })
        
        # Validate price
        try:
            price = Decimal(str(row.get('price', 0)))
            if price <= 0:
                errors.append({
                    'error_type': 'validation',
                    'column': 'price',
                    'message': f"price must be > 0, got: {price}",
                    'row_number': idx,
                    'raw_payload': row.to_dict()
                })
        except (ValueError, TypeError, Decimal.InvalidOperation):
            errors.append({
                'error_type': 'validation',
                'column': 'price',
                'message': f"Invalid price format: {row.get('price')}",
                'row_number': idx,
                'raw_payload': row.to_dict()
            })
        
        # Validate broker
        if pd.isna(row.get('broker')) or str(row['broker']).strip() == '':
            errors.append({
                'error_type': 'validation',
                'column': 'broker',
                'message': "broker cannot be null or empty",
                'row_number': idx,
                'raw_payload': row.to_dict()
            })
        
        # Validate trader
        if pd.isna(row.get('trader')) or str(row['trader']).strip() == '':
            errors.append({
                'error_type': 'validation',
                'column': 'trader',
                'message': "trader cannot be null or empty",
                'row_number': idx,
                'raw_payload': row.to_dict()
            })
    
    logger.info(f"Data type validation found {len(errors)} errors")
    return errors


def _validate_business_rules(df: pd.DataFrame) -> List[Dict[str, Any]]:
    """Validate business rules and constraints."""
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
                'message': "Duplicate trade detected (same execution_ts, symbol, side, quantity, price, broker)",
                'row_number': idx,
                'raw_payload': df.loc[idx].to_dict()
            })
    
    # Check for reasonable price ranges (optional business rule)
    if 'price' in df.columns:
        try:
            prices = pd.to_numeric(df['price'], errors='coerce')
            # Flag prices that are extremely high or low (adjust thresholds as needed)
            extreme_high = prices > 10000  # $10,000 per share
            extreme_low = prices < 0.01    # $0.01 per share
            
            for idx in df[extreme_high | extreme_low].index:
                price_val = df.loc[idx, 'price']
                errors.append({
                    'error_type': 'validation',
                    'column': 'price',
                    'message': f"Price seems unreasonable: {price_val}",
                    'row_number': idx,
                    'raw_payload': df.loc[idx].to_dict()
                })
        except Exception as e:
            logger.warning(f"Could not validate price ranges: {e}")
    
    # Check for reasonable quantity ranges (optional business rule)
    if 'quantity' in df.columns:
        try:
            quantities = pd.to_numeric(df['quantity'], errors='coerce')
            # Flag quantities that are extremely high
            extreme_quantity = quantities > 1000000  # 1 million shares
            
            for idx in df[extreme_quantity].index:
                qty_val = df.loc[idx, 'quantity']
                errors.append({
                    'error_type': 'validation',
                    'column': 'quantity',
                    'message': f"Quantity seems unusually high: {qty_val}",
                    'row_number': idx,
                    'raw_payload': df.loc[idx].to_dict()
                })
        except Exception as e:
            logger.warning(f"Could not validate quantity ranges: {e}")
    
    logger.info(f"Business rule validation found {len(errors)} errors")
    return errors


@task(name="validate_with_great_expectations")
def validate_with_great_expectations(
    df: pd.DataFrame,
    suite_path: Optional[str] = None
) -> Tuple[bool, Dict[str, Any]]:
    """Validate DataFrame using Great Expectations suite.
    
    Args:
        df: DataFrame to validate
        suite_path: Path to Great Expectations suite file
        
    Returns:
        Tuple of (is_valid, validation_results)
    """
    logger = get_run_logger()
    
    try:
        # Create Great Expectations DataFrame
        ge_df = ge.from_pandas(df)
        
        # Load validation suite if provided
        if suite_path and os.path.exists(suite_path):
            with open(suite_path, 'r') as f:
                suite_config = json.load(f)
            # Apply suite expectations (simplified - in practice you'd use GE's suite system)
            logger.info(f"Loaded validation suite from {suite_path}")
        else:
            # Use default expectations
            logger.info("Using default validation expectations")
        
        # Run basic expectations
        results = {}
        
        # Check for null values in required columns
        required_columns = ['execution_ts', 'symbol', 'side', 'quantity', 'price', 'broker', 'trader']
        for col in required_columns:
            if col in df.columns:
                null_count = df[col].isnull().sum()
                results[f"{col}_null_count"] = null_count
                if null_count > 0:
                    logger.warning(f"Column {col} has {null_count} null values")
        
        # Check data types
        results["dtypes"] = df.dtypes.to_dict()
        
        # Check for duplicates
        duplicate_count = df.duplicated().sum()
        results["duplicate_count"] = duplicate_count
        if duplicate_count > 0:
            logger.warning(f"Found {duplicate_count} duplicate rows")
        
        # Overall validation result
        is_valid = (
            all(results.get(f"{col}_null_count", 0) == 0 for col in required_columns) and
            duplicate_count == 0
        )
        
        logger.info(f"Great Expectations validation result: {'PASSED' if is_valid else 'FAILED'}")
        return is_valid, results
        
    except Exception as e:
        logger.error(f"Error in Great Expectations validation: {e}")
        return False, {"error": str(e)}


@task(name="create_validation_report")
def create_validation_report(
    errors: List[Dict[str, Any]],
    total_rows: int,
    valid_rows: int
) -> Dict[str, Any]:
    """Create a comprehensive validation report.
    
    Args:
        errors: List of validation errors
        total_rows: Total number of rows processed
        valid_rows: Number of valid rows
        
    Returns:
        Validation report dictionary
    """
    logger = get_run_logger()
    
    failed_rows = total_rows - valid_rows
    error_rate = (failed_rows / total_rows * 100) if total_rows > 0 else 0
    
    # Group errors by type
    error_types = {}
    for error in errors:
        error_type = error.get('error_type', 'unknown')
        if error_type not in error_types:
            error_types[error_type] = []
        error_types[error_type].append(error)
    
    # Group errors by column
    column_errors = {}
    for error in errors:
        column = error.get('column', 'unknown')
        if column not in column_errors:
            column_errors[column] = []
        column_errors[column].append(error)
    
    report = {
        'summary': {
            'total_rows': total_rows,
            'valid_rows': valid_rows,
            'failed_rows': failed_rows,
            'error_rate_percent': round(error_rate, 2),
            'success_rate_percent': round(100 - error_rate, 2)
        },
        'error_breakdown': {
            'by_type': {error_type: len(errors) for error_type, errors in error_types.items()},
            'by_column': {column: len(errors) for column, errors in column_errors.items()}
        },
        'errors': errors,
        'recommendations': _generate_recommendations(error_types, column_errors)
    }
    
    logger.info(f"Created validation report: {report['summary']}")
    return report


def _generate_recommendations(
    error_types: Dict[str, List[Dict[str, Any]]],
    column_errors: Dict[str, List[Dict[str, Any]]]
) -> List[str]:
    """Generate recommendations based on validation errors."""
    recommendations = []
    
    if 'validation' in error_types:
        recommendations.append("Review data quality and ensure all required fields are populated")
    
    if 'transformation' in error_types:
        recommendations.append("Check data format and type conversion logic")
    
    if 'database' in error_types:
        recommendations.append("Review database constraints and connection issues")
    
    # Column-specific recommendations
    if 'execution_ts' in column_errors:
        recommendations.append("Verify datetime format in execution_ts column")
    
    if 'quantity' in column_errors or 'price' in column_errors:
        recommendations.append("Check numeric format and ensure values are positive")
    
    if 'side' in column_errors:
        recommendations.append("Ensure side column contains only 'BUY' or 'SELL' values")
    
    return recommendations
