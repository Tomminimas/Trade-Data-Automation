"""Tests for authentication and authorization."""

import uuid
from datetime import datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.auth import create_access_token, get_password_hash
from app.models import User


class TestAuthEndpoints:
    """Test authentication endpoints."""
    
    def test_register_user_as_admin(self, client: TestClient, admin_user, admin_headers):
        """Test user registration by admin."""
        user_data = {
            "username": "newuser",
            "email": "newuser@example.com",
            "password": "NewPass123!",
            "role": "Analyst"
        }
        
        response = client.post(
            "/api/v1/auth/register",
            json=user_data,
            headers=admin_headers
        )
        
        assert response.status_code == 201
        data = response.json()
        assert data["username"] == "newuser"
        assert data["role"] == "Analyst"
        assert data["is_active"] is True
    
    def test_register_user_as_analyst_forbidden(self, client: TestClient, analyst_headers):
        """Test that analysts cannot register new users."""
        user_data = {
            "username": "newuser",
            "email": "newuser@example.com",
            "password": "NewPass123!",
            "role": "Analyst"
        }
        
        response = client.post(
            "/api/v1/auth/register",
            json=user_data,
            headers=analyst_headers
        )
        
        assert response.status_code == 403
    
    def test_login_success(self, client: TestClient, test_user):
        """Test successful login."""
        login_data = {
            "username": test_user.username,
            "password": "testpass123"
        }
        
        response = client.post("/api/v1/auth/login", json=login_data)
        
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data
        assert data["token_type"] == "bearer"
    
    def test_login_invalid_credentials(self, client: TestClient, test_user):
        """Test login with invalid credentials."""
        login_data = {
            "username": test_user.username,
            "password": "wrongpassword"
        }
        
        response = client.post("/api/v1/auth/login", json=login_data)
        
        assert response.status_code == 401
    
    def test_login_inactive_user(self, client: TestClient, test_db):
        """Test login with inactive user."""
        # Create inactive user
        inactive_user = User(
            username="inactive",
            email="inactive@example.com",
            hashed_password=get_password_hash("testpass123"),
            role="Analyst",
            is_active=False
        )
        test_db.add(inactive_user)
        test_db.commit()
        
        login_data = {
            "username": "inactive",
            "password": "testpass123"
        }
        
        response = client.post("/api/v1/auth/login", json=login_data)
        
        assert response.status_code == 401
    
    def test_get_current_user_profile(self, client: TestClient, analyst_headers):
        """Test getting current user profile."""
        response = client.get("/api/v1/auth/me", headers=analyst_headers)
        
        assert response.status_code == 200
        data = response.json()
        assert "username" in data
        assert "role" in data
        assert "email" in data
    
    def test_update_profile(self, client: TestClient, analyst_headers):
        """Test updating user profile."""
        update_data = {
            "full_name": "Updated Name",
            "email": "updated@example.com"
        }
        
        response = client.put("/api/v1/auth/me", json=update_data, headers=analyst_headers)
        
        assert response.status_code == 200
        data = response.json()
        assert data["full_name"] == "Updated Name"
        assert data["email"] == "updated@example.com"
    
    def test_change_password(self, client: TestClient, analyst_headers):
        """Test password change."""
        password_data = {
            "current_password": "testpass123",
            "new_password": "NewPass456!"
        }
        
        response = client.post("/api/v1/auth/change-password", json=password_data, headers=analyst_headers)
        
        assert response.status_code == 200
        assert response.json()["message"] == "Password changed successfully"
    
    def test_change_password_wrong_current(self, client: TestClient, analyst_headers):
        """Test password change with wrong current password."""
        password_data = {
            "current_password": "wrongpass",
            "new_password": "NewPass456!"
        }
        
        response = client.post("/api/v1/auth/change-password", json=password_data, headers=analyst_headers)
        
        assert response.status_code == 400


class TestRoleBasedAccess:
    """Test role-based access control."""
    
    def test_admin_can_access_admin_endpoints(self, client: TestClient, admin_headers):
        """Test that admins can access admin endpoints."""
        response = client.get("/api/v1/auth/users", headers=admin_headers)
        assert response.status_code == 200
    
    def test_analyst_cannot_access_admin_endpoints(self, client: TestClient, analyst_headers):
        """Test that analysts cannot access admin endpoints."""
        response = client.get("/api/v1/auth/users", headers=analyst_headers)
        assert response.status_code == 403
    
    def test_analyst_can_upload_trades(self, client: TestClient, analyst_headers):
        """Test that analysts can upload trades."""
        trade_data = {
            "trades": [{
                "execution_ts": "2024-01-15T10:30:00Z",
                "symbol": "AAPL",
                "side": "BUY",
                "quantity": 100,
                "price": 150.25,
                "broker": "IBKR",
                "trader": "john.doe"
            }]
        }
        
        response = client.post("/api/v1/trades/bulk", json=trade_data, headers=analyst_headers)
        assert response.status_code == 200
    
    def test_analyst_cannot_delete_trades(self, client: TestClient, analyst_headers, sample_trade_in_db):
        """Test that analysts cannot delete trades."""
        trade_id = sample_trade_in_db.trade_id
        
        response = client.delete(f"/api/v1/trades/{trade_id}", headers=analyst_headers)
        assert response.status_code == 403
    
    def test_admin_can_delete_trades(self, client: TestClient, admin_headers, sample_trade_in_db):
        """Test that admins can delete trades."""
        trade_id = sample_trade_in_db.trade_id
        
        response = client.delete(f"/api/v1/trades/{trade_id}", headers=admin_headers)
        assert response.status_code == 200


class TestErrorOverrides:
    """Test error override functionality."""
    
    def test_admin_can_override_error(self, client: TestClient, admin_headers, sample_ingestion_error):
        """Test that admins can override errors."""
        override_data = {
            "error_id": str(sample_ingestion_error.error_id),
            "override_reason": "Data is actually valid after manual verification",
            "corrected_data": {
                "side": "BUY",
                "quantity": 100
            }
        }
        
        response = client.post(
            f"/api/v1/admin/errors/{sample_ingestion_error.error_id}/override",
            json=override_data,
            headers=admin_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["override_reason"] == override_data["override_reason"]
        assert data["status"] == "applied"
    
    def test_analyst_cannot_override_error(self, client: TestClient, analyst_headers, sample_ingestion_error):
        """Test that analysts cannot override errors."""
        override_data = {
            "error_id": str(sample_ingestion_error.error_id),
            "override_reason": "Data is actually valid",
            "corrected_data": {"side": "BUY"}
        }
        
        response = client.post(
            f"/api/v1/admin/errors/{sample_ingestion_error.error_id}/override",
            json=override_data,
            headers=analyst_headers
        )
        
        assert response.status_code == 403
    
    def test_admin_can_revert_override(self, client: TestClient, admin_headers, sample_error_override):
        """Test that admins can revert error overrides."""
        response = client.post(
            f"/api/v1/admin/overrides/{sample_error_override.override_id}/revert",
            headers=admin_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "reverted successfully" in data["message"]
    
    def test_get_override_stats(self, client: TestClient, admin_headers):
        """Test getting override statistics."""
        response = client.get("/api/v1/admin/overrides/stats", headers=admin_headers)
        
        assert response.status_code == 200
        data = response.json()
        assert "status_breakdown" in data
        assert "top_users" in data
        assert "recent_overrides" in data


class TestAuditLogging:
    """Test audit logging functionality."""
    
    def test_login_creates_audit_log(self, client: TestClient, test_user, admin_headers):
        """Test that login creates audit log entry."""
        # First, get audit logs count
        response = client.get("/api/v1/auth/audit-logs", headers=admin_headers)
        initial_count = len(response.json())
        
        # Login
        login_data = {
            "username": test_user.username,
            "password": "testpass123"
        }
        client.post("/api/v1/auth/login", json=login_data)
        
        # Check audit logs increased
        response = client.get("/api/v1/auth/audit-logs", headers=admin_headers)
        new_count = len(response.json())
        assert new_count > initial_count
    
    def test_bulk_upload_creates_audit_log(self, client: TestClient, analyst_headers, admin_headers):
        """Test that bulk upload creates audit log entry."""
        # Upload trades
        trade_data = {
            "trades": [{
                "execution_ts": "2024-01-15T10:30:00Z",
                "symbol": "AAPL",
                "side": "BUY",
                "quantity": 100,
                "price": 150.25,
                "broker": "IBKR",
                "trader": "john.doe"
            }]
        }
        
        client.post("/api/v1/trades/bulk", json=trade_data, headers=analyst_headers)
        
        # Check audit logs
        response = client.get(
            "/api/v1/auth/audit-logs?action=bulk_upload_trades",
            headers=admin_headers
        )
        
        assert response.status_code == 200
        logs = response.json()
        assert len(logs) > 0
        assert logs[0]["action"] == "bulk_upload_trades"


class TestTokenManagement:
    """Test JWT token management."""
    
    def test_refresh_token(self, client: TestClient, test_user):
        """Test token refresh functionality."""
        # Login to get tokens
        login_data = {
            "username": test_user.username,
            "password": "testpass123"
        }
        
        response = client.post("/api/v1/auth/login", json=login_data)
        tokens = response.json()
        
        # Use refresh token
        refresh_data = {
            "refresh_token": tokens["refresh_token"]
        }
        
        response = client.post("/api/v1/auth/refresh", json=refresh_data)
        
        assert response.status_code == 200
        new_tokens = response.json()
        assert "access_token" in new_tokens
        assert new_tokens["access_token"] != tokens["access_token"]
    
    def test_expired_token_rejected(self, client: TestClient, test_user):
        """Test that expired tokens are rejected."""
        # Create expired token
        expired_token = create_access_token(
            data={"sub": test_user.username},
            expires_delta=timedelta(seconds=-1)  # Already expired
        )
        
        headers = {"Authorization": f"Bearer {expired_token}"}
        response = client.get("/api/v1/auth/me", headers=headers)
        
        assert response.status_code == 401
    
    def test_invalid_token_rejected(self, client: TestClient):
        """Test that invalid tokens are rejected."""
        headers = {"Authorization": "Bearer invalid-token"}
        response = client.get("/api/v1/auth/me", headers=headers)
        
        assert response.status_code == 401
    
    def test_missing_token_rejected(self, client: TestClient):
        """Test that requests without tokens are rejected."""
        response = client.get("/api/v1/auth/me")
        
        assert response.status_code == 403  # No authorization header


# Fixtures for authentication tests

@pytest.fixture
def test_user(test_db):
    """Create a test user."""
    user = User(
        username="testuser",
        email="test@example.com",
        hashed_password=get_password_hash("testpass123"),
        role="Analyst",
        is_active=True
    )
    test_db.add(user)
    test_db.commit()
    test_db.refresh(user)
    return user


@pytest.fixture
def admin_user(test_db):
    """Create an admin user."""
    user = User(
        username="admin",
        email="admin@example.com",
        hashed_password=get_password_hash("adminpass123"),
        role="Admin",
        is_active=True
    )
    test_db.add(user)
    test_db.commit()
    test_db.refresh(user)
    return user


@pytest.fixture
def analyst_user(test_db):
    """Create an analyst user."""
    user = User(
        username="analyst",
        email="analyst@example.com",
        hashed_password=get_password_hash("analystpass123"),
        role="Analyst",
        is_active=True
    )
    test_db.add(user)
    test_db.commit()
    test_db.refresh(user)
    return user


@pytest.fixture
def admin_headers(admin_user):
    """Create authorization headers for admin user."""
    token = create_access_token(data={"sub": admin_user.username, "role": admin_user.role})
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def analyst_headers(analyst_user):
    """Create authorization headers for analyst user."""
    token = create_access_token(data={"sub": analyst_user.username, "role": analyst_user.role})
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def sample_error_override(test_db, admin_user, sample_ingestion_error):
    """Create a sample error override."""
    from app.models import ErrorOverride
    
    override = ErrorOverride(
        error_id=sample_ingestion_error.error_id,
        user_id=admin_user.user_id,
        override_reason="Test override",
        corrected_data={"side": "BUY"},
        status="applied"
    )
    test_db.add(override)
    test_db.commit()
    test_db.refresh(override)
    return override

