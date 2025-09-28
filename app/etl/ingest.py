"""Data ingestion module for reading CSV and Excel files."""

import glob
import os
from pathlib import Path
from typing import List, Union

import pandas as pd
from prefect import task
from prefect.logging import get_run_logger

from app.config import settings


@task(name="read_file", retries=2, retry_delay_seconds=5)
def read_file(file_path: Union[str, Path]) -> pd.DataFrame:
    """Read a single file (CSV or Excel) into a DataFrame.
    
    Args:
        file_path: Path to the file to read
        
    Returns:
        DataFrame containing the file data
        
    Raises:
        ValueError: If file format is not supported
        FileNotFoundError: If file does not exist
    """
    logger = get_run_logger()
    file_path = Path(file_path)
    
    if not file_path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")
    
    logger.info(f"Reading file: {file_path}")
    
    try:
        if file_path.suffix.lower() == '.csv':
            # Try different encodings for CSV files
            for encoding in ['utf-8', 'latin-1', 'cp1252']:
                try:
                    df = pd.read_csv(file_path, encoding=encoding)
                    logger.info(f"Successfully read CSV with encoding: {encoding}")
                    break
                except UnicodeDecodeError:
                    continue
            else:
                raise ValueError(f"Could not decode CSV file with any supported encoding: {file_path}")
                
        elif file_path.suffix.lower() in ['.xlsx', '.xls']:
            df = pd.read_excel(file_path, engine='openpyxl')
            logger.info(f"Successfully read Excel file: {file_path}")
            
        else:
            raise ValueError(f"Unsupported file format: {file_path.suffix}")
        
        # Add source file information
        df['source_file'] = file_path.name
        
        logger.info(f"Read {len(df)} rows from {file_path}")
        return df
        
    except Exception as e:
        logger.error(f"Error reading file {file_path}: {str(e)}")
        raise


@task(name="read_files", retries=2, retry_delay_seconds=5)
def read_files(file_pattern: Union[str, List[str]]) -> List[pd.DataFrame]:
    """Read multiple files matching a pattern into a list of DataFrames.
    
    Args:
        file_pattern: Glob pattern or list of file paths
        
    Returns:
        List of DataFrames, one for each file
        
    Raises:
        ValueError: If no files match the pattern
    """
    logger = get_run_logger()
    
    if isinstance(file_pattern, str):
        # Handle glob patterns
        if '*' in file_pattern or '?' in file_pattern:
            file_paths = glob.glob(file_pattern)
        else:
            file_paths = [file_pattern]
    else:
        file_paths = file_pattern
    
    if not file_paths:
        raise ValueError(f"No files found matching pattern: {file_pattern}")
    
    logger.info(f"Found {len(file_paths)} files to process")
    
    dataframes = []
    for file_path in file_paths:
        try:
            df = read_file(file_path)
            dataframes.append(df)
        except Exception as e:
            logger.error(f"Failed to read file {file_path}: {str(e)}")
            # Continue processing other files
            continue
    
    if not dataframes:
        raise ValueError("No files could be successfully read")
    
    logger.info(f"Successfully read {len(dataframes)} files")
    return dataframes


@task(name="combine_dataframes")
def combine_dataframes(dataframes: List[pd.DataFrame]) -> pd.DataFrame:
    """Combine multiple DataFrames into a single DataFrame.
    
    Args:
        dataframes: List of DataFrames to combine
        
    Returns:
        Combined DataFrame
        
    Raises:
        ValueError: If DataFrames have incompatible schemas
    """
    logger = get_run_logger()
    
    if not dataframes:
        raise ValueError("No DataFrames to combine")
    
    if len(dataframes) == 1:
        return dataframes[0]
    
    logger.info(f"Combining {len(dataframes)} DataFrames")
    
    try:
        # Check if all DataFrames have the same columns
        first_columns = set(dataframes[0].columns)
        for i, df in enumerate(dataframes[1:], 1):
            if set(df.columns) != first_columns:
                logger.warning(f"DataFrame {i} has different columns: {set(df.columns)}")
                logger.warning(f"Expected columns: {first_columns}")
        
        # Combine DataFrames
        combined_df = pd.concat(dataframes, ignore_index=True)
        
        logger.info(f"Combined DataFrame has {len(combined_df)} rows and {len(combined_df.columns)} columns")
        return combined_df
        
    except Exception as e:
        logger.error(f"Error combining DataFrames: {str(e)}")
        raise


@task(name="detect_file_encoding")
def detect_file_encoding(file_path: Union[str, Path]) -> str:
    """Detect the encoding of a text file.
    
    Args:
        file_path: Path to the file
        
    Returns:
        Detected encoding
    """
    import chardet
    
    logger = get_run_logger()
    file_path = Path(file_path)
    
    with open(file_path, 'rb') as f:
        raw_data = f.read(10000)  # Read first 10KB
        result = chardet.detect(raw_data)
        encoding = result['encoding']
        confidence = result['confidence']
        
        logger.info(f"Detected encoding: {encoding} (confidence: {confidence:.2f})")
        return encoding


@task(name="validate_file_structure")
def validate_file_structure(df: pd.DataFrame, required_columns: List[str]) -> pd.DataFrame:
    """Validate that the DataFrame has the required structure.
    
    Args:
        df: DataFrame to validate
        required_columns: List of required column names
        
    Returns:
        Validated DataFrame
        
    Raises:
        ValueError: If required columns are missing
    """
    logger = get_run_logger()
    
    missing_columns = set(required_columns) - set(df.columns)
    if missing_columns:
        raise ValueError(f"Missing required columns: {missing_columns}")
    
    extra_columns = set(df.columns) - set(required_columns)
    if extra_columns:
        logger.warning(f"Extra columns found (will be ignored): {extra_columns}")
    
    # Select only required columns
    df_validated = df[required_columns].copy()
    
    logger.info(f"File structure validated. Shape: {df_validated.shape}")
    return df_validated


@task(name="get_file_metadata")
def get_file_metadata(file_path: Union[str, Path]) -> dict:
    """Get metadata about a file.
    
    Args:
        file_path: Path to the file
        
    Returns:
        Dictionary containing file metadata
    """
    logger = get_run_logger()
    file_path = Path(file_path)
    
    if not file_path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")
    
    stat = file_path.stat()
    
    metadata = {
        'file_name': file_path.name,
        'file_path': str(file_path.absolute()),
        'file_size_bytes': stat.st_size,
        'file_size_mb': round(stat.st_size / (1024 * 1024), 2),
        'created_at': pd.Timestamp.fromtimestamp(stat.st_ctime),
        'modified_at': pd.Timestamp.fromtimestamp(stat.st_mtime),
        'extension': file_path.suffix.lower()
    }
    
    logger.info(f"File metadata: {metadata}")
    return metadata

