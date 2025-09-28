-- Test to ensure KPI daily summary has no missing critical fields
select
    trade_date,
    total_trades,
    total_volume,
    data_quality_score,
    ingestion_quality_score
from {{ ref('kpi_daily_trading_summary') }}
where 
    total_trades is null 
    or total_volume is null 
    or data_quality_score is null 
    or ingestion_quality_score is null

