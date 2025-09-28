# Trade Data Analytics - dbt Project

## Overview

This dbt project transforms raw trade data into comprehensive analytics and KPIs for the Trade Data Automation System. It provides data quality monitoring, trader performance analysis, and system health tracking.

## Quick Start

### Prerequisites

- Python 3.11+
- PostgreSQL database with trade data
- dbt-core and dbt-postgres installed

### Installation

1. **Install dbt dependencies:**
   ```bash
   cd trade-data-automation
   dbt deps
   ```

2. **Configure profiles:**
   ```bash
   # Copy and edit profiles.yml
   cp profiles.yml ~/.dbt/profiles.yml
   # Update connection details in ~/.dbt/profiles.yml
   ```

3. **Test connection:**
   ```bash
   dbt debug
   ```

### Running the Project

1. **Run all models:**
   ```bash
   dbt run
   ```

2. **Run tests:**
   ```bash
   dbt test
   ```

3. **Generate documentation:**
   ```bash
   dbt docs generate
   dbt docs serve
   ```

4. **Run specific models:**
   ```bash
   # Run only staging models
   dbt run --models staging
   
   # Run only KPI models
   dbt run --models kpis
   
   # Run a specific model
   dbt run --models kpi_daily_trading_summary
   ```

## Project Structure

```
├── dbt_project.yml          # Project configuration
├── profiles.yml             # Database connection profiles
├── packages.yml             # dbt package dependencies
├── models/
│   ├── staging/             # Cleaned source data
│   │   ├── stg_trades.sql
│   │   ├── stg_ingestion_runs.sql
│   │   └── stg_ingestion_errors.sql
│   ├── marts/               # Business logic models
│   │   ├── dim_symbols.sql
│   │   └── dim_traders.sql
│   └── kpis/               # KPI and metrics models
│       ├── kpi_daily_trading_summary.sql
│       ├── kpi_trader_performance.sql
│       └── kpi_system_health.sql
├── macros/                 # Reusable SQL functions
│   ├── grant_permissions.sql
│   └── trading_calculations.sql
├── tests/                  # Custom data tests
│   ├── assert_positive_trade_values.sql
│   ├── assert_valid_trading_sessions.sql
│   ├── assert_kpi_completeness.sql
│   └── assert_reasonable_error_rates.sql
└── docs/                   # Documentation
    ├── trade_data_overview.md
    └── kpi_methodology.md
```

## Model Dependencies

```mermaid
graph TD
    A[Source: trades] --> B[stg_trades]
    C[Source: ingestion_runs] --> D[stg_ingestion_runs]
    E[Source: ingestion_errors] --> F[stg_ingestion_errors]
    
    B --> G[dim_symbols]
    B --> H[dim_traders]
    B --> I[kpi_daily_trading_summary]
    B --> J[kpi_trader_performance]
    
    D --> I
    F --> I
    
    I --> K[kpi_system_health]
    B --> K
    D --> K
    F --> K
```

## Key Models

### Staging Models

- **stg_trades**: Clean trade data with derived fields (trading sessions, size categories, outlier flags)
- **stg_ingestion_runs**: Enhanced run data with quality metrics and performance calculations
- **stg_ingestion_errors**: Categorized error data with severity levels

### Mart Models

- **dim_symbols**: Symbol-level aggregations (volume, volatility, trading frequency)
- **dim_traders**: Trader profiles with performance metrics and classifications

### KPI Models

- **kpi_daily_trading_summary**: Daily trading metrics and data quality scores
- **kpi_trader_performance**: Trader rankings and performance tiers
- **kpi_system_health**: Overall system health monitoring with status indicators

## Testing Strategy

### Built-in Tests
- **Uniqueness**: Primary keys and unique identifiers
- **Not Null**: Required fields
- **Referential Integrity**: Foreign key relationships
- **Accepted Values**: Categorical fields with known values

### Custom Tests
- **Data Quality**: Positive trade values, reasonable error rates
- **Business Logic**: Valid trading sessions, complete KPI calculations
- **Data Expectations**: Value ranges, data types, distributions

### Test Execution
```bash
# Run all tests
dbt test

# Run tests for specific models
dbt test --models kpi_daily_trading_summary

# Run only data tests (not schema tests)
dbt test --data

# Store test failures for analysis
dbt test --store-failures
```

## Macros

### Trading Calculations
- `calculate_trade_value()`: Calculate trade value from quantity and price
- `calculate_net_value()`: Calculate net value considering buy/sell side
- `categorize_trade_size()`: Categorize trades by quantity
- `is_market_hours()`: Determine trading session
- `calculate_buy_sell_ratio()`: Calculate buy/sell ratios

### Utility Functions
- `safe_divide()`: Division with null handling
- `assess_data_quality()`: Quality assessment based on error rates
- `categorize_performance()`: Performance tier assignment

## Configuration

### Environment Variables
```bash
# Development
export DBT_PROFILES_DIR=~/.dbt
export DBT_TARGET=dev

# Production
export DBT_TARGET=prod
export DB_HOST=prod-db-host
export DB_USER=dbt_user
export DB_PASSWORD=secure_password
export DB_NAME=trades_prod
```

### dbt Variables
```yaml
vars:
  start_date: '2024-01-01'
  lookback_days: 30
  error_threshold: 0.05
  min_price: 0.01
  max_price: 10000
  min_quantity: 1
  max_quantity: 1000000
```

## Deployment

### CI/CD Pipeline
```bash
# Lint SQL
dbt parse

# Run on slim CI
dbt run --models state:modified+

# Test modified models
dbt test --models state:modified+

# Generate docs
dbt docs generate
```

### Production Deployment
```bash
# Full refresh in production
dbt run --full-refresh --target prod

# Incremental run
dbt run --target prod

# Run tests
dbt test --target prod
```

## Monitoring and Alerting

### Key Metrics to Monitor
- **Model Freshness**: Ensure models are updated regularly
- **Test Failures**: Monitor data quality issues
- **Run Duration**: Track performance degradation
- **Row Counts**: Detect significant data changes

### Alerting Setup
```bash
# Check for test failures
dbt test --warn-error

# Monitor model freshness
dbt source freshness

# Custom alerting via dbt artifacts
dbt run-operation upload_results
```

## Troubleshooting

### Common Issues

1. **Connection Errors**
   ```bash
   dbt debug  # Check connection
   ```

2. **Model Compilation Errors**
   ```bash
   dbt parse  # Check SQL syntax
   ```

3. **Test Failures**
   ```bash
   dbt test --store-failures  # Store failed rows
   ```

4. **Performance Issues**
   ```bash
   dbt run --models model_name --full-refresh
   ```

### Performance Optimization
- Use appropriate materializations (view vs table vs incremental)
- Add indexes on frequently queried columns
- Partition large tables by date
- Use `limit` in development

## Best Practices

### SQL Style
- Use consistent naming conventions
- Add comments for complex logic
- Use CTEs for readability
- Avoid SELECT *

### Model Organization
- Stage → Mart → KPI layer structure
- One business concept per model
- Clear model dependencies
- Comprehensive documentation

### Testing
- Test all primary keys and foreign keys
- Add business logic tests
- Use dbt-expectations for advanced testing
- Document test assumptions

## Support

For questions or issues:
1. Check the [dbt documentation](https://docs.getdbt.com/)
2. Review model documentation: `dbt docs serve`
3. Check test results: `dbt test --store-failures`
4. Contact the data team for support

