"""Tests for data validation logic."""

import pandas as pd
import pytest

from app.etl.validate import (
    validate_dataframe,
    _validate_structure,
    _validate_data_types,
    _validate_business_rules,
    create_validation_report
)


class TestStructureValidation:
    """Test structure validation functions."""
    
    def test_validate_structure_success(self):
        """Test successful structure validation."""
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
            # Missing: side, quantity, price, broker, trader
        })
        
        errors = _validate_structure(df)
        assert len(errors) == 1
        assert errors[0]['error_type'] == 'validation'
        assert 'Missing required columns' in errors[0]['message']
        assert 'side' in errors[0]['message']
        assert 'quantity' in errors[0]['message']
    
    def test_validate_structure_empty_dataframe(self):
        """Test structure validation with empty DataFrame."""
        df = pd.DataFrame()
        
        errors = _validate_structure(df)
        assert len(errors) == 1
        assert errors[0]['error_type'] == 'validation'
        assert 'DataFrame is empty' in errors[0]['message']
    
    def test_validate_structure_extra_columns(self):
        """Test structure validation with extra columns (should not error)."""
        df = pd.DataFrame({
            'execution_ts': ['2024-01-15T10:30:00Z'],
            'symbol': ['AAPL'],
            'side': ['BUY'],
            'quantity': [100],
            'price': [150.25],
            'broker': ['IBKR'],
            'trader': ['john.doe'],
            'extra_column': ['extra_value']  # Extra column
        })
        
        errors = _validate_structure(df)
        assert len(errors) == 0  # Extra columns should not cause errors


class TestDataTypeValidation:
    """Test data type validation functions."""
    
    def test_validate_data_types_success(self):
        """Test successful data type validation."""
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
    
    def test_validate_data_types_invalid_execution_ts(self):
        """Test data type validation with invalid execution timestamp."""
        df = pd.DataFrame({
            'execution_ts': ['invalid-date'],
            'symbol': ['AAPL'],
            'side': ['BUY'],
            'quantity': [100],
            'price': [150.25],
            'broker': ['IBKR'],
            'trader': ['john.doe']
        })
        
        errors = _validate_data_types(df)
        assert len(errors) == 1
        assert errors[0]['column'] == 'execution_ts'
        assert 'Invalid datetime format' in errors[0]['message']
    
    def test_validate_data_types_null_execution_ts(self):
        """Test data type validation with null execution timestamp."""
        df = pd.DataFrame({
            'execution_ts': [None],
            'symbol': ['AAPL'],
            'side': ['BUY'],
            'quantity': [100],
            'price': [150.25],
            'broker': ['IBKR'],
            'trader': ['john.doe']
        })
        
        errors = _validate_data_types(df)
        assert len(errors) == 1
        assert errors[0]['column'] == 'execution_ts'
        assert 'cannot be null' in errors[0]['message']
    
    def test_validate_data_types_invalid_symbol(self):
        """Test data type validation with invalid symbol."""
        df = pd.DataFrame({
            'execution_ts': ['2024-01-15T10:30:00Z'],
            'symbol': [''],
            'side': ['BUY'],
            'quantity': [100],
            'price': [150.25],
            'broker': ['IBKR'],
            'trader': ['john.doe']
        })
        
        errors = _validate_data_types(df)
        assert len(errors) == 1
        assert errors[0]['column'] == 'symbol'
        assert 'cannot be null or empty' in errors[0]['message']
    
    def test_validate_data_types_invalid_side(self):
        """Test data type validation with invalid side."""
        df = pd.DataFrame({
            'execution_ts': ['2024-01-15T10:30:00Z'],
            'symbol': ['AAPL'],
            'side': ['HOLD'],  # Invalid side
            'quantity': [100],
            'price': [150.25],
            'broker': ['IBKR'],
            'trader': ['john.doe']
        })
        
        errors = _validate_data_types(df)
        assert len(errors) == 1
        assert errors[0]['column'] == 'side'
        assert 'must be' in errors[0]['message'] and 'BUY' in errors[0]['message'] and 'SELL' in errors[0]['message']
    
    def test_validate_data_types_valid_sides(self):
        """Test data type validation with valid sides."""
        df = pd.DataFrame({
            'execution_ts': ['2024-01-15T10:30:00Z', '2024-01-15T11:00:00Z'],
            'symbol': ['AAPL', 'MSFT'],
            'side': ['BUY', 'SELL'],  # Both valid
            'quantity': [100, 50],
            'price': [150.25, 380.50],
            'broker': ['IBKR', 'SCHWAB'],
            'trader': ['john.doe', 'jane.smith']
        })
        
        errors = _validate_data_types(df)
        assert len(errors) == 0
    
    def test_validate_data_types_invalid_quantity(self):
        """Test data type validation with invalid quantity."""
        df = pd.DataFrame({
            'execution_ts': ['2024-01-15T10:30:00Z'],
            'symbol': ['AAPL'],
            'side': ['BUY'],
            'quantity': [-100],  # Invalid quantity
            'price': [150.25],
            'broker': ['IBKR'],
            'trader': ['john.doe']
        })
        
        errors = _validate_data_types(df)
        assert len(errors) == 1
        assert errors[0]['column'] == 'quantity'
        assert 'must be > 0' in errors[0]['message']
    
    def test_validate_data_types_zero_quantity(self):
        """Test data type validation with zero quantity."""
        df = pd.DataFrame({
            'execution_ts': ['2024-01-15T10:30:00Z'],
            'symbol': ['AAPL'],
            'side': ['BUY'],
            'quantity': [0],  # Invalid quantity
            'price': [150.25],
            'broker': ['IBKR'],
            'trader': ['john.doe']
        })
        
        errors = _validate_data_types(df)
        assert len(errors) == 1
        assert errors[0]['column'] == 'quantity'
        assert 'must be > 0' in errors[0]['message']
    
    def test_validate_data_types_invalid_price(self):
        """Test data type validation with invalid price."""
        df = pd.DataFrame({
            'execution_ts': ['2024-01-15T10:30:00Z'],
            'symbol': ['AAPL'],
            'side': ['BUY'],
            'quantity': [100],
            'price': [0],  # Invalid price
            'broker': ['IBKR'],
            'trader': ['john.doe']
        })
        
        errors = _validate_data_types(df)
        assert len(errors) == 1
        assert errors[0]['column'] == 'price'
        assert 'must be > 0' in errors[0]['message']
    
    def test_validate_data_types_invalid_broker(self):
        """Test data type validation with invalid broker."""
        df = pd.DataFrame({
            'execution_ts': ['2024-01-15T10:30:00Z'],
            'symbol': ['AAPL'],
            'side': ['BUY'],
            'quantity': [100],
            'price': [150.25],
            'broker': [''],  # Invalid broker
            'trader': ['john.doe']
        })
        
        errors = _validate_data_types(df)
        assert len(errors) == 1
        assert errors[0]['column'] == 'broker'
        assert 'cannot be null or empty' in errors[0]['message']
    
    def test_validate_data_types_invalid_trader(self):
        """Test data type validation with invalid trader."""
        df = pd.DataFrame({
            'execution_ts': ['2024-01-15T10:30:00Z'],
            'symbol': ['AAPL'],
            'side': ['BUY'],
            'quantity': [100],
            'price': [150.25],
            'broker': ['IBKR'],
            'trader': ['']  # Invalid trader
        })
        
        errors = _validate_data_types(df)
        assert len(errors) == 1
        assert errors[0]['column'] == 'trader'
        assert 'cannot be null or empty' in errors[0]['message']
    
    def test_validate_data_types_multiple_errors(self):
        """Test data type validation with multiple errors."""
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
        assert len(errors) == 7  # All fields should have errors
        assert all(error['error_type'] == 'validation' for error in errors)


class TestBusinessRulesValidation:
    """Test business rules validation functions."""
    
    def test_validate_business_rules_success(self):
        """Test successful business rules validation."""
        df = pd.DataFrame({
            'execution_ts': ['2024-01-15T10:30:00Z', '2024-01-15T11:00:00Z'],
            'symbol': ['AAPL', 'MSFT'],
            'side': ['BUY', 'SELL'],
            'quantity': [100, 50],
            'price': [150.25, 380.50],
            'broker': ['IBKR', 'SCHWAB'],
            'trader': ['john.doe', 'jane.smith']
        })
        
        errors = _validate_business_rules(df)
        assert len(errors) == 0
    
    def test_validate_business_rules_duplicates(self):
        """Test business rules validation with duplicate trades."""
        df = pd.DataFrame({
            'execution_ts': ['2024-01-15T10:30:00Z', '2024-01-15T10:30:00Z'],
            'symbol': ['AAPL', 'AAPL'],
            'side': ['BUY', 'BUY'],
            'quantity': [100, 100],
            'price': [150.25, 150.25],
            'broker': ['IBKR', 'IBKR'],
            'trader': ['john.doe', 'john.doe']
        })
        
        errors = _validate_business_rules(df)
        assert len(errors) == 2  # Both rows should be flagged as duplicates
        assert all('Duplicate trade detected' in error['message'] for error in errors)
    
    def test_validate_business_rules_extreme_prices(self):
        """Test business rules validation with extreme prices."""
        df = pd.DataFrame({
            'execution_ts': ['2024-01-15T10:30:00Z', '2024-01-15T11:00:00Z'],
            'symbol': ['AAPL', 'MSFT'],
            'side': ['BUY', 'SELL'],
            'quantity': [100, 50],
            'price': [50000, 0.001],  # Extreme prices
            'broker': ['IBKR', 'SCHWAB'],
            'trader': ['john.doe', 'jane.smith']
        })
        
        errors = _validate_business_rules(df)
        assert len(errors) == 2  # Both rows should be flagged for extreme prices
        assert all('seems unreasonable' in error['message'] for error in errors)
    
    def test_validate_business_rules_extreme_quantities(self):
        """Test business rules validation with extreme quantities."""
        df = pd.DataFrame({
            'execution_ts': ['2024-01-15T10:30:00Z'],
            'symbol': ['AAPL'],
            'side': ['BUY'],
            'quantity': [2000000],  # Extreme quantity
            'price': [150.25],
            'broker': ['IBKR'],
            'trader': ['john.doe']
        })
        
        errors = _validate_business_rules(df)
        assert len(errors) == 1
        assert 'seems unusually high' in errors[0]['message']


class TestValidationReport:
    """Test validation report generation."""
    
    def test_create_validation_report_success(self):
        """Test creating validation report with no errors."""
        errors = []
        total_rows = 100
        valid_rows = 100
        
        report = create_validation_report(errors, total_rows, valid_rows)
        
        assert report['summary']['total_rows'] == 100
        assert report['summary']['valid_rows'] == 100
        assert report['summary']['failed_rows'] == 0
        assert report['summary']['error_rate_percent'] == 0.0
        assert report['summary']['success_rate_percent'] == 100.0
        assert len(report['errors']) == 0
    
    def test_create_validation_report_with_errors(self):
        """Test creating validation report with errors."""
        errors = [
            {
                'error_type': 'validation',
                'column': 'side',
                'message': 'Invalid side value',
                'row_number': 5
            },
            {
                'error_type': 'validation',
                'column': 'quantity',
                'message': 'Invalid quantity value',
                'row_number': 10
            },
            {
                'error_type': 'transformation',
                'column': 'price',
                'message': 'Price conversion failed',
                'row_number': 15
            }
        ]
        total_rows = 100
        valid_rows = 97
        
        report = create_validation_report(errors, total_rows, valid_rows)
        
        assert report['summary']['total_rows'] == 100
        assert report['summary']['valid_rows'] == 97
        assert report['summary']['failed_rows'] == 3
        assert report['summary']['error_rate_percent'] == 3.0
        assert report['summary']['success_rate_percent'] == 97.0
        
        # Check error breakdown
        assert report['error_breakdown']['by_type']['validation'] == 2
        assert report['error_breakdown']['by_type']['transformation'] == 1
        assert report['error_breakdown']['by_column']['side'] == 1
        assert report['error_breakdown']['by_column']['quantity'] == 1
        assert report['error_breakdown']['by_column']['price'] == 1
        
        # Check recommendations
        assert len(report['recommendations']) > 0
        assert any('data quality' in rec.lower() for rec in report['recommendations'])
    
    def test_create_validation_report_empty_data(self):
        """Test creating validation report with empty data."""
        errors = []
        total_rows = 0
        valid_rows = 0
        
        report = create_validation_report(errors, total_rows, valid_rows)
        
        assert report['summary']['total_rows'] == 0
        assert report['summary']['valid_rows'] == 0
        assert report['summary']['failed_rows'] == 0
        assert report['summary']['error_rate_percent'] == 0.0


class TestFullValidation:
    """Test full validation pipeline."""
    
    def test_validate_dataframe_complete_success(self):
        """Test complete validation with valid data."""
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
        
        assert len(validated_df) == 2
        assert len(errors) == 0
    
    def test_validate_dataframe_complete_with_errors(self):
        """Test complete validation with various errors."""
        df = pd.DataFrame({
            'execution_ts': ['invalid-date', '2024-01-15T11:00:00Z'],
            'symbol': ['', 'MSFT'],
            'side': ['HOLD', 'SELL'],
            'quantity': [-100, 50],
            'price': [0, 380.50],
            'broker': ['', 'SCHWAB'],
            'trader': ['', 'jane.smith']
        })
        
        validated_df, errors = validate_dataframe(df)
        
        assert len(validated_df) == 0  # All rows should be removed due to errors
        assert len(errors) > 0
        assert all(error['error_type'] == 'validation' for error in errors)
    
    def test_validate_dataframe_mixed_valid_invalid(self):
        """Test validation with mix of valid and invalid rows."""
        df = pd.DataFrame({
            'execution_ts': ['2024-01-15T10:30:00Z', 'invalid-date'],
            'symbol': ['AAPL', 'MSFT'],
            'side': ['BUY', 'HOLD'],  # Second row has invalid side
            'quantity': [100, 50],
            'price': [150.25, 380.50],
            'broker': ['IBKR', 'SCHWAB'],
            'trader': ['john.doe', 'jane.smith']
        })
        
        validated_df, errors = validate_dataframe(df)
        
        assert len(validated_df) == 1  # Only first row should be valid
        assert len(errors) == 1  # One error for the invalid row
        assert errors[0]['row_number'] == 1  # Second row (0-indexed)

