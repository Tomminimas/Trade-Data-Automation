-- KPI Views for Trade Data Automation System
-- These views provide pre-calculated metrics and KPIs for dashboard and reporting

-- Daily KPI Summary View
CREATE OR REPLACE VIEW kpi_daily AS
SELECT 
    DATE(execution_ts) as date,
    COUNT(*) as total_trades,
    COUNT(DISTINCT ir.run_id) as total_runs,
    ROUND(AVG(calculate_error_rate(ir.rows_total, ir.rows_failed)), 2) as avg_error_rate,
    ROUND(AVG(calculate_throughput(ir.rows_loaded, EXTRACT(EPOCH FROM (ir.ended_at - ir.started_at)))), 2) as avg_throughput,
    SUM(quantity * price) as total_volume,
    COUNT(DISTINCT symbol) as unique_symbols,
    COUNT(DISTINCT trader) as unique_traders,
    COUNT(DISTINCT broker) as unique_brokers,
    -- Additional metrics
    ROUND(AVG(quantity), 2) as avg_trade_size,
    ROUND(AVG(price), 2) as avg_trade_price,
    MIN(execution_ts) as first_trade_time,
    MAX(execution_ts) as last_trade_time
FROM trades t
LEFT JOIN ingestion_runs ir ON DATE(t.ingested_at) = DATE(ir.started_at)
WHERE execution_ts >= CURRENT_DATE - INTERVAL '90 days'
GROUP BY DATE(execution_ts)
ORDER BY date DESC;

-- Weekly KPI Summary View
CREATE OR REPLACE VIEW kpi_weekly AS
SELECT 
    DATE_TRUNC('week', execution_ts) as week_start,
    COUNT(*) as total_trades,
    COUNT(DISTINCT ir.run_id) as total_runs,
    ROUND(AVG(calculate_error_rate(ir.rows_total, ir.rows_failed)), 2) as avg_error_rate,
    ROUND(AVG(calculate_throughput(ir.rows_loaded, EXTRACT(EPOCH FROM (ir.ended_at - ir.started_at)))), 2) as avg_throughput,
    SUM(quantity * price) as total_volume,
    COUNT(DISTINCT symbol) as unique_symbols,
    COUNT(DISTINCT trader) as unique_traders,
    COUNT(DISTINCT broker) as unique_brokers,
    -- Week-over-week metrics
    LAG(COUNT(*)) OVER (ORDER BY DATE_TRUNC('week', execution_ts)) as prev_week_trades,
    LAG(SUM(quantity * price)) OVER (ORDER BY DATE_TRUNC('week', execution_ts)) as prev_week_volume
FROM trades t
LEFT JOIN ingestion_runs ir ON DATE_TRUNC('week', t.ingested_at) = DATE_TRUNC('week', ir.started_at)
WHERE execution_ts >= CURRENT_DATE - INTERVAL '52 weeks'
GROUP BY DATE_TRUNC('week', execution_ts)
ORDER BY week_start DESC;

-- Monthly KPI Summary View
CREATE OR REPLACE VIEW kpi_monthly AS
SELECT 
    DATE_TRUNC('month', execution_ts) as month_start,
    COUNT(*) as total_trades,
    COUNT(DISTINCT ir.run_id) as total_runs,
    ROUND(AVG(calculate_error_rate(ir.rows_total, ir.rows_failed)), 2) as avg_error_rate,
    ROUND(AVG(calculate_throughput(ir.rows_loaded, EXTRACT(EPOCH FROM (ir.ended_at - ir.started_at)))), 2) as avg_throughput,
    SUM(quantity * price) as total_volume,
    COUNT(DISTINCT symbol) as unique_symbols,
    COUNT(DISTINCT trader) as unique_traders,
    COUNT(DISTINCT broker) as unique_brokers,
    -- Month-over-month metrics
    LAG(COUNT(*)) OVER (ORDER BY DATE_TRUNC('month', execution_ts)) as prev_month_trades,
    LAG(SUM(quantity * price)) OVER (ORDER BY DATE_TRUNC('month', execution_ts)) as prev_month_volume
FROM trades t
LEFT JOIN ingestion_runs ir ON DATE_TRUNC('month', t.ingested_at) = DATE_TRUNC('month', ir.started_at)
WHERE execution_ts >= CURRENT_DATE - INTERVAL '12 months'
GROUP BY DATE_TRUNC('month', execution_ts)
ORDER BY month_start DESC;

-- Symbol Performance View
CREATE OR REPLACE VIEW symbol_performance AS
SELECT 
    symbol,
    COUNT(*) as total_trades,
    SUM(CASE WHEN side = 'BUY' THEN quantity ELSE 0 END) as total_buy_quantity,
    SUM(CASE WHEN side = 'SELL' THEN quantity ELSE 0 END) as total_sell_quantity,
    SUM(quantity * price) as total_volume,
    ROUND(AVG(price), 2) as avg_price,
    MIN(price) as min_price,
    MAX(price) as max_price,
    COUNT(DISTINCT trader) as unique_traders,
    COUNT(DISTINCT broker) as unique_brokers,
    MIN(execution_ts) as first_trade,
    MAX(execution_ts) as last_trade,
    -- Price volatility
    ROUND(STDDEV(price), 2) as price_volatility,
    -- Trade frequency
    ROUND(COUNT(*)::NUMERIC / NULLIF(EXTRACT(DAYS FROM (MAX(execution_ts) - MIN(execution_ts))), 0), 2) as trades_per_day
FROM trades
WHERE execution_ts >= CURRENT_DATE - INTERVAL '30 days'
GROUP BY symbol
HAVING COUNT(*) > 0
ORDER BY total_volume DESC;

-- Trader Performance View
CREATE OR REPLACE VIEW trader_performance AS
SELECT 
    trader,
    COUNT(*) as total_trades,
    COUNT(DISTINCT symbol) as unique_symbols,
    SUM(quantity * price) as total_volume,
    ROUND(AVG(quantity), 2) as avg_trade_size,
    COUNT(DISTINCT broker) as unique_brokers,
    MIN(execution_ts) as first_trade,
    MAX(execution_ts) as last_trade,
    -- Trade distribution
    SUM(CASE WHEN side = 'BUY' THEN 1 ELSE 0 END) as buy_trades,
    SUM(CASE WHEN side = 'SELL' THEN 1 ELSE 0 END) as sell_trades,
    -- Performance metrics
    ROUND(COUNT(*)::NUMERIC / NULLIF(EXTRACT(DAYS FROM (MAX(execution_ts) - MIN(execution_ts))), 0), 2) as trades_per_day
FROM trades
WHERE execution_ts >= CURRENT_DATE - INTERVAL '30 days'
GROUP BY trader
HAVING COUNT(*) > 0
ORDER BY total_volume DESC;

-- Broker Performance View
CREATE OR REPLACE VIEW broker_performance AS
SELECT 
    broker,
    COUNT(*) as total_trades,
    COUNT(DISTINCT symbol) as unique_symbols,
    COUNT(DISTINCT trader) as unique_traders,
    SUM(quantity * price) as total_volume,
    ROUND(AVG(quantity), 2) as avg_trade_size,
    MIN(execution_ts) as first_trade,
    MAX(execution_ts) as last_trade,
    -- Market share
    ROUND(COUNT(*)::NUMERIC / (SELECT COUNT(*) FROM trades WHERE execution_ts >= CURRENT_DATE - INTERVAL '30 days') * 100, 2) as market_share_percent
FROM trades
WHERE execution_ts >= CURRENT_DATE - INTERVAL '30 days'
GROUP BY broker
HAVING COUNT(*) > 0
ORDER BY total_volume DESC;

-- System Health View
CREATE OR REPLACE VIEW system_health AS
SELECT 
    DATE(started_at) as date,
    COUNT(*) as total_runs,
    SUM(CASE WHEN status = 'completed' THEN 1 ELSE 0 END) as successful_runs,
    SUM(CASE WHEN status = 'failed' THEN 1 ELSE 0 END) as failed_runs,
    SUM(CASE WHEN status = 'running' THEN 1 ELSE 0 END) as running_runs,
    ROUND(AVG(calculate_error_rate(rows_total, rows_failed)), 2) as avg_error_rate,
    ROUND(AVG(calculate_throughput(rows_loaded, EXTRACT(EPOCH FROM (ended_at - started_at)))), 2) as avg_throughput,
    SUM(rows_total) as total_rows_processed,
    SUM(rows_loaded) as total_rows_loaded,
    SUM(rows_failed) as total_rows_failed,
    ROUND(AVG(EXTRACT(EPOCH FROM (ended_at - started_at))), 2) as avg_processing_time_seconds
FROM ingestion_runs
WHERE started_at >= CURRENT_DATE - INTERVAL '30 days'
GROUP BY DATE(started_at)
ORDER BY date DESC;

-- Error Analysis View
CREATE OR REPLACE VIEW error_analysis AS
SELECT 
    ie.error_type,
    ie.column,
    COUNT(*) as error_count,
    COUNT(DISTINCT ie.run_id) as affected_runs,
    ROUND(AVG(ie.row_number), 0) as avg_row_number,
    MIN(ie.created_at) as first_occurrence,
    MAX(ie.created_at) as last_occurrence,
    -- Error frequency
    ROUND(COUNT(*)::NUMERIC / NULLIF(EXTRACT(DAYS FROM (MAX(ie.created_at) - MIN(ie.created_at))), 0), 2) as errors_per_day
FROM ingestion_errors ie
WHERE ie.created_at >= CURRENT_DATE - INTERVAL '30 days'
GROUP BY ie.error_type, ie.column
ORDER BY error_count DESC;

-- Data Quality Metrics View
CREATE OR REPLACE VIEW data_quality_metrics AS
SELECT 
    DATE(ir.started_at) as date,
    COUNT(DISTINCT ir.run_id) as total_runs,
    SUM(ir.rows_total) as total_rows,
    SUM(ir.rows_loaded) as successful_rows,
    SUM(ir.rows_failed) as failed_rows,
    ROUND(SUM(ir.rows_loaded)::NUMERIC / NULLIF(SUM(ir.rows_total), 0) * 100, 2) as data_quality_score,
    ROUND(AVG(calculate_error_rate(ir.rows_total, ir.rows_failed)), 2) as avg_error_rate,
    -- File processing metrics
    SUM(ir.files_processed) as total_files_processed,
    ROUND(AVG(ir.rows_total::NUMERIC / NULLIF(ir.files_processed, 0)), 0) as avg_rows_per_file
FROM ingestion_runs ir
WHERE ir.started_at >= CURRENT_DATE - INTERVAL '30 days'
GROUP BY DATE(ir.started_at)
ORDER BY date DESC;

-- Add comments for documentation
COMMENT ON VIEW kpi_daily IS 'Daily aggregated KPIs for trade data processing';
COMMENT ON VIEW kpi_weekly IS 'Weekly aggregated KPIs with week-over-week comparisons';
COMMENT ON VIEW kpi_monthly IS 'Monthly aggregated KPIs with month-over-month comparisons';
COMMENT ON VIEW symbol_performance IS 'Performance metrics by trading symbol';
COMMENT ON VIEW trader_performance IS 'Performance metrics by trader';
COMMENT ON VIEW broker_performance IS 'Performance metrics by broker with market share';
COMMENT ON VIEW system_health IS 'System health and processing metrics';
COMMENT ON VIEW error_analysis IS 'Detailed error analysis and frequency';
COMMENT ON VIEW data_quality_metrics IS 'Data quality and processing success metrics';

