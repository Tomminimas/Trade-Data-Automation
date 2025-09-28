{{
  config(
    materialized='table',
    unique_key='symbol'
  )
}}

with symbol_stats as (
    select
        symbol,
        count(*) as total_trades,
        count(distinct trader) as unique_traders,
        count(distinct broker) as unique_brokers,
        sum(case when side = 'BUY' then 1 else 0 end) as buy_trades,
        sum(case when side = 'SELL' then 1 else 0 end) as sell_trades,
        sum(trade_value) as total_volume,
        avg(price) as avg_price,
        min(price) as min_price,
        max(price) as max_price,
        avg(quantity) as avg_quantity,
        min(execution_ts) as first_trade_date,
        max(execution_ts) as last_trade_date,
        
        -- Price volatility (standard deviation)
        stddev(price) as price_volatility,
        
        -- Trading frequency (trades per day)
        count(*)::numeric / 
        greatest(
            extract(days from (max(execution_ts) - min(execution_ts))) + 1,
            1
        ) as avg_trades_per_day

    from {{ ref('stg_trades') }}
    group by symbol
),

symbol_categories as (
    select
        *,
        case 
            when total_volume >= 10000000 then 'High Volume'
            when total_volume >= 1000000 then 'Medium Volume'
            else 'Low Volume'
        end as volume_category,
        
        case 
            when avg_trades_per_day >= 100 then 'High Frequency'
            when avg_trades_per_day >= 10 then 'Medium Frequency'
            else 'Low Frequency'
        end as frequency_category,
        
        case 
            when price_volatility / nullif(avg_price, 0) > 0.1 then 'High Volatility'
            when price_volatility / nullif(avg_price, 0) > 0.05 then 'Medium Volatility'
            else 'Low Volatility'
        end as volatility_category,
        
        -- Calculate buy/sell ratio
        case 
            when sell_trades > 0 
            then round(buy_trades::numeric / sell_trades::numeric, 2)
            else null
        end as buy_sell_ratio

    from symbol_stats
)

select * from symbol_categories

