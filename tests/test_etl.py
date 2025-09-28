"""Tests for ETL pipeline components."""

import pandas as pd
import pytest
from unittest.mock import Mock, patch

from app.etl.ingest import read_file, read_files, combine_dataframes, validate_file_structure
from app.etl.validate import validate_dataframe, _validate_structure, _validate_data_types
from app.etl.transform import transform_dataframe, _normalize_strings, _convert_data_types
from app.etl.load import create_ingestion_run, load_trades_to_database, validate_database_constraints


class TestDataIngestion:
    """Test data ingestion functions."""
    
    def test_read_csv_file(self, temp_csv_file):
        """Test reading a CSV file."""
        df = read_file(temp_csv_file)
        
        assert isinstance(df, pd.DataFrame)
        assert len(df) == 3
        assert 'execution_ts' in df.columns
        assert 'symbol' in df.columns
        assert 'source_file' in df.columns
    
    def test_read_excel_file(self, temp_excel_file):
        """Test reading an Excel file."""
        df = read_file(temp_excel_file)
        
        assert isinstance(df, pd.DataFrame)
        assert len(df) == 2
        assert 'execution_ts' in df.columns
        assert 'symbol' in df.columns
    
    def test_read_nonexistent_file(self):
        """Test reading a non-existent file."""
        with pytest.raises(FileNotFoundError):
            read_file("nonexistent_file.csv")
    
    def test_read_files_with_glob_pattern(self, temp_csv_file):
        """Test reading files with glob pattern."""
        import os
        import tempfile
        
        # Create multiple CSV files
        temp_dir = tempfile.mkdtemp()
        file1 = os.path.join(temp_dir, "trades1.csv")
        file2 = os.path.join(temp_dir, "trades2.csv")
        
        # Copy content to both files
        with open(temp_csv_file, 'r') as src:
            content = src.read()
        
        with open(file1, 'w') as f:
            f.write(content)
        
        with open(file2, 'w') as f:
            f.write(content)
        
        try:
            dataframes = read_files(os.path.join(temp_dir, "*.csv"))
            assert len(dataframes) == 2
            assert all(isinstance(df, pd.DataFrame) for df in dataframes)
        finally:
            # Cleanup
            import shutil
            shutil.rmtree(temp_dir)
    
    def test_combine_dataframes(self):
        """Test combining multiple DataFrames."""
        df1 = pd.DataFrame({'A': [1, 2], 'B': [3, 4]})
        df2 = pd.DataFrame({'A': [5, 6], 'B': [7, 8]})
        
        combined = combine_dataframes([df1, df2])
        
        assert isinstance(combined, pd.DataFrame)
        assert len(combined) == 4
        assert list(combined['A']) == [1, 2, 5, 6]
    
    def test_combine_single_dataframe(self):
        """Test combining a single DataFrame."""
        df = pd.DataFrame({'A': [1, 2], 'B': [3, 4]})
        
        combined = combine_dataframes([df])
        
        assert combined is df  # Should return the same DataFrame
    
    def test_validate_file_structure_success(self):
        """Test successful file structure validation."""
        df = pd.DataFrame({
            'execution_ts': ['2024-01-15T10:30:00Z'],
            'symbol': ['AAPL'],
            'side': ['BUY'],
            'quantity': [100],
            'price': [150.25],
            'broker': ['IBKR'],
            'trader': ['john.doe']
        })
        
        required_columns = ['execution_ts', 'symbol', 'side', 'quantity', 'price', 'broker', 'trader']
        validated_df = validate_file_structure(df, required_columns)
        
        assert isinstance(validated_df, pd.DataFrame)
        assert len(validated_df.columns) == len(required_columns)
    
    def test_validate_file_structure_missing_columns(self):
        """Test file structure validation with missing columns."""
        df = pd.DataFrame({
            'execution_ts': ['2024-01-15T10:30:00Z'],
            'symbol': ['AAPL']
            # Missing required columns
        })
        
        required_columns = ['execution_ts', 'symbol', 'side', 'quantity', 'price', 'broker', 'trader']
        
        with pytest.raises(ValueError, match="Missing required columns"):
            validate_file_structure(df, required_columns)


class TestDataValidation:
    """Test data validation functions."""
    
    def test_validate_dataframe_success(self):
        """Test successful DataFrame validation."""
        df = pd.DataFrame({
            'execution_ts': ['2024-01-15T10:30:00Z', '2024-01-15T11:00:00Z'],
            'symbol': ['AAPL', 'MSFT'],
            'side': ['BUY', 'SELL'],
            'quantity': [100, 50],
            'price': [150.25, 380.50],
            'broker': ['IBKR', 'SCHWAB'],
            'trader': ['john.doe', 'jane.smith']
        })
        
        validated_df, errors = validate_dataframe(df)
        
        assert isinstance(validated_df, pd.DataFrame)
        assert len(validated_df) == 2
        assert len(errors) == 0
    
    def test_validate_dataframe_with_errors(self):
        """Test DataFrame validation with errors."""
        df = pd.DataFrame({
            'execution_ts': ['invalid-date', '2024-01-15T11:00:00Z'],
            'symbol': ['', 'MSFT'],
            'side': ['HOLD', 'SELL'],  # Invalid side
            'quantity': [-100, 50],  # Invalid quantity
            'price': [0, 380.50],  # Invalid price
            'broker': ['', 'SCHWAB'],
            'trader': ['', 'jane.smith']
        })
        
        validated_df, errors = validate_dataframe(df)
        
        assert isinstance(validated_df, pd.DataFrame)
        assert len(errors) > 0
        assert all(error['error_type'] == 'validation' for error in errors)
    
    def test_validate_structure_success(self):
        """Test structure validation success."""
        df = pd.DataFrame({
            'execution_ts': ['2024-01-15T10:30:00Z'],
            'symbol': ['AAPL'],
            'side': ['BUY'],
            'quantity': [100],
            'price': [150.25],
            'broker': ['IBKR'],
            'trader': ['john.doe']
        })
        
        errors = _validate_structure(df)
        assert len(errors) == 0
    
    def test_validate_structure_missing_columns(self):
        """Test structure validation with missing columns."""
        df = pd.DataFrame({
            'execution_ts': ['2024-01-15T10:30:00Z'],
            'symbol': ['AAPL']
            # Missing required columns
        })
        
        errors = _validate_structure(df)
        assert len(errors) > 0
        assert any('Missing required columns' in error['message'] for error in errors)
    
    def test_validate_structure_empty_dataframe(self):
        """Test structure validation with empty DataFrame."""
        df = pd.DataFrame()
        
        errors = _validate_structure(df)
        assert len(errors) > 0
        assert any('DataFrame is empty' in error['message'] for error in errors)
    
    def test_validate_data_types_success(self):
        """Test data type validation success."""
        df = pd.DataFrame({
            'execution_ts': ['2024-01-15T10:30:00Z'],
            'symbol': ['AAPL'],
            'side': ['BUY'],
            'quantity': [100],
            'price': [150.25],
            'broker': ['IBKR'],
            'trader': ['john.doe']
        })
        
        errors = _validate_data_types(df)
        assert len(errors) == 0
    
    def test_validate_data_types_with_errors(self):
        """Test data type validation with errors."""
        df = pd.DataFrame({
            'execution_ts': ['invalid-date'],
            'symbol': [''],
            'side': ['HOLD'],
            'quantity': [-100],
            'price': [0],
            'broker': [''],
            'trader': ['']
        })
        
        errors = _validate_data_types(df)
        assert len(errors) > 0
        assert all(error['error_type'] == 'validation' for error in errors)


class TestDataTransformation:
    """Test data transformation functions."""
    
    def test_transform_dataframe_success(self):
        """Test successful DataFrame transformation."""
        df = pd.DataFrame({
            'execution_ts': ['2024-01-15T10:30:00Z'],
            'symbol': ['aapl'],  # Lowercase
            'side': ['buy'],  # Lowercase
            'quantity': [100],
            'price': [150.25],
            'broker': ['ibkr'],  # Lowercase
            'trader': ['john doe'],  # Mixed case
            'source_file': ['test.csv']
        })
        
        transformed_df = transform_dataframe(df)
        
        assert isinstance(transformed_df, pd.DataFrame)
        assert transformed_df['symbol'].iloc[0] == 'AAPL'  # Uppercase
        assert transformed_df['side'].iloc[0] == 'BUY'  # Uppercase
        assert transformed_df['broker'].iloc[0] == 'Ibkr'  # Title case
        assert transformed_df['trader'].iloc[0] == 'John Doe'  # Title case
    
    def test_normalize_strings(self):
        """Test string normalization."""
        df = pd.DataFrame({
            'symbol': ['  aapl  ', 'MSFT'],
            'side': ['  buy  ', 'SELL'],
            'broker': ['  ibkr  ', 'SCHWAB'],
            'trader': ['  john doe  ', 'JANE SMITH']
        })
        
        normalized_df = _normalize_strings(df)
        
        assert normalized_df['symbol'].iloc[0] == 'AAPL'
        assert normalized_df['symbol'].iloc[1] == 'MSFT'
        assert normalized_df['side'].iloc[0] == 'BUY'
        assert normalized_df['side'].iloc[1] == 'SELL'
        assert normalized_df['broker'].iloc[0] == 'Ibkr'
        assert normalized_df['broker'].iloc[1] == 'Schwab'
        assert normalized_df['trader'].iloc[0] == 'John Doe'
        assert normalized_df['trader'].iloc[1] == 'Jane Smith'
    
    def test_convert_data_types(self):
        """Test data type conversion."""
        df = pd.DataFrame({
            'execution_ts': ['2024-01-15T10:30:00Z'],
            'quantity': ['100'],
            'price': ['150.25']
        })
        
        converted_df = _convert_data_types(df)
        
        assert pd.api.types.is_datetime64_any_dtype(converted_df['execution_ts'])
        assert converted_df['quantity'].dtype == 'object'  # Decimal type
        assert converted_df['price'].dtype == 'object'  # Decimal type


class TestDataLoading:
    """Test data loading functions."""
    
    def test_create_ingestion_run(self, test_db):
        """Test creating an ingestion run."""
        source_files = ['test1.csv', 'test2.csv']
        total_rows = 100
        
        run_id = create_ingestion_run(source_files, total_rows)
        
        assert isinstance(run_id, str)
        
        # Verify the run was created in the database
        from app.models import IngestionRun
        run = test_db.query(IngestionRun).filter(IngestionRun.run_id == run_id).first()
        assert run is not None
        assert run.files_processed == 2
        assert run.rows_total == 100
        assert run.status == 'running'
    
    def test_validate_database_constraints_success(self):
        """Test database constraint validation success."""
        df = pd.DataFrame({
            'execution_ts': ['2024-01-15T10:30:00Z', '2024-01-15T11:00:00Z'],
            'symbol': ['AAPL', 'MSFT'],
            'side': ['BUY', 'SELL'],
            'quantity': [100, 50],
            'price': [150.25, 380.50],
            'broker': ['IBKR', 'SCHWAB'],
            'trader': ['john.doe', 'jane.smith']
        })
        
        errors = validate_database_constraints(df)
        assert len(errors) == 0
    
    def test_validate_database_constraints_duplicates(self):
        """Test database constraint validation with duplicates."""
        df = pd.DataFrame({
            'execution_ts': ['2024-01-15T10:30:00Z', '2024-01-15T10:30:00Z'],
            'symbol': ['AAPL', 'AAPL'],
            'side': ['BUY', 'BUY'],
            'quantity': [100, 100],
            'price': [150.25, 150.25],
            'broker': ['IBKR', 'IBKR'],
            'trader': ['john.doe', 'john.doe']
        })
        
        errors = validate_database_constraints(df)
        assert len(errors) > 0
        assert any('Duplicate trade detected' in error['message'] for error in errors)
    
    def test_validate_database_constraints_null_values(self):
        """Test database constraint validation with null values."""
        df = pd.DataFrame({
            'execution_ts': ['2024-01-15T10:30:00Z', None],
            'symbol': ['AAPL', 'MSFT'],
            'side': ['BUY', 'SELL'],
            'quantity': [100, 50],
            'price': [150.25, 380.50],
            'broker': ['IBKR', 'SCHWAB'],
            'trader': ['john.doe', 'jane.smith']
        })
        
        errors = validate_database_constraints(df)
        assert len(errors) > 0
        assert any('cannot be null' in error['message'] for error in errors)
    
    @patch('app.etl.load.SessionLocal')
    def test_load_trades_to_database_success(self, mock_session_local, test_db):
        """Test successful loading of trades to database."""
        # Mock the session
        mock_session_local.return_value = test_db
        
        df = pd.DataFrame({
            'execution_ts': ['2024-01-15T10:30:00Z'],
            'symbol': ['AAPL'],
            'side': ['BUY'],
            'quantity': [100],
            'price': [150.25],
            'broker': ['IBKR'],
            'trader': ['john.doe'],
            'source_file': ['test.csv']
        })
        
        run_id = "test-run-id"
        successful_rows, failed_rows, errors = load_trades_to_database(df, run_id)
        
        assert successful_rows == 1
        assert failed_rows == 0
        assert len(errors) == 0
    
    @patch('app.etl.load.SessionLocal')
    def test_load_trades_to_database_with_errors(self, mock_session_local, test_db):
        """Test loading trades to database with errors."""
        # Mock the session
        mock_session_local.return_value = test_db
        
        # Create invalid data that will cause database errors
        df = pd.DataFrame({
            'execution_ts': [None],  # Invalid timestamp
            'symbol': ['AAPL'],
            'side': ['BUY'],
            'quantity': [100],
            'price': [150.25],
            'broker': ['IBKR'],
            'trader': ['john.doe'],
            'source_file': ['test.csv']
        })
        
        run_id = "test-run-id"
        successful_rows, failed_rows, errors = load_trades_to_database(df, run_id)
        
        assert successful_rows == 0
        assert failed_rows == 1
        assert len(errors) == 1
        assert errors[0]['error_type'] == 'database'


class TestETLIntegration:
    """Test ETL pipeline integration."""
    
    def test_full_etl_pipeline_success(self, temp_csv_file):
        """Test full ETL pipeline with valid data."""
        from app.etl.pipeline import trade_data_etl_pipeline
        
        # Mock the database operations
        with patch('app.etl.pipeline.create_ingestion_run') as mock_create_run, \
             patch('app.etl.pipeline.load_trades_to_database') as mock_load, \
             patch('app.etl.pipeline.update_ingestion_run') as mock_update:
            
            # Setup mocks
            mock_create_run.return_value = "test-run-id"
            mock_load.return_value = (3, 0, [])  # 3 successful, 0 failed, no errors
            mock_update.return_value = None
            
            # Run pipeline
            result = trade_data_etl_pipeline([temp_csv_file], validate_only=True)
            
            assert result['total_rows_ingested'] == 3
            assert result['valid_rows'] == 3
            assert result['successful_rows'] == 0  # validate_only=True
            assert result['failed_rows'] == 0
    
    def test_full_etl_pipeline_with_errors(self, temp_csv_file):
        """Test full ETL pipeline with data errors."""
        from app.etl.pipeline import trade_data_etl_pipeline
        
        # Create a file with invalid data
        import tempfile
        import os
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
            f.write("execution_ts,symbol,side,quantity,price,broker,trader\n")
            f.write("invalid-date,AAPL,HOLD,-100,0,,invalid-trader\n")
            temp_file = f.name
        
        try:
            result = trade_data_etl_pipeline([temp_file], validate_only=True)
            
            assert result['total_rows_ingested'] == 1
            assert result['valid_rows'] == 0  # All rows should be invalid
            assert result['failed_rows'] > 0
            assert len(result['all_errors']) > 0
        finally:
            os.unlink(temp_file)

