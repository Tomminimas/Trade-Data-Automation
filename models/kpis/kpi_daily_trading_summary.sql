{{
  config(
    materialized='table',
    unique_key='trade_date',
    post_hook="create index if not exists idx_kpi_daily_trading_summary_date on {{ this }} (trade_date desc)"
  )
}}

with daily_trades as (
    select
        execution_date as trade_date,
        count(*) as total_trades,
        count(distinct symbol) as unique_symbols,
        count(distinct trader) as unique_traders,
        count(distinct broker) as unique_brokers,
        
        -- Volume metrics
        sum(trade_value) as total_volume,
        avg(trade_value) as avg_trade_value,
        median(trade_value) as median_trade_value,
        max(trade_value) as max_trade_value,
        
        -- Side breakdown
        sum(case when side = 'BUY' then 1 else 0 end) as buy_trades,
        sum(case when side = 'SELL' then 1 else 0 end) as sell_trades,
        sum(case when side = 'BUY' then trade_value else 0 end) as buy_volume,
        sum(case when side = 'SELL' then trade_value else 0 end) as sell_volume,
        
        -- Session breakdown
        sum(case when trading_session = 'Market Hours' then 1 else 0 end) as market_hours_trades,
        sum(case when trading_session = 'After Hours' then 1 else 0 end) as after_hours_trades,
        sum(case when trading_session = 'Weekend' then 1 else 0 end) as weekend_trades,
        
        -- Size category breakdown
        sum(case when trade_size_category = 'Small' then 1 else 0 end) as small_trades,
        sum(case when trade_size_category = 'Medium' then 1 else 0 end) as medium_trades,
        sum(case when trade_size_category = 'Large' then 1 else 0 end) as large_trades,
        sum(case when trade_size_category = 'Block' then 1 else 0 end) as block_trades,
        
        -- Data quality metrics
        sum(case when price_outlier_flag then 1 else 0 end) as price_outliers,
        sum(case when quantity_outlier_flag then 1 else 0 end) as quantity_outliers

    from {{ ref('stg_trades') }}
    group by execution_date
),

daily_ingestion as (
    select
        run_date as trade_date,
        count(*) as ingestion_runs,
        sum(rows_total) as total_rows_processed,
        sum(rows_loaded) as total_rows_loaded,
        sum(rows_failed) as total_rows_failed,
        avg(error_rate_percent) as avg_error_rate,
        avg(throughput_rows_per_minute) as avg_throughput,
        sum(case when quality_assessment = 'High Quality' then 1 else 0 end) as high_quality_runs,
        avg(duration_seconds) as avg_processing_time_seconds

    from {{ ref('stg_ingestion_runs') }}
    where status = 'completed'
    group by run_date
),

daily_errors as (
    select
        error_date as trade_date,
        count(*) as total_errors,
        count(distinct error_type) as unique_error_types,
        sum(case when severity_level = 'Critical' then 1 else 0 end) as critical_errors,
        sum(case when severity_level = 'High' then 1 else 0 end) as high_severity_errors,
        sum(case when during_business_hours then 1 else 0 end) as business_hours_errors

    from {{ ref('stg_ingestion_errors') }}
    group by error_date
),

final as (
    select
        t.trade_date,
        
        -- Trading metrics
        coalesce(t.total_trades, 0) as total_trades,
        coalesce(t.unique_symbols, 0) as unique_symbols,
        coalesce(t.unique_traders, 0) as unique_traders,
        coalesce(t.unique_brokers, 0) as unique_brokers,
        coalesce(t.total_volume, 0) as total_volume,
        coalesce(t.avg_trade_value, 0) as avg_trade_value,
        coalesce(t.median_trade_value, 0) as median_trade_value,
        coalesce(t.max_trade_value, 0) as max_trade_value,
        
        -- Side metrics
        coalesce(t.buy_trades, 0) as buy_trades,
        coalesce(t.sell_trades, 0) as sell_trades,
        coalesce(t.buy_volume, 0) as buy_volume,
        coalesce(t.sell_volume, 0) as sell_volume,
        case 
            when t.sell_trades > 0 
            then round(t.buy_trades::numeric / t.sell_trades::numeric, 2)
            else null
        end as buy_sell_ratio,
        
        -- Session metrics
        coalesce(t.market_hours_trades, 0) as market_hours_trades,
        coalesce(t.after_hours_trades, 0) as after_hours_trades,
        coalesce(t.weekend_trades, 0) as weekend_trades,
        
        -- Size metrics
        coalesce(t.small_trades, 0) as small_trades,
        coalesce(t.medium_trades, 0) as medium_trades,
        coalesce(t.large_trades, 0) as large_trades,
        coalesce(t.block_trades, 0) as block_trades,
        
        -- Data quality metrics
        coalesce(t.price_outliers, 0) as price_outliers,
        coalesce(t.quantity_outliers, 0) as quantity_outliers,
        
        -- Ingestion metrics
        coalesce(i.ingestion_runs, 0) as ingestion_runs,
        coalesce(i.total_rows_processed, 0) as total_rows_processed,
        coalesce(i.total_rows_loaded, 0) as total_rows_loaded,
        coalesce(i.total_rows_failed, 0) as total_rows_failed,
        coalesce(i.avg_error_rate, 0) as avg_error_rate,
        coalesce(i.avg_throughput, 0) as avg_throughput,
        coalesce(i.high_quality_runs, 0) as high_quality_runs,
        coalesce(i.avg_processing_time_seconds, 0) as avg_processing_time_seconds,
        
        -- Error metrics
        coalesce(e.total_errors, 0) as total_errors,
        coalesce(e.unique_error_types, 0) as unique_error_types,
        coalesce(e.critical_errors, 0) as critical_errors,
        coalesce(e.high_severity_errors, 0) as high_severity_errors,
        coalesce(e.business_hours_errors, 0) as business_hours_errors,
        
        -- Calculated KPIs
        case 
            when t.total_trades > 0 
            then round((t.price_outliers + t.quantity_outliers)::numeric / t.total_trades::numeric * 100, 2)
            else 0
        end as data_quality_score,
        
        case 
            when i.ingestion_runs > 0 
            then round(i.high_quality_runs::numeric / i.ingestion_runs::numeric * 100, 2)
            else 0
        end as ingestion_quality_score

    from daily_trades t
    full outer join daily_ingestion i on t.trade_date = i.trade_date
    full outer join daily_errors e on coalesce(t.trade_date, i.trade_date) = e.trade_date
    where coalesce(t.trade_date, i.trade_date, e.trade_date) is not null
)

select * from final
order by trade_date desc

