"""Pytest configuration and fixtures."""

import os
import tempfile
from datetime import datetime, timedelta
from typing import Generator
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.main import app
from app.config import settings
from app.db import get_db
from app.models import Base, IngestionError, IngestionRun, Trade


# Test database URL
TEST_DATABASE_URL = "sqlite:///./test.db"


@pytest.fixture(scope="session")
def test_engine():
    """Create test database engine."""
    engine = create_engine(
        TEST_DATABASE_URL,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    return engine


@pytest.fixture(scope="session")
def test_session_factory(test_engine):
    """Create test session factory."""
    return sessionmaker(autocommit=False, autoflush=False, bind=test_engine)


@pytest.fixture(scope="function")
def test_db(test_engine, test_session_factory):
    """Create test database session."""
    # Create tables
    Base.metadata.create_all(bind=test_engine)
    
    # Create session
    session = test_session_factory()
    
    yield session
    
    # Cleanup
    session.close()
    Base.metadata.drop_all(bind=test_engine)


@pytest.fixture(scope="function")
def client(test_db):
    """Create test client with database dependency override."""
    def override_get_db():
        try:
            yield test_db
        finally:
            pass
    
    app.dependency_overrides[get_db] = override_get_db
    
    with TestClient(app) as test_client:
        yield test_client
    
    app.dependency_overrides.clear()


@pytest.fixture
def sample_trade_data():
    """Sample trade data for testing."""
    return {
        "execution_ts": "2024-01-15T10:30:00Z",
        "symbol": "AAPL",
        "side": "BUY",
        "quantity": 100,
        "price": 150.25,
        "broker": "IBKR",
        "trader": "john.doe",
        "source_file": "test_trades.csv"
    }


@pytest.fixture
def sample_trades_bulk():
    """Sample bulk trade data for testing."""
    return {
        "trades": [
            {
                "execution_ts": "2024-01-15T10:30:00Z",
                "symbol": "AAPL",
                "side": "BUY",
                "quantity": 100,
                "price": 150.25,
                "broker": "IBKR",
                "trader": "john.doe"
            },
            {
                "execution_ts": "2024-01-15T11:00:00Z",
                "symbol": "MSFT",
                "side": "SELL",
                "quantity": 50,
                "price": 380.50,
                "broker": "SCHWAB",
                "trader": "jane.smith"
            }
        ]
    }


@pytest.fixture
def sample_trade_in_db(test_db, sample_trade_data):
    """Create a sample trade in the test database."""
    trade = Trade(**sample_trade_data)
    test_db.add(trade)
    test_db.commit()
    test_db.refresh(trade)
    return trade


@pytest.fixture
def sample_ingestion_run(test_db):
    """Create a sample ingestion run in the test database."""
    run = IngestionRun(
        status="completed",
        files_processed=1,
        rows_total=10,
        rows_loaded=8,
        rows_failed=2,
        source_files=["test_file.csv"]
    )
    test_db.add(run)
    test_db.commit()
    test_db.refresh(run)
    return run


@pytest.fixture
def sample_ingestion_error(test_db, sample_ingestion_run):
    """Create a sample ingestion error in the test database."""
    error = IngestionError(
        run_id=sample_ingestion_run.run_id,
        row_number=5,
        column="side",
        message="Invalid side value: HOLD",
        error_type="validation",
        raw_payload={"side": "HOLD", "symbol": "AAPL"}
    )
    test_db.add(error)
    test_db.commit()
    test_db.refresh(error)
    return error


@pytest.fixture
def temp_csv_file():
    """Create a temporary CSV file for testing."""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
        f.write("execution_ts,symbol,side,quantity,price,broker,trader\n")
        f.write("2024-01-15T10:30:00Z,AAPL,BUY,100,150.25,IBKR,john.doe\n")
        f.write("2024-01-15T11:00:00Z,MSFT,SELL,50,380.50,SCHWAB,jane.smith\n")
        f.write("2024-01-15T12:00:00Z,GOOGL,BUY,25,142.75,FIDELITY,mike.wilson\n")
        temp_file = f.name
    
    yield temp_file
    
    # Cleanup
    os.unlink(temp_file)


@pytest.fixture
def temp_excel_file():
    """Create a temporary Excel file for testing."""
    import pandas as pd
    
    data = {
        'execution_ts': ['2024-01-15T10:30:00Z', '2024-01-15T11:00:00Z'],
        'symbol': ['AAPL', 'MSFT'],
        'side': ['BUY', 'SELL'],
        'quantity': [100, 50],
        'price': [150.25, 380.50],
        'broker': ['IBKR', 'SCHWAB'],
        'trader': ['john.doe', 'jane.smith']
    }
    
    df = pd.DataFrame(data)
    
    with tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False) as f:
        df.to_excel(f.name, index=False)
        temp_file = f.name
    
    yield temp_file
    
    # Cleanup
    os.unlink(temp_file)


@pytest.fixture
def mock_prefect_flow():
    """Mock Prefect flow for testing."""
    mock_flow = Mock()
    mock_flow.return_value = {
        "run_id": "test-run-id",
        "total_trades": 2,
        "successful_trades": 2,
        "failed_trades": 0,
        "error_rate": 0.0,
        "errors": []
    }
    return mock_flow


@pytest.fixture
def mock_requests():
    """Mock requests for testing API calls."""
    import requests
    from unittest.mock import patch
    
    with patch('requests.get') as mock_get, patch('requests.post') as mock_post:
        # Mock successful responses
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"status": "healthy"}
        mock_response.raise_for_status.return_value = None
        
        mock_get.return_value = mock_response
        mock_post.return_value = mock_response
        
        yield mock_get, mock_post


@pytest.fixture
def sample_invalid_trade_data():
    """Sample invalid trade data for testing validation."""
    return {
        "execution_ts": "invalid-date",
        "symbol": "",
        "side": "HOLD",  # Invalid side
        "quantity": -100,  # Invalid quantity
        "price": 0,  # Invalid price
        "broker": "",
        "trader": ""
    }


@pytest.fixture
def sample_duplicate_trade_data():
    """Sample duplicate trade data for testing."""
    base_data = {
        "execution_ts": "2024-01-15T10:30:00Z",
        "symbol": "AAPL",
        "side": "BUY",
        "quantity": 100,
        "price": 150.25,
        "broker": "IBKR",
        "trader": "john.doe"
    }
    
    return {
        "trades": [base_data, base_data]  # Duplicate trades
    }


@pytest.fixture
def datetime_range():
    """Generate a range of datetime objects for testing."""
    start_date = datetime(2024, 1, 1)
    return [start_date + timedelta(days=i) for i in range(30)]


@pytest.fixture
def mock_database_connection():
    """Mock database connection for testing."""
    mock_conn = Mock()
    mock_conn.execute.return_value.fetchone.return_value = Mock(
        total_trades=1000,
        unique_symbols=50,
        unique_traders=25,
        unique_brokers=5
    )
    return mock_conn


@pytest.fixture(autouse=True)
def cleanup_test_files():
    """Cleanup test files after each test."""
    yield
    
    # Cleanup any temporary files created during tests
    import glob
    temp_files = glob.glob("test_*.csv") + glob.glob("test_*.xlsx") + glob.glob("temp_*")
    for file in temp_files:
        try:
            os.unlink(file)
        except OSError:
            pass


# Pytest configuration
def pytest_configure(config):
    """Configure pytest."""
    config.addinivalue_line(
        "markers", "unit: mark test as a unit test"
    )
    config.addinivalue_line(
        "markers", "integration: mark test as an integration test"
    )
    config.addinivalue_line(
        "markers", "slow: mark test as slow running"
    )


def pytest_collection_modifyitems(config, items):
    """Modify test collection."""
    for item in items:
        # Add unit marker to tests that don't have any marker
        if not any(marker.name in ["unit", "integration", "slow"] for marker in item.iter_markers()):
            item.add_marker(pytest.mark.unit)

