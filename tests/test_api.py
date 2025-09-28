"""Tests for FastAPI endpoints."""

import uuid
from datetime import datetime, timedelta

import pytest
from fastapi.testclient import TestClient


class TestHealthEndpoint:
    """Test health check endpoint."""
    
    def test_health_check_success(self, client: TestClient):
        """Test successful health check."""
        response = client.get("/health")
        assert response.status_code == 200
        
        data = response.json()
        assert "status" in data
        assert "timestamp" in data
        assert "version" in data
        assert "database_status" in data
        assert "uptime_seconds" in data
    
    def test_health_check_database_connection(self, client: TestClient):
        """Test health check with database connection."""
        response = client.get("/health")
        assert response.status_code == 200
        
        data = response.json()
        assert data["database_status"] == "healthy"


class TestRootEndpoint:
    """Test root endpoint."""
    
    def test_root_endpoint(self, client: TestClient):
        """Test root endpoint returns API information."""
        response = client.get("/")
        assert response.status_code == 200
        
        data = response.json()
        assert data["message"] == "Trade Data Automation API"
        assert data["version"] == "1.0.0"
        assert "docs_url" in data
        assert "health_url" in data
        assert "api_v1_url" in data


class TestTradesEndpoints:
    """Test trade-related endpoints."""
    
    def test_bulk_create_trades_success(self, client: TestClient, sample_trades_bulk):
        """Test successful bulk trade creation."""
        response = client.post("/api/v1/trades/bulk", json=sample_trades_bulk)
        assert response.status_code == 200
        
        data = response.json()
        assert "run_id" in data
        assert data["total_trades"] == 2
        assert data["successful_trades"] == 2
        assert data["failed_trades"] == 0
        assert data["error_rate"] == 0.0
    
    def test_bulk_create_trades_validation_error(self, client: TestClient, sample_invalid_trade_data):
        """Test bulk trade creation with validation errors."""
        bulk_data = {"trades": [sample_invalid_trade_data]}
        
        response = client.post("/api/v1/trades/bulk", json=bulk_data)
        assert response.status_code == 200  # API should handle validation gracefully
        
        data = response.json()
        assert data["failed_trades"] > 0
        assert data["error_rate"] > 0
    
    def test_get_trades_empty(self, client: TestClient):
        """Test getting trades when database is empty."""
        response = client.get("/api/v1/trades")
        assert response.status_code == 200
        
        data = response.json()
        assert data["trades"] == []
        assert data["total_count"] == 0
        assert data["has_more"] is False
    
    def test_get_trades_with_data(self, client: TestClient, sample_trade_in_db):
        """Test getting trades with data in database."""
        response = client.get("/api/v1/trades")
        assert response.status_code == 200
        
        data = response.json()
        assert len(data["trades"]) == 1
        assert data["total_count"] == 1
        assert data["trades"][0]["symbol"] == "AAPL"
    
    def test_get_trades_with_filters(self, client: TestClient, sample_trade_in_db):
        """Test getting trades with filters."""
        # Filter by symbol
        response = client.get("/api/v1/trades?symbol=AAPL")
        assert response.status_code == 200
        
        data = response.json()
        assert len(data["trades"]) == 1
        
        # Filter by non-existent symbol
        response = client.get("/api/v1/trades?symbol=INVALID")
        assert response.status_code == 200
        
        data = response.json()
        assert len(data["trades"]) == 0
    
    def test_get_trades_pagination(self, client: TestClient):
        """Test trades pagination."""
        response = client.get("/api/v1/trades?limit=10&offset=0")
        assert response.status_code == 200
        
        data = response.json()
        assert "limit" in data
        assert "offset" in data
        assert "has_more" in data
    
    def test_get_trade_by_id_success(self, client: TestClient, sample_trade_in_db):
        """Test getting a specific trade by ID."""
        trade_id = sample_trade_in_db.trade_id
        
        response = client.get(f"/api/v1/trades/{trade_id}")
        assert response.status_code == 200
        
        data = response.json()
        assert data["trade_id"] == str(trade_id)
        assert data["symbol"] == "AAPL"
    
    def test_get_trade_by_id_not_found(self, client: TestClient):
        """Test getting a non-existent trade by ID."""
        fake_id = uuid.uuid4()
        
        response = client.get(f"/api/v1/trades/{fake_id}")
        assert response.status_code == 404
        
        data = response.json()
        assert "error" in data
        assert "Trade not found" in data["error"]
    
    def test_update_trade_success(self, client: TestClient, sample_trade_in_db):
        """Test updating a trade."""
        trade_id = sample_trade_in_db.trade_id
        update_data = {"quantity": 200, "price": 160.00}
        
        response = client.put(f"/api/v1/trades/{trade_id}", json=update_data)
        assert response.status_code == 200
        
        data = response.json()
        assert data["quantity"] == 200
        assert data["price"] == 160.00
    
    def test_update_trade_not_found(self, client: TestClient):
        """Test updating a non-existent trade."""
        fake_id = uuid.uuid4()
        update_data = {"quantity": 200}
        
        response = client.put(f"/api/v1/trades/{fake_id}", json=update_data)
        assert response.status_code == 404
    
    def test_delete_trade_success(self, client: TestClient, sample_trade_in_db):
        """Test deleting a trade."""
        trade_id = sample_trade_in_db.trade_id
        
        response = client.delete(f"/api/v1/trades/{trade_id}")
        assert response.status_code == 200
        
        data = response.json()
        assert "message" in data
        assert "deleted successfully" in data["message"]
    
    def test_delete_trade_not_found(self, client: TestClient):
        """Test deleting a non-existent trade."""
        fake_id = uuid.uuid4()
        
        response = client.delete(f"/api/v1/trades/{fake_id}")
        assert response.status_code == 404
    
    def test_get_symbols(self, client: TestClient, sample_trade_in_db):
        """Test getting unique symbols."""
        response = client.get("/api/v1/trades/symbols")
        assert response.status_code == 200
        
        data = response.json()
        assert isinstance(data, list)
        assert "AAPL" in data
    
    def test_get_brokers(self, client: TestClient, sample_trade_in_db):
        """Test getting unique brokers."""
        response = client.get("/api/v1/trades/brokers")
        assert response.status_code == 200
        
        data = response.json()
        assert isinstance(data, list)
        assert "IBKR" in data
    
    def test_get_traders(self, client: TestClient, sample_trade_in_db):
        """Test getting unique traders."""
        response = client.get("/api/v1/trades/traders")
        assert response.status_code == 200
        
        data = response.json()
        assert isinstance(data, list)
        assert "john.doe" in data
    
    def test_get_trade_stats_summary(self, client: TestClient, sample_trade_in_db):
        """Test getting trade statistics summary."""
        response = client.get("/api/v1/trades/stats/summary")
        assert response.status_code == 200
        
        data = response.json()
        assert "total_trades" in data
        assert "buy_trades" in data
        assert "sell_trades" in data
        assert "unique_symbols" in data
        assert "unique_brokers" in data
        assert "unique_traders" in data
        assert "date_range" in data
        assert "total_volume" in data


class TestKPIsEndpoints:
    """Test KPI-related endpoints."""
    
    def test_get_daily_kpis(self, client: TestClient):
        """Test getting daily KPIs."""
        response = client.get("/api/v1/kpis/daily")
        assert response.status_code == 200
        
        data = response.json()
        assert isinstance(data, list)
    
    def test_get_daily_kpis_with_date_range(self, client: TestClient):
        """Test getting daily KPIs with date range."""
        start_date = datetime.now() - timedelta(days=7)
        end_date = datetime.now()
        
        response = client.get(
            "/api/v1/kpis/daily",
            params={
                "start_date": start_date.isoformat(),
                "end_date": end_date.isoformat()
            }
        )
        assert response.status_code == 200
        
        data = response.json()
        assert isinstance(data, list)


class TestIngestionRunsEndpoints:
    """Test ingestion run-related endpoints."""
    
    def test_get_ingestion_runs_empty(self, client: TestClient):
        """Test getting ingestion runs when database is empty."""
        response = client.get("/api/v1/runs")
        assert response.status_code == 200
        
        data = response.json()
        assert isinstance(data, list)
        assert len(data) == 0
    
    def test_get_ingestion_runs_with_data(self, client: TestClient, sample_ingestion_run):
        """Test getting ingestion runs with data."""
        response = client.get("/api/v1/runs")
        assert response.status_code == 200
        
        data = response.json()
        assert len(data) == 1
        assert data[0]["status"] == "completed"
    
    def test_get_ingestion_run_by_id(self, client: TestClient, sample_ingestion_run):
        """Test getting a specific ingestion run by ID."""
        run_id = sample_ingestion_run.run_id
        
        response = client.get(f"/api/v1/runs/{run_id}")
        assert response.status_code == 200
        
        data = response.json()
        assert data["run_id"] == str(run_id)
        assert data["status"] == "completed"
    
    def test_get_ingestion_run_not_found(self, client: TestClient):
        """Test getting a non-existent ingestion run."""
        fake_id = uuid.uuid4()
        
        response = client.get(f"/api/v1/runs/{fake_id}")
        assert response.status_code == 404
    
    def test_get_latest_ingestion_run(self, client: TestClient, sample_ingestion_run):
        """Test getting the latest ingestion run."""
        response = client.get("/api/v1/runs/latest")
        assert response.status_code == 200
        
        data = response.json()
        assert data["run_id"] == str(sample_ingestion_run.run_id)
    
    def test_get_latest_ingestion_run_not_found(self, client: TestClient):
        """Test getting latest ingestion run when none exist."""
        response = client.get("/api/v1/runs/latest")
        assert response.status_code == 404
    
    def test_get_ingestion_run_errors(self, client: TestClient, sample_ingestion_error):
        """Test getting errors for an ingestion run."""
        run_id = sample_ingestion_error.run_id
        
        response = client.get(f"/api/v1/runs/{run_id}/errors")
        assert response.status_code == 200
        
        data = response.json()
        assert len(data) == 1
        assert data[0]["error_type"] == "validation"
    
    def test_get_ingestion_runs_summary(self, client: TestClient, sample_ingestion_run):
        """Test getting ingestion runs summary."""
        response = client.get("/api/v1/runs/stats/summary")
        assert response.status_code == 200
        
        data = response.json()
        assert "total_runs" in data
        assert "completed_runs" in data
        assert "failed_runs" in data
        assert "success_rate" in data
        assert "total_rows_processed" in data
        assert "error_rate" in data
    
    def test_get_error_analysis(self, client: TestClient, sample_ingestion_error):
        """Test getting error analysis."""
        response = client.get("/api/v1/runs/errors/analysis")
        assert response.status_code == 200
        
        data = response.json()
        assert "error_types" in data
        assert "top_error_columns" in data
        assert "daily_error_trends" in data
    
    def test_delete_ingestion_run_success(self, client: TestClient, sample_ingestion_run):
        """Test deleting an ingestion run."""
        run_id = sample_ingestion_run.run_id
        
        response = client.delete(f"/api/v1/runs/{run_id}")
        assert response.status_code == 200
        
        data = response.json()
        assert "message" in data
        assert "deleted successfully" in data["message"]
    
    def test_delete_ingestion_run_not_found(self, client: TestClient):
        """Test deleting a non-existent ingestion run."""
        fake_id = uuid.uuid4()
        
        response = client.delete(f"/api/v1/runs/{fake_id}")
        assert response.status_code == 404
    
    def test_get_ingestion_run_status(self, client: TestClient, sample_ingestion_run):
        """Test getting ingestion run status."""
        run_id = sample_ingestion_run.run_id
        
        response = client.get(f"/api/v1/runs/{run_id}/status")
        assert response.status_code == 200
        
        data = response.json()
        assert "run_id" in data
        assert "status" in data
        assert "progress_percentage" in data
        assert "started_at" in data
        assert "rows_total" in data
        assert "rows_loaded" in data
        assert "rows_failed" in data


class TestMetricsEndpoint:
    """Test metrics endpoint."""
    
    def test_get_metrics(self, client: TestClient, sample_trade_in_db):
        """Test getting system metrics."""
        response = client.get("/metrics")
        assert response.status_code == 200
        
        data = response.json()
        assert "database_metrics" in data
        assert "ingestion_metrics" in data
        assert "system_metrics" in data
        
        db_metrics = data["database_metrics"]
        assert "total_trades_7d" in db_metrics
        assert "unique_symbols_7d" in db_metrics
        assert "unique_traders_7d" in db_metrics
        assert "unique_brokers_7d" in db_metrics


class TestErrorHandling:
    """Test error handling."""
    
    def test_invalid_json_request(self, client: TestClient):
        """Test handling of invalid JSON in request body."""
        response = client.post(
            "/api/v1/trades/bulk",
            data="invalid json",
            headers={"Content-Type": "application/json"}
        )
        assert response.status_code == 422
    
    def test_missing_required_fields(self, client: TestClient):
        """Test handling of missing required fields."""
        invalid_data = {"trades": [{"symbol": "AAPL"}]}  # Missing required fields
        
        response = client.post("/api/v1/trades/bulk", json=invalid_data)
        assert response.status_code == 200  # API should handle gracefully
        
        data = response.json()
        assert data["failed_trades"] > 0
    
    def test_invalid_uuid_format(self, client: TestClient):
        """Test handling of invalid UUID format."""
        response = client.get("/api/v1/trades/invalid-uuid")
        assert response.status_code == 422
    
    def test_invalid_query_parameters(self, client: TestClient):
        """Test handling of invalid query parameters."""
        response = client.get("/api/v1/trades?limit=invalid")
        assert response.status_code == 422
        
        response = client.get("/api/v1/trades?offset=-1")
        assert response.status_code == 422

