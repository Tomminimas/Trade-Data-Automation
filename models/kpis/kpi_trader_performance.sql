{{
  config(
    materialized='table',
    unique_key='trader'
  )
}}

with trader_base_metrics as (
    select
        trader,
        count(*) as total_trades,
        sum(trade_value) as total_volume,
        avg(trade_value) as avg_trade_size,
        count(distinct symbol) as symbols_traded,
        count(distinct execution_date) as active_days,
        min(execution_ts) as first_trade_date,
        max(execution_ts) as last_trade_date,
        
        -- Side analysis
        sum(case when side = 'BUY' then 1 else 0 end) as buy_trades,
        sum(case when side = 'SELL' then 1 else 0 end) as sell_trades,
        sum(case when side = 'BUY' then trade_value else 0 end) as buy_volume,
        sum(case when side = 'SELL' then trade_value else 0 end) as sell_volume,
        
        -- Risk metrics
        stddev(trade_value) as trade_size_volatility,
        
        -- Quality metrics
        sum(case when price_outlier_flag then 1 else 0 end) as price_outlier_trades,
        sum(case when quantity_outlier_flag then 1 else 0 end) as quantity_outlier_trades

    from {{ ref('stg_trades') }}
    group by trader
),

trader_rolling_metrics as (
    select
        trader,
        -- 30-day rolling metrics
        avg(case 
            when execution_ts >= current_date - interval '30 days' 
            then trade_value 
        end) as avg_trade_size_30d,
        
        count(case 
            when execution_ts >= current_date - interval '30 days' 
            then 1 
        end) as trades_last_30d,
        
        sum(case 
            when execution_ts >= current_date - interval '30 days' 
            then trade_value 
            else 0 
        end) as volume_last_30d,
        
        -- 7-day rolling metrics
        count(case 
            when execution_ts >= current_date - interval '7 days' 
            then 1 
        end) as trades_last_7d,
        
        sum(case 
            when execution_ts >= current_date - interval '7 days' 
            then trade_value 
            else 0 
        end) as volume_last_7d

    from {{ ref('stg_trades') }}
    group by trader
),

trader_rankings as (
    select
        trader,
        total_trades,
        total_volume,
        
        -- Rank traders by various metrics
        row_number() over (order by total_volume desc) as volume_rank,
        row_number() over (order by total_trades desc) as trade_count_rank,
        row_number() over (order by avg_trade_size desc) as avg_trade_size_rank,
        row_number() over (order by symbols_traded desc) as diversification_rank,
        
        -- Percentile rankings
        percent_rank() over (order by total_volume) as volume_percentile,
        percent_rank() over (order by total_trades) as trade_count_percentile,
        percent_rank() over (order by symbols_traded) as diversification_percentile

    from trader_base_metrics
),

final as (
    select
        b.trader,
        b.total_trades,
        b.total_volume,
        b.avg_trade_size,
        b.symbols_traded,
        b.active_days,
        b.first_trade_date,
        b.last_trade_date,
        
        -- Activity metrics
        b.total_trades::numeric / greatest(
            extract(days from (b.last_trade_date - b.first_trade_date)) + 1,
            1
        ) as avg_trades_per_day,
        
        b.total_volume / greatest(b.active_days, 1) as avg_daily_volume,
        
        -- Side preference
        case 
            when b.sell_trades > 0 
            then round(b.buy_trades::numeric / b.sell_trades::numeric, 2)
            else null
        end as buy_sell_ratio,
        
        round(b.buy_volume / nullif(b.total_volume, 0) * 100, 1) as buy_volume_pct,
        
        -- Risk and quality metrics
        round(b.trade_size_volatility / nullif(b.avg_trade_size, 0), 2) as coefficient_of_variation,
        
        round((b.price_outlier_trades + b.quantity_outlier_trades)::numeric / 
              b.total_trades::numeric * 100, 2) as outlier_trade_pct,
        
        -- Recent activity
        r.trades_last_30d,
        r.volume_last_30d,
        r.avg_trade_size_30d,
        r.trades_last_7d,
        r.volume_last_7d,
        
        -- Rankings
        rk.volume_rank,
        rk.trade_count_rank,
        rk.avg_trade_size_rank,
        rk.diversification_rank,
        
        round(rk.volume_percentile * 100, 1) as volume_percentile,
        round(rk.trade_count_percentile * 100, 1) as trade_count_percentile,
        round(rk.diversification_percentile * 100, 1) as diversification_percentile,
        
        -- Performance categories
        case 
            when rk.volume_percentile >= 0.9 then 'Top 10%'
            when rk.volume_percentile >= 0.75 then 'Top 25%'
            when rk.volume_percentile >= 0.5 then 'Above Average'
            else 'Below Average'
        end as volume_performance_tier,
        
        case 
            when r.trades_last_30d = 0 then 'Inactive'
            when r.trades_last_30d >= 100 then 'Very Active'
            when r.trades_last_30d >= 20 then 'Active'
            else 'Low Activity'
        end as recent_activity_level,
        
        -- Trend analysis
        case 
            when r.avg_trade_size_30d > b.avg_trade_size * 1.1 then 'Increasing Size'
            when r.avg_trade_size_30d < b.avg_trade_size * 0.9 then 'Decreasing Size'
            else 'Stable Size'
        end as trade_size_trend

    from trader_base_metrics b
    left join trader_rolling_metrics r on b.trader = r.trader
    left join trader_rankings rk on b.trader = rk.trader
)

select * from final
order by total_volume desc

