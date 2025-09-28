# Grafana Dashboards & Monitoring Setup

## Overview

The Trade Data Automation System includes comprehensive Grafana dashboards for real-time monitoring, analytics, and alerting. The dashboards connect directly to PostgreSQL to visualize KPIs from the dbt models.

## Quick Start

### 1. Start Grafana

```bash
# Start monitoring stack (PostgreSQL + Grafana)
make monitoring-stack

# Or start all services
docker-compose up -d
```

### 2. Access Grafana

- **URL**: http://localhost:3000
- **Username**: admin
- **Password**: admin123

### 3. Navigate Dashboards

The dashboards are automatically provisioned and available immediately:

1. **System Health Dashboard** - `/d/system-health`
2. **Trading Analytics Dashboard** - `/d/trading-analytics` 
3. **Trader Performance Dashboard** - `/d/trader-performance`
4. **Data Quality Dashboard** - `/d/data-quality`

## Dashboard Details

### 1. System Health Dashboard

**Purpose**: Real-time system monitoring and health assessment

**Key Metrics**:
- Overall System Health Score (0-100)
- System Status (Excellent/Good/Fair/Poor)
- Data Freshness Status
- Volume Health Status
- Ingestion Health Status
- Error Health Status

**Panels**:
- System health score gauge
- Component status indicators
- 30-day activity trends
- Quality metrics trends
- Current system metrics table

**Refresh Rate**: 30 seconds

### 2. Trading Analytics Dashboard

**Purpose**: Trading activity analysis and market insights

**Key Metrics**:
- Daily trading volume and trade counts
- Buy vs Sell distribution
- Trading session analysis (Market Hours/After Hours/Weekend)
- Trade size categories (Small/Medium/Large/Block)
- Top symbols by volume
- Active traders and symbols

**Panels**:
- Buy/Sell pie chart
- Daily volume and trade count time series
- Trade size and session distribution
- Top symbols table
- Volume and trade statistics

**Refresh Rate**: 1 minute

### 3. Trader Performance Dashboard

**Purpose**: Trader analytics and performance ranking

**Key Metrics**:
- Trader rankings by volume
- Performance tiers (Top 10%/Top 25%/Above Average/Below Average)
- Activity levels (Very Active/Active/Low Activity/Inactive)
- Risk profiles (High/Medium/Low Risk)
- Portfolio diversification metrics

**Panels**:
- Top traders table with performance metrics
- Performance tier distribution
- Activity level and risk profile charts
- Most active traders by volume and frequency
- Trader diversification analysis

**Refresh Rate**: 5 minutes

### 4. Data Quality Dashboard

**Purpose**: Data quality monitoring and error analysis

**Key Metrics**:
- Data Quality Score (7-day average)
- Ingestion Quality Score (7-day average)
- Error counts and severity analysis
- Outlier detection and tracking
- Ingestion run performance

**Panels**:
- Quality score gauges and trends
- Error type and severity pie charts
- Recent ingestion runs table
- Recent errors table with details
- Outlier trends over time

**Refresh Rate**: 1 minute

## Data Sources

### PostgreSQL Connection

The dashboards connect to PostgreSQL using these configurations:

- **Host**: postgres:5432 (within Docker network)
- **Database**: trades
- **Schema**: analytics (for dbt models)
- **User**: postgres
- **Search Path**: analytics,public

### dbt Model Dependencies

The dashboards query these dbt models:

- `kpi_system_health` - System health metrics
- `kpi_daily_trading_summary` - Daily trading aggregations
- `kpi_trader_performance` - Trader performance analytics
- `stg_trades` - Clean trade data
- `stg_ingestion_runs` - Ingestion run details
- `stg_ingestion_errors` - Error categorization

## Alerting Configuration

### Alert Rules

The system includes pre-configured alerts for:

1. **System Health Critical** - Health score < 50
2. **Data Quality Low** - Quality score < 85%
3. **Critical Errors** - Any critical errors in 30 minutes
4. **Ingestion Failures** - Multiple failed runs in 1 hour
5. **No Trades** - No trades for > 2 hours
6. **Low Throughput** - Throughput < threshold for 10 minutes
7. **High Error Rate** - Error rate > 15% for 5 minutes
8. **Volume Anomaly** - Volume deviation > 50% from 30-day average
9. **Outlier Spike** - > 50 outliers in 1 hour

### Notification Channels

Configure these environment variables for alerting:

```bash
# Slack notifications
SLACK_WEBHOOK_URL=https://hooks.slack.com/services/YOUR/SLACK/WEBHOOK

# Email notifications
ALERT_EMAIL_ADDRESSES=admin@trade-data.com,team@trade-data.com

# Webhook notifications
WEBHOOK_URL=https://your-webhook-endpoint.com/alerts
WEBHOOK_TOKEN=your-webhook-bearer-token
```

### Alert Routing

- **Critical Alerts**: Slack + Email + Webhook
- **Warning Alerts**: Slack + Email
- **Info Alerts**: Slack only

## Customization

### Adding New Panels

1. Edit the dashboard JSON files in `grafana/provisioning/dashboards/`
2. Restart Grafana: `make grafana-restart`
3. Changes are automatically loaded

### Creating Custom Queries

All panels use raw SQL queries against PostgreSQL. Example:

```sql
-- Daily trading volume trend
SELECT 
  trade_date as "time",
  total_volume as "Total Volume",
  buy_volume as "Buy Volume",
  sell_volume as "Sell Volume"
FROM kpi_daily_trading_summary 
WHERE trade_date >= CURRENT_DATE - INTERVAL '30 days'
ORDER BY trade_date;
```

### Adding New Dashboards

1. Create dashboard JSON in appropriate folder:
   - `grafana/provisioning/dashboards/system/` - System monitoring
   - `grafana/provisioning/dashboards/trading/` - Trading analytics
   - `grafana/provisioning/dashboards/quality/` - Data quality

2. Dashboard JSON structure:
```json
{
  "title": "My Custom Dashboard",
  "uid": "custom-dashboard",
  "tags": ["custom", "analytics"],
  "panels": [
    // Panel configurations
  ]
}
```

3. Restart Grafana to load new dashboard

### Modifying Alerts

1. Edit `grafana/provisioning/alerting/alerts.yml`
2. Add new alert rules under appropriate groups
3. Configure thresholds and conditions
4. Restart Grafana

## Troubleshooting

### Common Issues

1. **Dashboard Not Loading**
   ```bash
   # Check Grafana logs
   make grafana-logs
   
   # Restart Grafana
   make grafana-restart
   ```

2. **No Data in Panels**
   - Verify PostgreSQL connection
   - Check if dbt models exist: `dbt run`
   - Verify data in database: `SELECT * FROM kpi_system_health LIMIT 1;`

3. **Alerts Not Firing**
   - Check alert rule configuration
   - Verify notification channel settings
   - Test with manual alert trigger

4. **Performance Issues**
   - Optimize SQL queries in panels
   - Adjust refresh rates
   - Add database indexes for frequently queried columns

### Performance Optimization

1. **Query Optimization**
   - Use appropriate time ranges
   - Add WHERE clauses to limit data
   - Use aggregations instead of row-level data

2. **Dashboard Settings**
   - Set appropriate refresh intervals
   - Use caching where possible
   - Limit number of data points in time series

3. **Database Optimization**
   - Ensure dbt models are materialized as tables
   - Add indexes on frequently queried columns
   - Monitor query performance

## Security

### Access Control

- Default admin user should be changed in production
- Create specific users for different teams
- Use role-based access control for dashboards

### Network Security

- Grafana runs in Docker network by default
- Expose only necessary ports
- Use HTTPS in production with SSL certificates

### Data Security

- PostgreSQL connection uses internal Docker network
- No sensitive data exposed in dashboard configurations
- Alert notifications can be configured with secure channels

## Backup and Recovery

### Dashboard Backup

Dashboards are version-controlled as JSON files in the repository:
- `grafana/provisioning/dashboards/`

### Data Backup

The dashboards read from PostgreSQL, so backup the database:
```bash
# Backup PostgreSQL data
docker-compose exec postgres pg_dump -U postgres trades > backup.sql
```

### Recovery

1. Restore PostgreSQL database
2. Run dbt models: `make dbt-run`
3. Restart Grafana: `make grafana-restart`

## Production Deployment

### Environment Variables

Set these in production:

```bash
# Grafana security
GF_SECURITY_ADMIN_PASSWORD=secure-password-here

# Alerting
SLACK_WEBHOOK_URL=https://hooks.slack.com/services/...
ALERT_EMAIL_ADDRESSES=alerts@yourcompany.com
```

### SSL Configuration

For HTTPS access, mount SSL certificates:

```yaml
grafana:
  volumes:
    - ./ssl/cert.pem:/etc/ssl/certs/grafana.crt
    - ./ssl/key.pem:/etc/ssl/private/grafana.key
  environment:
    GF_SERVER_PROTOCOL: https
    GF_SERVER_CERT_FILE: /etc/ssl/certs/grafana.crt
    GF_SERVER_CERT_KEY: /etc/ssl/private/grafana.key
```

### High Availability

For production deployment:
- Use external PostgreSQL database
- Configure Grafana with external database for persistence
- Set up load balancing if needed
- Monitor Grafana itself with external monitoring

## Support

### Getting Help

1. **Grafana Documentation**: https://grafana.com/docs/
2. **PostgreSQL Data Source**: https://grafana.com/docs/grafana/latest/datasources/postgres/
3. **Dashboard Development**: https://grafana.com/docs/grafana/latest/dashboards/
4. **Alerting Guide**: https://grafana.com/docs/grafana/latest/alerting/

### Common Commands

```bash
# Start monitoring stack
make monitoring-stack

# View Grafana logs
make grafana-logs

# Restart Grafana
make grafana-restart

# Check dashboard provisioning
docker-compose exec grafana ls -la /etc/grafana/provisioning/dashboards/

# Test database connection
docker-compose exec grafana grafana-cli admin data-source list
```

