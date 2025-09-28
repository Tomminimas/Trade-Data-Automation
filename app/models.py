"""SQLAlchemy database models."""

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Optional

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    JSON,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

Base = declarative_base()


class User(Base):
    """User model for authentication and authorization."""

    __tablename__ = "users"

    # Primary key
    user_id = Column(
        Integer,
        primary_key=True,
        index=True,
        comment="Unique user identifier"
    )

    # User credentials
    username = Column(
        String(50),
        unique=True,
        nullable=False,
        index=True,
        comment="Unique username for login"
    )
    email = Column(
        String(100),
        unique=True,
        nullable=False,
        index=True,
        comment="User email address"
    )
    hashed_password = Column(
        String(255),
        nullable=False,
        comment="Bcrypt hashed password"
    )

    # User profile
    full_name = Column(
        String(100),
        nullable=True,
        comment="User's full name"
    )
    role = Column(
        String(20),
        nullable=False,
        default="Analyst",
        comment="User role: Analyst or Admin"
    )

    # User status
    is_active = Column(
        Boolean,
        default=True,
        nullable=False,
        comment="Whether user account is active"
    )
    is_verified = Column(
        Boolean,
        default=False,
        nullable=False,
        comment="Whether user email is verified"
    )

    # Timestamps
    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
        comment="Account creation timestamp"
    )
    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
        comment="Last account update timestamp"
    )
    last_login = Column(
        DateTime(timezone=True),
        nullable=True,
        comment="Last login timestamp"
    )

    # Relationships
    audit_logs = relationship("AuditLog", back_populates="user")
    error_overrides = relationship("ErrorOverride", back_populates="user")

    # Constraints
    __table_args__ = (
        Index("idx_users_username", "username"),
        Index("idx_users_email", "email"),
        Index("idx_users_role", "role"),
        Index("idx_users_is_active", "is_active"),
    )

    def __repr__(self) -> str:
        """String representation of User."""
        return f"<User(id={self.user_id}, username={self.username}, role={self.role})>"

    @property
    def is_admin(self) -> bool:
        """Check if user has admin role."""
        return self.role == "Admin"

    @property
    def is_analyst(self) -> bool:
        """Check if user has analyst role."""
        return self.role == "Analyst"


class AuditLog(Base):
    """Audit log for tracking user actions."""

    __tablename__ = "audit_logs"

    # Primary key
    log_id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        index=True,
        comment="Unique audit log identifier"
    )

    # Foreign key to user
    user_id = Column(
        Integer,
        ForeignKey("users.user_id", ondelete="SET NULL"),
        nullable=True,
        index=True,
        comment="User who performed the action"
    )

    # Action details
    action = Column(
        String(100),
        nullable=False,
        comment="Action performed (e.g., 'upload_trades', 'override_error')"
    )
    resource_type = Column(
        String(50),
        nullable=False,
        comment="Type of resource affected (e.g., 'trade', 'ingestion_run')"
    )
    resource_id = Column(
        String(100),
        nullable=True,
        comment="ID of the affected resource"
    )
    details = Column(
        JSON,
        nullable=True,
        comment="Additional action details in JSON format"
    )

    # Request metadata
    ip_address = Column(
        String(45),
        nullable=True,
        comment="IP address of the user"
    )
    user_agent = Column(
        String(500),
        nullable=True,
        comment="User agent string"
    )

    # Timestamps
    timestamp = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
        index=True,
        comment="When the action was performed"
    )

    # Relationships
    user = relationship("User", back_populates="audit_logs")

    # Constraints
    __table_args__ = (
        Index("idx_audit_logs_user_id", "user_id"),
        Index("idx_audit_logs_action", "action"),
        Index("idx_audit_logs_timestamp", "timestamp"),
        Index("idx_audit_logs_resource", "resource_type", "resource_id"),
    )

    def __repr__(self) -> str:
        """String representation of AuditLog."""
        return f"<AuditLog(id={self.log_id}, action={self.action}, user_id={self.user_id})>"


class ErrorOverride(Base):
    """Error override records for admin actions."""

    __tablename__ = "error_overrides"

    # Primary key
    override_id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        index=True,
        comment="Unique error override identifier"
    )

    # Foreign keys
    error_id = Column(
        UUID(as_uuid=True),
        ForeignKey("ingestion_errors.error_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="Original error that was overridden"
    )
    user_id = Column(
        Integer,
        ForeignKey("users.user_id", ondelete="SET NULL"),
        nullable=True,
        index=True,
        comment="Admin user who performed the override"
    )

    # Override details
    override_reason = Column(
        Text,
        nullable=False,
        comment="Reason for overriding the error"
    )
    corrected_data = Column(
        JSON,
        nullable=True,
        comment="Corrected data values in JSON format"
    )
    status = Column(
        String(20),
        nullable=False,
        default="applied",
        comment="Override status: applied, reverted"
    )

    # Timestamps
    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
        comment="When the override was created"
    )
    applied_at = Column(
        DateTime(timezone=True),
        nullable=True,
        comment="When the override was applied"
    )

    # Relationships
    user = relationship("User", back_populates="error_overrides")
    ingestion_error = relationship("IngestionError", back_populates="overrides")

    # Constraints
    __table_args__ = (
        Index("idx_error_overrides_error_id", "error_id"),
        Index("idx_error_overrides_user_id", "user_id"),
        Index("idx_error_overrides_created_at", "created_at"),
    )

    def __repr__(self) -> str:
        """String representation of ErrorOverride."""
        return f"<ErrorOverride(id={self.override_id}, error_id={self.error_id}, status={self.status})>"


class Trade(Base):
    """Trade data model."""

    __tablename__ = "trades"

    # Primary key
    trade_id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        index=True,
        comment="Unique trade identifier"
    )

    # Trade execution details
    execution_ts = Column(
        DateTime(timezone=True),
        nullable=False,
        index=True,
        comment="Trade execution timestamp with timezone"
    )
    symbol = Column(
        String(20),
        nullable=False,
        index=True,
        comment="Trading symbol (e.g., AAPL, MSFT)"
    )
    side = Column(
        String(4),
        nullable=False,
        comment="Trade side: BUY or SELL"
    )
    quantity = Column(
        Numeric(20, 6),
        nullable=False,
        comment="Trade quantity (must be > 0)"
    )
    price = Column(
        Numeric(20, 6),
        nullable=False,
        comment="Trade price (must be > 0)"
    )

    # Additional trade metadata
    broker = Column(
        String(50),
        nullable=False,
        index=True,
        comment="Broker identifier"
    )
    trader = Column(
        String(100),
        nullable=False,
        index=True,
        comment="Trader name or identifier"
    )
    source_file = Column(
        String(255),
        nullable=True,
        comment="Source file name for this trade"
    )

    # Audit fields
    ingested_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
        comment="Timestamp when trade was ingested"
    )

    # Relationships can be added here if needed

    # Constraints
    __table_args__ = (
        # Unique constraint to prevent duplicate trades
        UniqueConstraint(
            "execution_ts",
            "symbol",
            "side",
            "quantity",
            "price",
            "broker",
            name="uq_trade_unique_combination"
        ),
        # Index for common queries
        Index("idx_trades_execution_symbol", "execution_ts", "symbol"),
        Index("idx_trades_trader_broker", "trader", "broker"),
        Index("idx_trades_ingested_at", "ingested_at"),
    )

    def __repr__(self) -> str:
        """String representation of Trade."""
        return (
            f"<Trade(id={self.trade_id}, symbol={self.symbol}, "
            f"side={self.side}, quantity={self.quantity}, price={self.price})>"
        )


class IngestionRun(Base):
    """Ingestion run tracking model."""

    __tablename__ = "ingestion_runs"

    # Primary key
    run_id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        index=True,
        comment="Unique ingestion run identifier"
    )

    # Run timing
    started_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        comment="Run start timestamp"
    )
    ended_at = Column(
        DateTime(timezone=True),
        nullable=True,
        comment="Run end timestamp"
    )

    # Run statistics
    files_processed = Column(
        Integer,
        nullable=False,
        default=0,
        comment="Number of files processed"
    )
    rows_total = Column(
        Integer,
        nullable=False,
        default=0,
        comment="Total rows processed"
    )
    rows_loaded = Column(
        Integer,
        nullable=False,
        default=0,
        comment="Successfully loaded rows"
    )
    rows_failed = Column(
        Integer,
        nullable=False,
        default=0,
        comment="Failed rows"
    )

    # Run metadata
    status = Column(
        String(20),
        nullable=False,
        default="running",
        comment="Run status: running, completed, failed"
    )
    error_message = Column(
        Text,
        nullable=True,
        comment="Error message if run failed"
    )
    source_files = Column(
        JSON,
        nullable=True,
        comment="List of source files processed"
    )

    # Relationships - trades can be linked via queries if needed
    errors = relationship(
        "IngestionError",
        back_populates="ingestion_run",
        cascade="all, delete-orphan"
    )

    # Constraints
    __table_args__ = (
        Index("idx_ingestion_runs_started_at", "started_at"),
        Index("idx_ingestion_runs_status", "status"),
    )

    @property
    def error_rate(self) -> float:
        """Calculate error rate as percentage."""
        if self.rows_total == 0:
            return 0.0
        return (self.rows_failed / self.rows_total) * 100

    @property
    def success_rate(self) -> float:
        """Calculate success rate as percentage."""
        return 100.0 - self.error_rate

    @property
    def duration_seconds(self) -> Optional[float]:
        """Calculate run duration in seconds."""
        if self.ended_at and self.started_at:
            return (self.ended_at - self.started_at).total_seconds()
        return None

    @property
    def throughput_rows_per_minute(self) -> Optional[float]:
        """Calculate throughput in rows per minute."""
        duration = self.duration_seconds
        if duration and duration > 0:
            return (self.rows_loaded / duration) * 60
        return None

    def __repr__(self) -> str:
        """String representation of IngestionRun."""
        return (
            f"<IngestionRun(id={self.run_id}, status={self.status}, "
            f"rows_loaded={self.rows_loaded}, rows_failed={self.rows_failed})>"
        )


class IngestionError(Base):
    """Ingestion error tracking model."""

    __tablename__ = "ingestion_errors"

    # Primary key
    error_id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        index=True,
        comment="Unique error identifier"
    )

    # Foreign key to ingestion run
    run_id = Column(
        UUID(as_uuid=True),
        ForeignKey("ingestion_runs.run_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="Associated ingestion run ID"
    )

    # Error details
    row_number = Column(
        Integer,
        nullable=True,
        comment="Row number where error occurred"
    )
    column = Column(
        String(100),
        nullable=True,
        comment="Column name where error occurred"
    )
    message = Column(
        Text,
        nullable=False,
        comment="Error message"
    )
    error_type = Column(
        String(50),
        nullable=False,
        comment="Error type (validation, transformation, etc.)"
    )
    raw_payload = Column(
        JSON,
        nullable=True,
        comment="Raw row data that caused the error"
    )

    # Error metadata
    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
        comment="Error creation timestamp"
    )

    # Relationships
    ingestion_run = relationship(
        "IngestionRun",
        back_populates="errors"
    )
    overrides = relationship(
        "ErrorOverride",
        back_populates="ingestion_error",
        cascade="all, delete-orphan"
    )

    # Constraints
    __table_args__ = (
        Index("idx_ingestion_errors_run_id", "run_id"),
        Index("idx_ingestion_errors_type", "error_type"),
        Index("idx_ingestion_errors_created_at", "created_at"),
    )

    def __repr__(self) -> str:
        """String representation of IngestionError."""
        return (
            f"<IngestionError(id={self.error_id}, type={self.error_type}, "
            f"message={self.message[:50]}...)>"
        )
