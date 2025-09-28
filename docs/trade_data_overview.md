# Trade Data Analytics - dbt Documentation

## Overview

This dbt project provides comprehensive analytics and KPI tracking for the Trade Data Automation System. It transforms raw trade data into actionable insights through a series of staging, mart, and KPI models.

## Architecture

```
Raw Data (PostgreSQL)
    ↓
Staging Models (stg_*)
    ↓
Mart Models (dim_*)
    ↓
KPI Models (kpi_*)
```

## Model Layers

### Staging Layer (`models/staging/`)

The staging layer cleans and enhances raw data from the source system:

- **stg_trades**: Cleaned trade data with derived fields and quality flags
- **stg_ingestion_runs**: Enhanced ingestion run data with calculated metrics
- **stg_ingestion_errors**: Error data with categorization and severity levels

### Marts Layer (`models/marts/`)

The marts layer creates business-focused dimensional models:

- **dim_symbols**: Symbol-level aggregations and categorizations
- **dim_traders**: Trader performance metrics and classifications

### KPIs Layer (`models/kpis/`)

The KPIs layer provides high-level business metrics:

- **kpi_daily_trading_summary**: Daily trading and system health metrics
- **kpi_trader_performance**: Comprehensive trader performance rankings
- **kpi_system_health**: Overall system health monitoring

## Key Metrics

### Trading Metrics
- **Total Volume**: Dollar value of all trades
- **Trade Count**: Number of individual trades
- **Buy/Sell Ratio**: Ratio of buy trades to sell trades
- **Average Trade Size**: Mean trade value
- **Symbol Diversity**: Number of unique symbols traded

### Quality Metrics
- **Data Quality Score**: Percentage of trades without outliers
- **Error Rate**: Percentage of failed ingestion rows
- **Ingestion Quality**: Percentage of high-quality ingestion runs
- **Outlier Detection**: Identification of price and quantity outliers

### Performance Metrics
- **Throughput**: Rows processed per minute
- **Processing Time**: Duration of ingestion runs
- **System Health Score**: Overall system health (0-100)
- **Data Freshness**: Time since last trade

## Business Rules

### Trade Categorization
- **Small**: < 100 shares
- **Medium**: 100-999 shares
- **Large**: 1,000-9,999 shares
- **Block**: ≥ 10,000 shares

### Trading Sessions
- **Market Hours**: 9 AM - 4 PM on weekdays
- **After Hours**: Outside market hours on weekdays
- **Weekend**: Saturday and Sunday

### Quality Thresholds
- **High Quality**: < 5% error rate
- **Good Quality**: 5-10% error rate
- **Poor Quality**: > 10% error rate

## Usage Examples

### Daily Trading Summary
```sql
select 
    trade_date,
    total_trades,
    total_volume,
    data_quality_score,
    ingestion_quality_score
from {{ ref('kpi_daily_trading_summary') }}
where trade_date >= current_date - 30
order by trade_date desc;
```

### Top Traders by Volume
```sql
select 
    trader,
    total_volume,
    volume_performance_tier,
    recent_activity_level
from {{ ref('kpi_trader_performance') }}
where volume_performance_tier in ('Top 10%', 'Top 25%')
order by total_volume desc;
```

### System Health Check
```sql
select 
    metric_date,
    overall_system_status,
    overall_health_score,
    data_freshness_status,
    ingestion_health_status
from {{ ref('kpi_system_health') }}
where metric_date = current_date;
```

