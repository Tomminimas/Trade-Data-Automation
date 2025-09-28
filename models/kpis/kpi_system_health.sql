{{
  config(
    materialized='table',
    unique_key='metric_date'
  )
}}

with daily_system_metrics as (
    select
        current_date as metric_date,
        
        -- Data freshness metrics
        max(execution_ts) as latest_trade_timestamp,
        extract(epoch from (current_timestamp - max(execution_ts))) / 3600 as hours_since_last_trade,
        
        -- Volume trends (comparing to previous periods)
        count(*) as trades_today,
        sum(trade_value) as volume_today

    from {{ ref('stg_trades') }}
    where execution_date = current_date
),

historical_comparison as (
    select
        -- 7-day averages for comparison
        avg(total_trades) as avg_trades_7d,
        avg(total_volume) as avg_volume_7d,
        avg(avg_error_rate) as avg_error_rate_7d,
        avg(avg_throughput) as avg_throughput_7d,
        
        -- 30-day averages
        avg(case when trade_date >= current_date - interval '30 days' then total_trades end) as avg_trades_30d,
        avg(case when trade_date >= current_date - interval '30 days' then total_volume end) as avg_volume_30d

    from {{ ref('kpi_daily_trading_summary') }}
    where trade_date >= current_date - interval '30 days'
),

recent_ingestion_health as (
    select
        count(*) as runs_last_24h,
        avg(error_rate_percent) as avg_error_rate_24h,
        avg(throughput_rows_per_minute) as avg_throughput_24h,
        sum(case when quality_assessment = 'High Quality' then 1 else 0 end) as high_quality_runs_24h,
        count(case when status = 'failed' then 1 end) as failed_runs_24h,
        max(ended_at) as last_successful_run

    from {{ ref('stg_ingestion_runs') }}
    where started_at >= current_timestamp - interval '24 hours'
),

error_analysis as (
    select
        count(*) as errors_last_24h,
        count(distinct error_type) as unique_error_types_24h,
        sum(case when severity_level = 'Critical' then 1 else 0 end) as critical_errors_24h,
        sum(case when severity_level = 'High' then 1 else 0 end) as high_errors_24h,
        
        -- Most common error
        mode() within group (order by error_category) as most_common_error_category

    from {{ ref('stg_ingestion_errors') }}
    where created_at >= current_timestamp - interval '24 hours'
),

data_quality_metrics as (
    select
        count(*) as total_trades_last_7d,
        sum(case when price_outlier_flag then 1 else 0 end) as price_outliers_7d,
        sum(case when quantity_outlier_flag then 1 else 0 end) as quantity_outliers_7d,
        count(distinct symbol) as active_symbols_7d,
        count(distinct trader) as active_traders_7d,
        count(distinct broker) as active_brokers_7d

    from {{ ref('stg_trades') }}
    where execution_date >= current_date - interval '7 days'
),

final as (
    select
        current_date as metric_date,
        current_timestamp as calculated_at,
        
        -- Data freshness
        dsm.latest_trade_timestamp,
        dsm.hours_since_last_trade,
        case 
            when dsm.hours_since_last_trade <= 1 then 'Excellent'
            when dsm.hours_since_last_trade <= 4 then 'Good'
            when dsm.hours_since_last_trade <= 24 then 'Fair'
            else 'Poor'
        end as data_freshness_status,
        
        -- Volume health
        dsm.trades_today,
        dsm.volume_today,
        hc.avg_trades_7d,
        hc.avg_volume_7d,
        
        case 
            when dsm.trades_today >= hc.avg_trades_7d * 0.8 then 'Healthy'
            when dsm.trades_today >= hc.avg_trades_7d * 0.5 then 'Moderate'
            else 'Low'
        end as volume_health_status,
        
        -- Ingestion health
        rih.runs_last_24h,
        rih.avg_error_rate_24h,
        rih.avg_throughput_24h,
        rih.high_quality_runs_24h,
        rih.failed_runs_24h,
        rih.last_successful_run,
        
        case 
            when rih.failed_runs_24h = 0 and rih.avg_error_rate_24h <= 5 then 'Excellent'
            when rih.failed_runs_24h <= 1 and rih.avg_error_rate_24h <= 10 then 'Good'
            when rih.failed_runs_24h <= 2 and rih.avg_error_rate_24h <= 20 then 'Fair'
            else 'Poor'
        end as ingestion_health_status,
        
        -- Error health
        ea.errors_last_24h,
        ea.unique_error_types_24h,
        ea.critical_errors_24h,
        ea.high_errors_24h,
        ea.most_common_error_category,
        
        case 
            when ea.critical_errors_24h = 0 and ea.high_errors_24h <= 5 then 'Excellent'
            when ea.critical_errors_24h = 0 and ea.high_errors_24h <= 20 then 'Good'
            when ea.critical_errors_24h <= 1 and ea.high_errors_24h <= 50 then 'Fair'
            else 'Poor'
        end as error_health_status,
        
        -- Data quality health
        dqm.total_trades_last_7d,
        dqm.price_outliers_7d,
        dqm.quantity_outliers_7d,
        dqm.active_symbols_7d,
        dqm.active_traders_7d,
        dqm.active_brokers_7d,
        
        round((dqm.price_outliers_7d + dqm.quantity_outliers_7d)::numeric / 
              nullif(dqm.total_trades_last_7d, 0) * 100, 2) as outlier_percentage_7d,
        
        case 
            when (dqm.price_outliers_7d + dqm.quantity_outliers_7d)::numeric / 
                 nullif(dqm.total_trades_last_7d, 0) <= 0.01 then 'Excellent'
            when (dqm.price_outliers_7d + dqm.quantity_outliers_7d)::numeric / 
                 nullif(dqm.total_trades_last_7d, 0) <= 0.05 then 'Good'
            when (dqm.price_outliers_7d + dqm.quantity_outliers_7d)::numeric / 
                 nullif(dqm.total_trades_last_7d, 0) <= 0.10 then 'Fair'
            else 'Poor'
        end as data_quality_status,
        
        -- Overall system health score (0-100)
        case 
            when dsm.hours_since_last_trade <= 1 then 25
            when dsm.hours_since_last_trade <= 4 then 20
            when dsm.hours_since_last_trade <= 24 then 15
            else 0
        end +
        case 
            when dsm.trades_today >= hc.avg_trades_7d * 0.8 then 25
            when dsm.trades_today >= hc.avg_trades_7d * 0.5 then 15
            else 5
        end +
        case 
            when rih.failed_runs_24h = 0 and rih.avg_error_rate_24h <= 5 then 25
            when rih.failed_runs_24h <= 1 and rih.avg_error_rate_24h <= 10 then 20
            when rih.failed_runs_24h <= 2 and rih.avg_error_rate_24h <= 20 then 15
            else 5
        end +
        case 
            when ea.critical_errors_24h = 0 and ea.high_errors_24h <= 5 then 25
            when ea.critical_errors_24h = 0 and ea.high_errors_24h <= 20 then 20
            when ea.critical_errors_24h <= 1 and ea.high_errors_24h <= 50 then 15
            else 5
        end as overall_health_score,
        
        -- System status
        case 
            when (
                case 
                    when dsm.hours_since_last_trade <= 1 then 25
                    when dsm.hours_since_last_trade <= 4 then 20
                    when dsm.hours_since_last_trade <= 24 then 15
                    else 0
                end +
                case 
                    when dsm.trades_today >= hc.avg_trades_7d * 0.8 then 25
                    when dsm.trades_today >= hc.avg_trades_7d * 0.5 then 15
                    else 5
                end +
                case 
                    when rih.failed_runs_24h = 0 and rih.avg_error_rate_24h <= 5 then 25
                    when rih.failed_runs_24h <= 1 and rih.avg_error_rate_24h <= 10 then 20
                    when rih.failed_runs_24h <= 2 and rih.avg_error_rate_24h <= 20 then 15
                    else 5
                end +
                case 
                    when ea.critical_errors_24h = 0 and ea.high_errors_24h <= 5 then 25
                    when ea.critical_errors_24h = 0 and ea.high_errors_24h <= 20 then 20
                    when ea.critical_errors_24h <= 1 and ea.high_errors_24h <= 50 then 15
                    else 5
                end
            ) >= 90 then 'Excellent'
            when (
                case 
                    when dsm.hours_since_last_trade <= 1 then 25
                    when dsm.hours_since_last_trade <= 4 then 20
                    when dsm.hours_since_last_trade <= 24 then 15
                    else 0
                end +
                case 
                    when dsm.trades_today >= hc.avg_trades_7d * 0.8 then 25
                    when dsm.trades_today >= hc.avg_trades_7d * 0.5 then 15
                    else 5
                end +
                case 
                    when rih.failed_runs_24h = 0 and rih.avg_error_rate_24h <= 5 then 25
                    when rih.failed_runs_24h <= 1 and rih.avg_error_rate_24h <= 10 then 20
                    when rih.failed_runs_24h <= 2 and rih.avg_error_rate_24h <= 20 then 15
                    else 5
                end +
                case 
                    when ea.critical_errors_24h = 0 and ea.high_errors_24h <= 5 then 25
                    when ea.critical_errors_24h = 0 and ea.high_errors_24h <= 20 then 20
                    when ea.critical_errors_24h <= 1 and ea.high_errors_24h <= 50 then 15
                    else 5
                end
            ) >= 75 then 'Good'
            when (
                case 
                    when dsm.hours_since_last_trade <= 1 then 25
                    when dsm.hours_since_last_trade <= 4 then 20
                    when dsm.hours_since_last_trade <= 24 then 15
                    else 0
                end +
                case 
                    when dsm.trades_today >= hc.avg_trades_7d * 0.8 then 25
                    when dsm.trades_today >= hc.avg_trades_7d * 0.5 then 15
                    else 5
                end +
                case 
                    when rih.failed_runs_24h = 0 and rih.avg_error_rate_24h <= 5 then 25
                    when rih.failed_runs_24h <= 1 and rih.avg_error_rate_24h <= 10 then 20
                    when rih.failed_runs_24h <= 2 and rih.avg_error_rate_24h <= 20 then 15
                    else 5
                end +
                case 
                    when ea.critical_errors_24h = 0 and ea.high_errors_24h <= 5 then 25
                    when ea.critical_errors_24h = 0 and ea.high_errors_24h <= 20 then 20
                    when ea.critical_errors_24h <= 1 and ea.high_errors_24h <= 50 then 15
                    else 5
                end
            ) >= 50 then 'Fair'
            else 'Poor'
        end as overall_system_status

    from daily_system_metrics dsm
    cross join historical_comparison hc
    cross join recent_ingestion_health rih
    cross join error_analysis ea
    cross join data_quality_metrics dqm
)

select * from final

