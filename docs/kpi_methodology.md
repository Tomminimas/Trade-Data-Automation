# KPI Methodology and Calculations

## Overview

This document describes the methodology and calculations used in the Trade Data Analytics KPI models.

## System Health Score Calculation

The overall system health score is calculated as a weighted sum of four key components:

### Components (25 points each, 100 total)

1. **Data Freshness (25 points)**
   - Excellent (25): ≤ 1 hour since last trade
   - Good (20): ≤ 4 hours since last trade  
   - Fair (15): ≤ 24 hours since last trade
   - Poor (0): > 24 hours since last trade

2. **Volume Health (25 points)**
   - Healthy (25): Today's trades ≥ 80% of 7-day average
   - Moderate (15): Today's trades ≥ 50% of 7-day average
   - Low (5): Today's trades < 50% of 7-day average

3. **Ingestion Health (25 points)**
   - Excellent (25): 0 failed runs, ≤ 5% error rate
   - Good (20): ≤ 1 failed run, ≤ 10% error rate
   - Fair (15): ≤ 2 failed runs, ≤ 20% error rate
   - Poor (5): > 2 failed runs or > 20% error rate

4. **Error Health (25 points)**
   - Excellent (25): 0 critical errors, ≤ 5 high-severity errors
   - Good (20): 0 critical errors, ≤ 20 high-severity errors
   - Fair (15): ≤ 1 critical error, ≤ 50 high-severity errors
   - Poor (5): > 1 critical error or > 50 high-severity errors

### Overall Status Mapping
- **Excellent**: 90-100 points
- **Good**: 75-89 points
- **Fair**: 50-74 points
- **Poor**: 0-49 points

## Data Quality Score

### Formula
```sql
data_quality_score = (1 - (price_outliers + quantity_outliers) / total_trades) * 100
```

### Outlier Detection
- **Price Outliers**: Trades with price < $0.01 or > $10,000
- **Quantity Outliers**: Trades with quantity < 1 or > 1,000,000 shares

## Trader Performance Metrics

### Volume Percentile
Calculated using PostgreSQL's `percent_rank()` function across all traders based on total trading volume.

### Performance Tiers
- **Top 10%**: ≥ 90th percentile
- **Top 25%**: ≥ 75th percentile  
- **Above Average**: ≥ 50th percentile
- **Below Average**: < 50th percentile

### Activity Levels (Last 30 Days)
- **Very Active**: ≥ 100 trades
- **Active**: 20-99 trades
- **Low Activity**: 1-19 trades
- **Inactive**: 0 trades

### Risk Profile
Based on coefficient of variation (CV) of trade sizes:
```sql
cv = standard_deviation(trade_value) / mean(trade_value)
```
- **High Risk**: CV > 2.0
- **Medium Risk**: CV 1.0-2.0
- **Low Risk**: CV < 1.0

## Trading Session Classification

### Market Hours
- **Weekdays**: 9:00 AM - 4:00 PM EST
- **Weekend**: All day Saturday and Sunday
- **After Hours**: All other times

### Implementation
```sql
case 
    when extract(dow from execution_ts) in (0, 6) then 'Weekend'
    when extract(hour from execution_ts) between 9 and 16 then 'Market Hours'
    else 'After Hours'
end
```

## Ingestion Quality Assessment

### Quality Categories
- **High Quality**: Error rate ≤ 5% and status = 'completed'
- **Good Quality**: Error rate ≤ 10% and status = 'completed'
- **Poor Quality**: Error rate > 10% and status = 'completed'
- **Failed**: status = 'failed'

### Throughput Calculation
```sql
throughput = rows_loaded / (duration_seconds / 60)
```
Where duration_seconds = extract(epoch from (ended_at - started_at))

## Error Severity Classification

### Automatic Classification Rules
1. **Critical**: error_type = 'system'
2. **High**: error_type = 'database' OR (error_type = 'validation' AND message contains 'null')
3. **Medium**: error_type in ('validation', 'transformation')
4. **Low**: All other errors

### Error Categories
Based on message pattern matching:
- **Missing Data**: Message contains 'null' or 'missing'
- **Format Error**: Message contains 'format' or 'invalid'
- **Duplicate Data**: Message contains 'duplicate' or 'unique'
- **Validation Error**: Message contains 'constraint' or 'validation'
- **Data Type Error**: Message contains 'type' or 'cast'
- **Other**: All other errors

## Symbol Categorization

### Volume Categories
- **High Volume**: ≥ $10M total volume
- **Medium Volume**: $1M - $10M total volume
- **Low Volume**: < $1M total volume

### Frequency Categories
- **High Frequency**: ≥ 100 trades per day average
- **Medium Frequency**: 10-99 trades per day average
- **Low Frequency**: < 10 trades per day average

### Volatility Categories
Based on coefficient of variation of prices:
- **High Volatility**: CV > 10%
- **Medium Volatility**: CV 5-10%
- **Low Volatility**: CV < 5%

## Calculation Refresh Schedule

- **Staging Models**: Refreshed on every dbt run (materialized as views)
- **Mart Models**: Daily refresh (materialized as tables)
- **KPI Models**: Daily refresh with incremental updates where applicable
- **System Health**: Real-time calculation based on current data

