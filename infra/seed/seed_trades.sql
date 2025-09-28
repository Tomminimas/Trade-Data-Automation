-- Seed data for Trade Data Automation System
-- This file contains sample trade data for testing and demonstration

-- Insert default users
-- Password for both users is: AdminPass123! (hashed with bcrypt)
INSERT INTO users (username, email, hashed_password, full_name, role, is_active, is_verified) VALUES 
    ('admin', 'admin@trade-data.com', '$2b$12$LQv3c1yqBw2fnfZs6NG1.OdB1KX1QgWLZKJYd8GlJ2MzQzQ.7tMKG', 'System Administrator', 'Admin', TRUE, TRUE),
    ('analyst', 'analyst@trade-data.com', '$2b$12$LQv3c1yqBw2fnfZs6NG1.OdB1KX1QgWLZKJYd8GlJ2MzQzQ.7tMKG', 'Trade Analyst', 'Analyst', TRUE, TRUE)
ON CONFLICT (username) DO NOTHING;

-- Insert sample trades
INSERT INTO trades (
    execution_ts, symbol, side, quantity, price, broker, trader, source_file
) VALUES 
    -- AAPL trades
    ('2024-01-15 09:30:00+00', 'AAPL', 'BUY', 100, 150.25, 'IBKR', 'john.doe', 'sample_trades.csv'),
    ('2024-01-15 10:15:00+00', 'AAPL', 'SELL', 50, 151.00, 'IBKR', 'jane.smith', 'sample_trades.csv'),
    ('2024-01-15 11:30:00+00', 'AAPL', 'BUY', 200, 149.75, 'SCHWAB', 'mike.wilson', 'sample_trades.csv'),
    
    -- MSFT trades
    ('2024-01-15 09:45:00+00', 'MSFT', 'BUY', 75, 380.50, 'IBKR', 'john.doe', 'sample_trades.csv'),
    ('2024-01-15 10:30:00+00', 'MSFT', 'SELL', 25, 382.00, 'SCHWAB', 'sarah.jones', 'sample_trades.csv'),
    ('2024-01-15 14:15:00+00', 'MSFT', 'BUY', 150, 378.25, 'FIDELITY', 'alex.brown', 'sample_trades.csv'),
    
    -- GOOGL trades
    ('2024-01-15 10:00:00+00', 'GOOGL', 'BUY', 10, 142.50, 'IBKR', 'jane.smith', 'sample_trades.csv'),
    ('2024-01-15 11:45:00+00', 'GOOGL', 'SELL', 5, 143.25, 'SCHWAB', 'mike.wilson', 'sample_trades.csv'),
    ('2024-01-15 15:30:00+00', 'GOOGL', 'BUY', 20, 141.75, 'FIDELITY', 'sarah.jones', 'sample_trades.csv'),
    
    -- TSLA trades
    ('2024-01-15 09:15:00+00', 'TSLA', 'BUY', 25, 240.00, 'IBKR', 'alex.brown', 'sample_trades.csv'),
    ('2024-01-15 12:00:00+00', 'TSLA', 'SELL', 15, 245.50, 'SCHWAB', 'john.doe', 'sample_trades.csv'),
    ('2024-01-15 16:00:00+00', 'TSLA', 'BUY', 30, 238.75, 'FIDELITY', 'jane.smith', 'sample_trades.csv'),
    
    -- AMZN trades
    ('2024-01-15 10:45:00+00', 'AMZN', 'BUY', 15, 155.25, 'IBKR', 'mike.wilson', 'sample_trades.csv'),
    ('2024-01-15 13:30:00+00', 'AMZN', 'SELL', 10, 157.00, 'SCHWAB', 'sarah.jones', 'sample_trades.csv'),
    ('2024-01-15 15:45:00+00', 'AMZN', 'BUY', 20, 154.50, 'FIDELITY', 'alex.brown', 'sample_trades.csv'),
    
    -- META trades
    ('2024-01-15 11:00:00+00', 'META', 'BUY', 50, 320.75, 'IBKR', 'john.doe', 'sample_trades.csv'),
    ('2024-01-15 14:00:00+00', 'META', 'SELL', 25, 325.25, 'SCHWAB', 'jane.smith', 'sample_trades.csv'),
    ('2024-01-15 16:15:00+00', 'META', 'BUY', 40, 318.50, 'FIDELITY', 'mike.wilson', 'sample_trades.csv'),
    
    -- NVDA trades
    ('2024-01-15 09:30:00+00', 'NVDA', 'BUY', 30, 520.00, 'IBKR', 'sarah.jones', 'sample_trades.csv'),
    ('2024-01-15 12:30:00+00', 'NVDA', 'SELL', 20, 525.50, 'SCHWAB', 'alex.brown', 'sample_trades.csv'),
    ('2024-01-15 15:00:00+00', 'NVDA', 'BUY', 35, 515.25, 'FIDELITY', 'john.doe', 'sample_trades.csv'),
    
    -- NFLX trades
    ('2024-01-15 10:15:00+00', 'NFLX', 'BUY', 40, 485.75, 'IBKR', 'jane.smith', 'sample_trades.csv'),
    ('2024-01-15 13:15:00+00', 'NFLX', 'SELL', 20, 490.00, 'SCHWAB', 'mike.wilson', 'sample_trades.csv'),
    ('2024-01-15 16:30:00+00', 'NFLX', 'BUY', 25, 482.50, 'FIDELITY', 'sarah.jones', 'sample_trades.csv'),
    
    -- Additional trades for more realistic data
    ('2024-01-16 09:30:00+00', 'AAPL', 'BUY', 75, 152.00, 'IBKR', 'john.doe', 'daily_trades.csv'),
    ('2024-01-16 10:00:00+00', 'MSFT', 'SELL', 50, 385.25, 'SCHWAB', 'jane.smith', 'daily_trades.csv'),
    ('2024-01-16 11:15:00+00', 'GOOGL', 'BUY', 15, 144.50, 'FIDELITY', 'mike.wilson', 'daily_trades.csv'),
    ('2024-01-16 14:30:00+00', 'TSLA', 'SELL', 20, 242.75, 'IBKR', 'sarah.jones', 'daily_trades.csv'),
    ('2024-01-16 15:45:00+00', 'AMZN', 'BUY', 12, 156.25, 'SCHWAB', 'alex.brown', 'daily_trades.csv'),
    
    -- More diverse broker and trader combinations
    ('2024-01-17 09:45:00+00', 'AAPL', 'BUY', 125, 151.50, 'ETRADE', 'lisa.garcia', 'broker_trades.csv'),
    ('2024-01-17 10:30:00+00', 'MSFT', 'SELL', 80, 383.75, 'TD_AMERITRADE', 'david.lee', 'broker_trades.csv'),
    ('2024-01-17 11:45:00+00', 'GOOGL', 'BUY', 8, 143.00, 'ROBINHOOD', 'emma.white', 'broker_trades.csv'),
    ('2024-01-17 14:15:00+00', 'TSLA', 'BUY', 35, 241.25, 'WEBULL', 'james.taylor', 'broker_trades.csv'),
    ('2024-01-17 15:30:00+00', 'AMZN', 'SELL', 18, 155.75, 'ETRADE', 'lisa.garcia', 'broker_trades.csv');

-- Insert sample ingestion runs
INSERT INTO ingestion_runs (
    started_at, ended_at, status, files_processed, rows_total, rows_loaded, rows_failed, source_files
) VALUES 
    ('2024-01-15 08:00:00+00', '2024-01-15 08:05:00+00', 'completed', 1, 30, 30, 0, '["sample_trades.csv"]'),
    ('2024-01-16 08:00:00+00', '2024-01-16 08:03:00+00', 'completed', 1, 5, 5, 0, '["daily_trades.csv"]'),
    ('2024-01-17 08:00:00+00', '2024-01-17 08:04:00+00', 'completed', 1, 5, 5, 0, '["broker_trades.csv"]'),
    ('2024-01-18 08:00:00+00', '2024-01-18 08:02:00+00', 'completed', 1, 10, 8, 2, '["mixed_trades.csv"]'),
    ('2024-01-19 08:00:00+00', NULL, 'running', 0, 0, 0, 0, NULL);

-- Insert sample ingestion errors (for the run with failures)
INSERT INTO ingestion_errors (
    run_id, row_number, column, message, error_type, raw_payload
) VALUES 
    (
        (SELECT run_id FROM ingestion_runs WHERE source_files = '["mixed_trades.csv"]'),
        5,
        'side',
        'Invalid side value: HOLD. Must be BUY or SELL',
        'validation',
        '{"execution_ts": "2024-01-18 10:00:00", "symbol": "AAPL", "side": "HOLD", "quantity": 100, "price": 150.00, "broker": "IBKR", "trader": "john.doe"}'
    ),
    (
        (SELECT run_id FROM ingestion_runs WHERE source_files = '["mixed_trades.csv"]'),
        8,
        'quantity',
        'Invalid quantity: -50. Must be greater than 0',
        'validation',
        '{"execution_ts": "2024-01-18 11:00:00", "symbol": "MSFT", "side": "BUY", "quantity": -50, "price": 380.00, "broker": "SCHWAB", "trader": "jane.smith"}'
    );

-- Update statistics for the ingestion runs
UPDATE ingestion_runs 
SET rows_failed = 2, 
    error_message = '2 validation errors found in mixed_trades.csv'
WHERE source_files = '["mixed_trades.csv"]';

-- Create some additional sample data for different dates
INSERT INTO trades (
    execution_ts, symbol, side, quantity, price, broker, trader, source_file
) VALUES 
    -- Previous week data
    ('2024-01-08 09:30:00+00', 'AAPL', 'BUY', 200, 148.50, 'IBKR', 'john.doe', 'week1_trades.csv'),
    ('2024-01-08 10:15:00+00', 'MSFT', 'SELL', 100, 375.25, 'SCHWAB', 'jane.smith', 'week1_trades.csv'),
    ('2024-01-09 09:30:00+00', 'GOOGL', 'BUY', 25, 140.75, 'FIDELITY', 'mike.wilson', 'week1_trades.csv'),
    ('2024-01-09 14:30:00+00', 'TSLA', 'SELL', 40, 235.50, 'IBKR', 'sarah.jones', 'week1_trades.csv'),
    ('2024-01-10 11:00:00+00', 'AMZN', 'BUY', 30, 152.00, 'SCHWAB', 'alex.brown', 'week1_trades.csv'),
    
    -- Previous month data
    ('2023-12-15 09:30:00+00', 'AAPL', 'BUY', 150, 145.25, 'IBKR', 'john.doe', 'dec_trades.csv'),
    ('2023-12-15 10:30:00+00', 'MSFT', 'SELL', 75, 370.50, 'SCHWAB', 'jane.smith', 'dec_trades.csv'),
    ('2023-12-16 09:45:00+00', 'GOOGL', 'BUY', 20, 138.75, 'FIDELITY', 'mike.wilson', 'dec_trades.csv'),
    ('2023-12-16 15:15:00+00', 'TSLA', 'BUY', 50, 230.25, 'IBKR', 'sarah.jones', 'dec_trades.csv'),
    ('2023-12-17 10:00:00+00', 'AMZN', 'SELL', 25, 148.50, 'SCHWAB', 'alex.brown', 'dec_trades.csv');

-- Insert corresponding ingestion runs for the additional data
INSERT INTO ingestion_runs (
    started_at, ended_at, status, files_processed, rows_total, rows_loaded, rows_failed, source_files
) VALUES 
    ('2024-01-08 08:00:00+00', '2024-01-08 08:02:00+00', 'completed', 1, 5, 5, 0, '["week1_trades.csv"]'),
    ('2023-12-15 08:00:00+00', '2023-12-15 08:03:00+00', 'completed', 1, 5, 5, 0, '["dec_trades.csv"]');

-- Add some comments for documentation
COMMENT ON TABLE trades IS 'Main table storing trade execution data - seeded with sample data for testing';
COMMENT ON TABLE ingestion_runs IS 'Tracks ETL pipeline execution runs - seeded with sample runs for testing';
COMMENT ON TABLE ingestion_errors IS 'Stores detailed error information - seeded with sample errors for testing';
