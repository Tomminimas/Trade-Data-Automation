"""Pydantic schemas for API request/response models."""

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field, validator


class TradeBase(BaseModel):
    """Base trade schema with common fields."""

    execution_ts: datetime = Field(..., description="Trade execution timestamp")
    symbol: str = Field(..., min_length=1, max_length=20, description="Trading symbol")
    side: str = Field(..., description="Trade side: BUY or SELL")
    quantity: Decimal = Field(..., gt=0, description="Trade quantity (must be > 0)")
    price: Decimal = Field(..., gt=0, description="Trade price (must be > 0)")
    broker: str = Field(..., min_length=1, max_length=50, description="Broker identifier")
    trader: str = Field(..., min_length=1, max_length=100, description="Trader name")
    source_file: Optional[str] = Field(None, max_length=255, description="Source file name")

    @validator("side")
    def validate_side(cls, v: str) -> str:
        """Validate trade side."""
        if v.upper() not in ["BUY", "SELL"]:
            raise ValueError("Side must be either 'BUY' or 'SELL'")
        return v.upper()

    @validator("symbol")
    def validate_symbol(cls, v: str) -> str:
        """Validate and normalize symbol."""
        return v.upper().strip()

    @validator("broker", "trader")
    def validate_string_fields(cls, v: str) -> str:
        """Validate and normalize string fields."""
        return v.strip()


class TradeCreate(TradeBase):
    """Schema for creating a new trade."""

    pass


class TradeUpdate(BaseModel):
    """Schema for updating a trade."""

    execution_ts: Optional[datetime] = None
    symbol: Optional[str] = Field(None, min_length=1, max_length=20)
    side: Optional[str] = None
    quantity: Optional[Decimal] = Field(None, gt=0)
    price: Optional[Decimal] = Field(None, gt=0)
    broker: Optional[str] = Field(None, min_length=1, max_length=50)
    trader: Optional[str] = Field(None, min_length=1, max_length=100)
    source_file: Optional[str] = Field(None, max_length=255)

    @validator("side")
    def validate_side(cls, v: Optional[str]) -> Optional[str]:
        """Validate trade side."""
        if v is not None and v.upper() not in ["BUY", "SELL"]:
            raise ValueError("Side must be either 'BUY' or 'SELL'")
        return v.upper() if v else v

    @validator("symbol")
    def validate_symbol(cls, v: Optional[str]) -> Optional[str]:
        """Validate and normalize symbol."""
        return v.upper().strip() if v else v

    @validator("broker", "trader")
    def validate_string_fields(cls, v: Optional[str]) -> Optional[str]:
        """Validate and normalize string fields."""
        return v.strip() if v else v


class Trade(TradeBase):
    """Schema for trade response."""

    trade_id: uuid.UUID = Field(..., description="Unique trade identifier")
    ingested_at: datetime = Field(..., description="Ingestion timestamp")

    class Config:
        """Pydantic configuration."""

        from_attributes = True


class TradeBulkCreate(BaseModel):
    """Schema for bulk trade creation."""

    trades: List[TradeCreate] = Field(..., min_items=1, description="List of trades to create")

    @validator("trades")
    def validate_trades_list(cls, v: List[TradeCreate]) -> List[TradeCreate]:
        """Validate trades list."""
        if len(v) > 10000:  # Reasonable limit for bulk operations
            raise ValueError("Cannot process more than 10,000 trades in a single request")
        return v


class TradeBulkResponse(BaseModel):
    """Schema for bulk trade creation response."""

    run_id: uuid.UUID = Field(..., description="Ingestion run identifier")
    total_trades: int = Field(..., description="Total trades submitted")
    successful_trades: int = Field(..., description="Successfully processed trades")
    failed_trades: int = Field(..., description="Failed trades")
    error_rate: float = Field(..., description="Error rate as percentage")
    processing_time_seconds: float = Field(..., description="Processing time in seconds")
    errors: List[Dict[str, Any]] = Field(default_factory=list, description="List of errors")


class TradeFilters(BaseModel):
    """Schema for trade query filters."""

    symbol: Optional[str] = Field(None, description="Filter by symbol")
    side: Optional[str] = Field(None, description="Filter by side (BUY/SELL)")
    broker: Optional[str] = Field(None, description="Filter by broker")
    trader: Optional[str] = Field(None, description="Filter by trader")
    start_date: Optional[datetime] = Field(None, description="Filter trades from this date")
    end_date: Optional[datetime] = Field(None, description="Filter trades until this date")
    limit: int = Field(100, ge=1, le=1000, description="Maximum number of trades to return")
    offset: int = Field(0, ge=0, description="Number of trades to skip")

    @validator("side")
    def validate_side(cls, v: Optional[str]) -> Optional[str]:
        """Validate trade side filter."""
        if v is not None and v.upper() not in ["BUY", "SELL"]:
            raise ValueError("Side must be either 'BUY' or 'SELL'")
        return v.upper() if v else v


class TradeListResponse(BaseModel):
    """Schema for trade list response."""

    trades: List[Trade] = Field(..., description="List of trades")
    total_count: int = Field(..., description="Total number of trades matching filters")
    limit: int = Field(..., description="Applied limit")
    offset: int = Field(..., description="Applied offset")
    has_more: bool = Field(..., description="Whether there are more trades available")


class IngestionRunBase(BaseModel):
    """Base ingestion run schema."""

    status: str = Field(..., description="Run status")
    files_processed: int = Field(0, description="Number of files processed")
    rows_total: int = Field(0, description="Total rows processed")
    rows_loaded: int = Field(0, description="Successfully loaded rows")
    rows_failed: int = Field(0, description="Failed rows")
    source_files: Optional[List[str]] = Field(None, description="Source files processed")
    error_message: Optional[str] = Field(None, description="Error message if failed")


class IngestionRunCreate(IngestionRunBase):
    """Schema for creating an ingestion run."""

    pass


class IngestionRun(IngestionRunBase):
    """Schema for ingestion run response."""

    run_id: uuid.UUID = Field(..., description="Unique run identifier")
    started_at: datetime = Field(..., description="Run start timestamp")
    ended_at: Optional[datetime] = Field(None, description="Run end timestamp")
    error_rate: float = Field(..., description="Error rate as percentage")
    success_rate: float = Field(..., description="Success rate as percentage")
    duration_seconds: Optional[float] = Field(None, description="Run duration in seconds")
    throughput_rows_per_minute: Optional[float] = Field(
        None, description="Throughput in rows per minute"
    )

    class Config:
        """Pydantic configuration."""

        from_attributes = True


class IngestionErrorBase(BaseModel):
    """Base ingestion error schema."""

    row_number: Optional[int] = Field(None, description="Row number where error occurred")
    column: Optional[str] = Field(None, description="Column name where error occurred")
    message: str = Field(..., description="Error message")
    error_type: str = Field(..., description="Error type")
    raw_payload: Optional[Dict[str, Any]] = Field(None, description="Raw row data")


class IngestionError(IngestionErrorBase):
    """Schema for ingestion error response."""

    error_id: uuid.UUID = Field(..., description="Unique error identifier")
    run_id: uuid.UUID = Field(..., description="Associated run identifier")
    created_at: datetime = Field(..., description="Error creation timestamp")

    class Config:
        """Pydantic configuration."""

        from_attributes = True


class KPIDaily(BaseModel):
    """Schema for daily KPI data."""

    date: datetime = Field(..., description="Date")
    total_trades: int = Field(..., description="Total trades processed")
    total_runs: int = Field(..., description="Total ingestion runs")
    avg_error_rate: float = Field(..., description="Average error rate")
    avg_throughput: float = Field(..., description="Average throughput (rows/min)")
    total_volume: Decimal = Field(..., description="Total trade volume")
    unique_symbols: int = Field(..., description="Number of unique symbols traded")
    unique_traders: int = Field(..., description="Number of unique traders")


class KPIFilters(BaseModel):
    """Schema for KPI query filters."""

    start_date: Optional[datetime] = Field(None, description="Start date for KPI calculation")
    end_date: Optional[datetime] = Field(None, description="End date for KPI calculation")
    broker: Optional[str] = Field(None, description="Filter by broker")
    trader: Optional[str] = Field(None, description="Filter by trader")


class HealthCheck(BaseModel):
    """Schema for health check response."""

    status: str = Field(..., description="Service status")
    timestamp: datetime = Field(..., description="Check timestamp")
    version: str = Field(..., description="Application version")
    database_status: str = Field(..., description="Database connection status")
    uptime_seconds: float = Field(..., description="Service uptime in seconds")


class ErrorResponse(BaseModel):
    """Schema for error responses."""

    error: str = Field(..., description="Error message")
    detail: Optional[str] = Field(None, description="Detailed error information")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Error timestamp")
    request_id: Optional[str] = Field(None, description="Request identifier for tracking")


# Authentication Schemas

class UserBase(BaseModel):
    """Base user schema."""
    
    username: str = Field(..., min_length=3, max_length=50, description="Username")
    email: str = Field(..., description="Email address")
    full_name: Optional[str] = Field(None, max_length=100, description="Full name")
    role: str = Field(default="Analyst", description="User role")
    
    @validator("role")
    def validate_role(cls, v: str) -> str:
        """Validate user role."""
        if v not in ["Analyst", "Admin"]:
            raise ValueError("Role must be either 'Analyst' or 'Admin'")
        return v


class UserCreate(UserBase):
    """Schema for creating a new user."""
    
    password: str = Field(..., min_length=8, description="Password (minimum 8 characters)")
    
    @validator("password")
    def validate_password(cls, v: str) -> str:
        """Validate password strength."""
        if len(v) < 8:
            raise ValueError("Password must be at least 8 characters long")
        if not any(c.isupper() for c in v):
            raise ValueError("Password must contain at least one uppercase letter")
        if not any(c.islower() for c in v):
            raise ValueError("Password must contain at least one lowercase letter")
        if not any(c.isdigit() for c in v):
            raise ValueError("Password must contain at least one digit")
        return v


class UserUpdate(BaseModel):
    """Schema for updating user information."""
    
    email: Optional[str] = Field(None, description="Email address")
    full_name: Optional[str] = Field(None, max_length=100, description="Full name")
    role: Optional[str] = Field(None, description="User role")
    is_active: Optional[bool] = Field(None, description="Whether user is active")
    
    @validator("role")
    def validate_role(cls, v: Optional[str]) -> Optional[str]:
        """Validate user role."""
        if v is not None and v not in ["Analyst", "Admin"]:
            raise ValueError("Role must be either 'Analyst' or 'Admin'")
        return v


class User(UserBase):
    """Schema for user response."""
    
    user_id: int = Field(..., description="User ID")
    is_active: bool = Field(..., description="Whether user is active")
    is_verified: bool = Field(..., description="Whether user is verified")
    created_at: datetime = Field(..., description="Account creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")
    last_login: Optional[datetime] = Field(None, description="Last login timestamp")
    
    class Config:
        """Pydantic configuration."""
        from_attributes = True


class UserLogin(BaseModel):
    """Schema for user login."""
    
    username: str = Field(..., description="Username")
    password: str = Field(..., description="Password")


class Token(BaseModel):
    """Schema for authentication token."""
    
    access_token: str = Field(..., description="JWT access token")
    refresh_token: str = Field(..., description="JWT refresh token")
    token_type: str = Field(default="bearer", description="Token type")
    expires_in: int = Field(..., description="Token expiration time in seconds")


class TokenRefresh(BaseModel):
    """Schema for token refresh."""
    
    refresh_token: str = Field(..., description="Refresh token")


class PasswordChange(BaseModel):
    """Schema for password change."""
    
    current_password: str = Field(..., description="Current password")
    new_password: str = Field(..., min_length=8, description="New password")
    
    @validator("new_password")
    def validate_password(cls, v: str) -> str:
        """Validate password strength."""
        if len(v) < 8:
            raise ValueError("Password must be at least 8 characters long")
        if not any(c.isupper() for c in v):
            raise ValueError("Password must contain at least one uppercase letter")
        if not any(c.islower() for c in v):
            raise ValueError("Password must contain at least one lowercase letter")
        if not any(c.isdigit() for c in v):
            raise ValueError("Password must contain at least one digit")
        return v


# Error Override Schemas

class ErrorOverrideBase(BaseModel):
    """Base error override schema."""
    
    override_reason: str = Field(..., description="Reason for overriding the error")
    corrected_data: Optional[Dict[str, Any]] = Field(None, description="Corrected data values")


class ErrorOverrideCreate(ErrorOverrideBase):
    """Schema for creating an error override."""
    
    error_id: uuid.UUID = Field(..., description="ID of the error to override")


class ErrorOverride(ErrorOverrideBase):
    """Schema for error override response."""
    
    override_id: uuid.UUID = Field(..., description="Override ID")
    error_id: uuid.UUID = Field(..., description="Original error ID")
    user_id: Optional[int] = Field(None, description="User who created the override")
    status: str = Field(..., description="Override status")
    created_at: datetime = Field(..., description="Creation timestamp")
    applied_at: Optional[datetime] = Field(None, description="Application timestamp")
    
    class Config:
        """Pydantic configuration."""
        from_attributes = True


# Audit Log Schemas

class AuditLogBase(BaseModel):
    """Base audit log schema."""
    
    action: str = Field(..., description="Action performed")
    resource_type: str = Field(..., description="Type of resource affected")
    resource_id: Optional[str] = Field(None, description="ID of affected resource")
    details: Optional[Dict[str, Any]] = Field(None, description="Additional details")


class AuditLog(AuditLogBase):
    """Schema for audit log response."""
    
    log_id: uuid.UUID = Field(..., description="Audit log ID")
    user_id: Optional[int] = Field(None, description="User who performed the action")
    ip_address: Optional[str] = Field(None, description="IP address")
    user_agent: Optional[str] = Field(None, description="User agent")
    timestamp: datetime = Field(..., description="Action timestamp")
    
    class Config:
        """Pydantic configuration."""
        from_attributes = True


class UserProfile(BaseModel):
    """Schema for user profile information."""
    
    user_id: int = Field(..., description="User ID")
    username: str = Field(..., description="Username")
    email: str = Field(..., description="Email address")
    full_name: Optional[str] = Field(None, description="Full name")
    role: str = Field(..., description="User role")
    is_active: bool = Field(..., description="Whether user is active")
    created_at: datetime = Field(..., description="Account creation timestamp")
    last_login: Optional[datetime] = Field(None, description="Last login timestamp")
    
    class Config:
        """Pydantic configuration."""
        from_attributes = True
