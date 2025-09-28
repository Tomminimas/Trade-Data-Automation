{{
  config(
    materialized='table',
    unique_key='trader'
  )
}}

with trader_stats as (
    select
        trader,
        count(*) as total_trades,
        count(distinct symbol) as unique_symbols,
        count(distinct broker) as unique_brokers,
        sum(case when side = 'BUY' then 1 else 0 end) as buy_trades,
        sum(case when side = 'SELL' then 1 else 0 end) as sell_trades,
        sum(trade_value) as total_volume,
        avg(trade_value) as avg_trade_value,
        min(trade_value) as min_trade_value,
        max(trade_value) as max_trade_value,
        min(execution_ts) as first_trade_date,
        max(execution_ts) as last_trade_date,
        
        -- Risk metrics
        stddev(trade_value) as trade_value_volatility,
        
        -- Trading patterns
        count(distinct date_trunc('day', execution_ts)) as active_days,
        
        -- Performance during different sessions
        sum(case when trading_session = 'Market Hours' then 1 else 0 end) as market_hours_trades,
        sum(case when trading_session = 'After Hours' then 1 else 0 end) as after_hours_trades,
        sum(case when trading_session = 'Weekend' then 1 else 0 end) as weekend_trades

    from {{ ref('stg_trades') }}
    group by trader
),

trader_categories as (
    select
        *,
        -- Trading frequency
        total_trades::numeric / 
        greatest(
            extract(days from (last_trade_date - first_trade_date)) + 1,
            1
        ) as avg_trades_per_day,
        
        -- Portfolio diversification
        case 
            when unique_symbols >= 20 then 'Highly Diversified'
            when unique_symbols >= 10 then 'Moderately Diversified'
            when unique_symbols >= 5 then 'Somewhat Diversified'
            else 'Concentrated'
        end as diversification_level,
        
        -- Trading volume category
        case 
            when total_volume >= 50000000 then 'High Volume Trader'
            when total_volume >= 10000000 then 'Medium Volume Trader'
            else 'Low Volume Trader'
        end as volume_category,
        
        -- Trading style based on trade size
        case 
            when avg_trade_value >= 100000 then 'Large Block Trader'
            when avg_trade_value >= 10000 then 'Institutional Trader'
            else 'Retail Trader'
        end as trader_type,
        
        -- Activity level
        case 
            when total_trades >= 1000 then 'Very Active'
            when total_trades >= 100 then 'Active'
            when total_trades >= 10 then 'Moderate'
            else 'Infrequent'
        end as activity_level,
        
        -- Buy/sell preference
        case 
            when buy_trades > sell_trades * 1.5 then 'Buy Oriented'
            when sell_trades > buy_trades * 1.5 then 'Sell Oriented'
            else 'Balanced'
        end as trading_bias,
        
        -- Risk profile based on volatility
        case 
            when trade_value_volatility / nullif(avg_trade_value, 0) > 2 then 'High Risk'
            when trade_value_volatility / nullif(avg_trade_value, 0) > 1 then 'Medium Risk'
            else 'Low Risk'
        end as risk_profile

    from trader_stats
)

select * from trader_categories

