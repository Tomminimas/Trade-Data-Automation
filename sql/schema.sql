-- Trade Data Automation System - Database Schema
-- This file contains the complete database schema including tables, indexes, and constraints

-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Create custom types
DO $$ BEGIN
    CREATE TYPE trade_side AS ENUM ('BUY', 'SELL');
EXCEPTION
    WHEN duplicate_object THEN null;
END $$;

DO $$ BEGIN
    CREATE TYPE run_status AS ENUM ('running', 'completed', 'failed', 'cancelled');
EXCEPTION
    WHEN duplicate_object THEN null;
END $$;

DO $$ BEGIN
    CREATE TYPE error_type AS ENUM ('validation', 'transformation', 'database', 'system');
EXCEPTION
    WHEN duplicate_object THEN null;
END $$;

DO $$ BEGIN
    CREATE TYPE user_role AS ENUM ('Analyst', 'Admin');
EXCEPTION
    WHEN duplicate_object THEN null;
END $$;

-- Users table
CREATE TABLE IF NOT EXISTS users (
    user_id SERIAL PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    hashed_password VARCHAR(255) NOT NULL,
    full_name VARCHAR(100),
    role user_role NOT NULL DEFAULT 'Analyst',
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    is_verified BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    last_login TIMESTAMP WITH TIME ZONE
);

-- Trades table
CREATE TABLE IF NOT EXISTS trades (
    trade_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    execution_ts TIMESTAMP WITH TIME ZONE NOT NULL,
    symbol VARCHAR(20) NOT NULL,
    side trade_side NOT NULL,
    quantity NUMERIC(20,6) NOT NULL CHECK (quantity > 0),
    price NUMERIC(20,6) NOT NULL CHECK (price > 0),
    broker VARCHAR(50) NOT NULL,
    trader VARCHAR(100) NOT NULL,
    source_file VARCHAR(255),
    ingested_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    
    -- Constraints
    CONSTRAINT uq_trade_unique_combination UNIQUE (execution_ts, symbol, side, quantity, price, broker)
);

-- Ingestion runs table
CREATE TABLE IF NOT EXISTS ingestion_runs (
    run_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    started_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    ended_at TIMESTAMP WITH TIME ZONE,
    status run_status NOT NULL DEFAULT 'running',
    files_processed INTEGER NOT NULL DEFAULT 0,
    rows_total INTEGER NOT NULL DEFAULT 0,
    rows_loaded INTEGER NOT NULL DEFAULT 0,
    rows_failed INTEGER NOT NULL DEFAULT 0,
    error_message TEXT,
    source_files JSONB,
    
    -- Constraints
    CONSTRAINT chk_ingestion_run_counts CHECK (rows_total >= 0 AND rows_loaded >= 0 AND rows_failed >= 0),
    CONSTRAINT chk_ingestion_run_total CHECK (rows_total = rows_loaded + rows_failed)
);

-- Ingestion errors table
CREATE TABLE IF NOT EXISTS ingestion_errors (
    error_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    run_id UUID NOT NULL REFERENCES ingestion_runs(run_id) ON DELETE CASCADE,
    row_number INTEGER,
    column VARCHAR(100),
    message TEXT NOT NULL,
    error_type error_type NOT NULL,
    raw_payload JSONB,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);

-- Audit logs table
CREATE TABLE IF NOT EXISTS audit_logs (
    log_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id INTEGER REFERENCES users(user_id) ON DELETE SET NULL,
    action VARCHAR(100) NOT NULL,
    resource_type VARCHAR(50) NOT NULL,
    resource_id VARCHAR(100),
    details JSONB,
    ip_address VARCHAR(45),
    user_agent VARCHAR(500),
    timestamp TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);

-- Error overrides table
CREATE TABLE IF NOT EXISTS error_overrides (
    override_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    error_id UUID NOT NULL REFERENCES ingestion_errors(error_id) ON DELETE CASCADE,
    user_id INTEGER REFERENCES users(user_id) ON DELETE SET NULL,
    override_reason TEXT NOT NULL,
    corrected_data JSONB,
    status VARCHAR(20) NOT NULL DEFAULT 'applied',
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    applied_at TIMESTAMP WITH TIME ZONE
);

-- Create indexes for performance

-- Users table indexes
CREATE INDEX IF NOT EXISTS idx_users_username ON users(username);
CREATE INDEX IF NOT EXISTS idx_users_email ON users(email);
CREATE INDEX IF NOT EXISTS idx_users_role ON users(role);
CREATE INDEX IF NOT EXISTS idx_users_is_active ON users(is_active);

-- Trades table indexes
CREATE INDEX IF NOT EXISTS idx_trades_execution_ts ON trades(execution_ts);
CREATE INDEX IF NOT EXISTS idx_trades_symbol ON trades(symbol);
CREATE INDEX IF NOT EXISTS idx_trades_broker ON trades(broker);
CREATE INDEX IF NOT EXISTS idx_trades_trader ON trades(trader);
CREATE INDEX IF NOT EXISTS idx_trades_ingested_at ON trades(ingested_at);
CREATE INDEX IF NOT EXISTS idx_trades_execution_symbol ON trades(execution_ts, symbol);
CREATE INDEX IF NOT EXISTS idx_trades_trader_broker ON trades(trader, broker);

-- Ingestion runs table indexes
CREATE INDEX IF NOT EXISTS idx_ingestion_runs_started_at ON ingestion_runs(started_at);
CREATE INDEX IF NOT EXISTS idx_ingestion_runs_status ON ingestion_runs(status);
CREATE INDEX IF NOT EXISTS idx_ingestion_runs_ended_at ON ingestion_runs(ended_at);

-- Ingestion errors table indexes
CREATE INDEX IF NOT EXISTS idx_ingestion_errors_run_id ON ingestion_errors(run_id);
CREATE INDEX IF NOT EXISTS idx_ingestion_errors_type ON ingestion_errors(error_type);
CREATE INDEX IF NOT EXISTS idx_ingestion_errors_created_at ON ingestion_errors(created_at);

-- Audit logs table indexes
CREATE INDEX IF NOT EXISTS idx_audit_logs_user_id ON audit_logs(user_id);
CREATE INDEX IF NOT EXISTS idx_audit_logs_action ON audit_logs(action);
CREATE INDEX IF NOT EXISTS idx_audit_logs_timestamp ON audit_logs(timestamp);
CREATE INDEX IF NOT EXISTS idx_audit_logs_resource ON audit_logs(resource_type, resource_id);

-- Error overrides table indexes
CREATE INDEX IF NOT EXISTS idx_error_overrides_error_id ON error_overrides(error_id);
CREATE INDEX IF NOT EXISTS idx_error_overrides_user_id ON error_overrides(user_id);
CREATE INDEX IF NOT EXISTS idx_error_overrides_created_at ON error_overrides(created_at);

-- Create partial indexes for better performance
CREATE INDEX IF NOT EXISTS idx_trades_recent ON trades(execution_ts) WHERE execution_ts >= NOW() - INTERVAL '30 days';
CREATE INDEX IF NOT EXISTS idx_ingestion_runs_recent ON ingestion_runs(started_at) WHERE started_at >= NOW() - INTERVAL '7 days';

-- Create function to update ingestion run statistics
CREATE OR REPLACE FUNCTION update_ingestion_run_stats()
RETURNS TRIGGER AS $$
BEGIN
    -- Update the ingestion run statistics when a trade is inserted
    IF TG_OP = 'INSERT' THEN
        UPDATE ingestion_runs 
        SET rows_loaded = rows_loaded + 1,
            rows_total = rows_total + 1
        WHERE run_id = NEW.ingestion_run_id;
        RETURN NEW;
    ELSIF TG_OP = 'DELETE' THEN
        UPDATE ingestion_runs 
        SET rows_loaded = rows_loaded - 1,
            rows_total = rows_total - 1
        WHERE run_id = OLD.ingestion_run_id;
        RETURN OLD;
    END IF;
    RETURN NULL;
END;
$$ LANGUAGE plpgsql;

-- Create trigger for automatic statistics updates
-- Note: This assumes we add an ingestion_run_id column to trades table
-- DROP TRIGGER IF EXISTS trigger_update_ingestion_stats ON trades;
-- CREATE TRIGGER trigger_update_ingestion_stats
--     AFTER INSERT OR DELETE ON trades
--     FOR EACH ROW EXECUTE FUNCTION update_ingestion_run_stats();

-- Create function to calculate error rate
CREATE OR REPLACE FUNCTION calculate_error_rate(rows_total INTEGER, rows_failed INTEGER)
RETURNS NUMERIC AS $$
BEGIN
    IF rows_total = 0 THEN
        RETURN 0;
    END IF;
    RETURN ROUND((rows_failed::NUMERIC / rows_total::NUMERIC) * 100, 2);
END;
$$ LANGUAGE plpgsql;

-- Create function to calculate throughput
CREATE OR REPLACE FUNCTION calculate_throughput(rows_loaded INTEGER, duration_seconds NUMERIC)
RETURNS NUMERIC AS $$
BEGIN
    IF duration_seconds IS NULL OR duration_seconds <= 0 THEN
        RETURN NULL;
    END IF;
    RETURN ROUND((rows_loaded::NUMERIC / duration_seconds) * 60, 2);
END;
$$ LANGUAGE plpgsql;

-- Create view for daily KPIs
CREATE OR REPLACE VIEW kpi_daily AS
SELECT 
    DATE(execution_ts) as date,
    COUNT(*) as total_trades,
    COUNT(DISTINCT ir.run_id) as total_runs,
    ROUND(AVG(calculate_error_rate(ir.rows_total, ir.rows_failed)), 2) as avg_error_rate,
    ROUND(AVG(calculate_throughput(ir.rows_loaded, EXTRACT(EPOCH FROM (ir.ended_at - ir.started_at)))), 2) as avg_throughput,
    SUM(quantity * price) as total_volume,
    COUNT(DISTINCT symbol) as unique_symbols,
    COUNT(DISTINCT trader) as unique_traders
FROM trades t
LEFT JOIN ingestion_runs ir ON t.ingested_at::date = ir.started_at::date
WHERE execution_ts >= CURRENT_DATE - INTERVAL '30 days'
GROUP BY DATE(execution_ts)
ORDER BY date DESC;

-- Create view for ingestion run summary
CREATE OR REPLACE VIEW ingestion_run_summary AS
SELECT 
    ir.run_id,
    ir.started_at,
    ir.ended_at,
    ir.status,
    ir.files_processed,
    ir.rows_total,
    ir.rows_loaded,
    ir.rows_failed,
    calculate_error_rate(ir.rows_total, ir.rows_failed) as error_rate,
    calculate_throughput(ir.rows_loaded, EXTRACT(EPOCH FROM (ir.ended_at - ir.started_at))) as throughput_rows_per_minute,
    EXTRACT(EPOCH FROM (ir.ended_at - ir.started_at)) as duration_seconds,
    ir.error_message,
    ir.source_files
FROM ingestion_runs ir
ORDER BY ir.started_at DESC;

-- Create view for error analysis
CREATE OR REPLACE VIEW error_analysis AS
SELECT 
    ie.error_type,
    ie.column,
    COUNT(*) as error_count,
    COUNT(DISTINCT ie.run_id) as affected_runs,
    ROUND(AVG(ie.row_number), 0) as avg_row_number,
    MIN(ie.created_at) as first_occurrence,
    MAX(ie.created_at) as last_occurrence
FROM ingestion_errors ie
GROUP BY ie.error_type, ie.column
ORDER BY error_count DESC;

-- Grant permissions (adjust as needed for your environment)
-- GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO trade_app_user;
-- GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO trade_app_user;
-- GRANT EXECUTE ON ALL FUNCTIONS IN SCHEMA public TO trade_app_user;

-- Add comments for documentation
COMMENT ON TABLE trades IS 'Main table storing trade execution data';
COMMENT ON TABLE ingestion_runs IS 'Tracks ETL pipeline execution runs and statistics';
COMMENT ON TABLE ingestion_errors IS 'Stores detailed error information from failed data processing';

COMMENT ON COLUMN trades.trade_id IS 'Unique identifier for each trade';
COMMENT ON COLUMN trades.execution_ts IS 'When the trade was executed (with timezone)';
COMMENT ON COLUMN trades.symbol IS 'Trading symbol (e.g., AAPL, MSFT)';
COMMENT ON COLUMN trades.side IS 'Trade direction: BUY or SELL';
COMMENT ON COLUMN trades.quantity IS 'Number of shares/units traded';
COMMENT ON COLUMN trades.price IS 'Price per share/unit';
COMMENT ON COLUMN trades.broker IS 'Broker identifier';
COMMENT ON COLUMN trades.trader IS 'Trader name or identifier';
COMMENT ON COLUMN trades.source_file IS 'Original file name where trade data came from';
COMMENT ON COLUMN trades.ingested_at IS 'When this record was inserted into the database';

COMMENT ON COLUMN ingestion_runs.run_id IS 'Unique identifier for each ingestion run';
COMMENT ON COLUMN ingestion_runs.started_at IS 'When the ingestion process started';
COMMENT ON COLUMN ingestion_runs.ended_at IS 'When the ingestion process completed';
COMMENT ON COLUMN ingestion_runs.status IS 'Current status of the ingestion run';
COMMENT ON COLUMN ingestion_runs.files_processed IS 'Number of files processed in this run';
COMMENT ON COLUMN ingestion_runs.rows_total IS 'Total number of rows processed';
COMMENT ON COLUMN ingestion_runs.rows_loaded IS 'Number of rows successfully loaded';
COMMENT ON COLUMN ingestion_runs.rows_failed IS 'Number of rows that failed processing';
COMMENT ON COLUMN ingestion_runs.error_message IS 'Error message if the run failed';
COMMENT ON COLUMN ingestion_runs.source_files IS 'JSON array of source file names';

COMMENT ON COLUMN ingestion_errors.error_id IS 'Unique identifier for each error';
COMMENT ON COLUMN ingestion_errors.run_id IS 'Reference to the ingestion run that produced this error';
COMMENT ON COLUMN ingestion_errors.row_number IS 'Row number in the source file where error occurred';
COMMENT ON COLUMN ingestion_errors.column IS 'Column name where error occurred';
COMMENT ON COLUMN ingestion_errors.message IS 'Detailed error message';
COMMENT ON COLUMN ingestion_errors.error_type IS 'Category of error (validation, transformation, etc.)';
COMMENT ON COLUMN ingestion_errors.raw_payload IS 'Original row data that caused the error';
COMMENT ON COLUMN ingestion_errors.created_at IS 'When this error record was created';
