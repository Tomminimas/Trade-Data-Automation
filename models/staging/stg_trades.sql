{{
  config(
    materialized='view',
    indexes=[
      {'columns': ['execution_ts'], 'type': 'btree'},
      {'columns': ['symbol'], 'type': 'btree'},
      {'columns': ['broker', 'trader'], 'type': 'btree'}
    ]
  )
}}

with source_data as (
    select * from {{ source('public', 'trades') }}
),

cleaned_trades as (
    select
        trade_id,
        execution_ts,
        upper(trim(symbol)) as symbol,
        upper(trim(side)) as side,
        quantity,
        price,
        quantity * price as trade_value,
        upper(trim(broker)) as broker,
        lower(trim(trader)) as trader,
        source_file,
        ingested_at,
        
        -- Derived fields
        date_trunc('day', execution_ts) as execution_date,
        extract(hour from execution_ts) as execution_hour,
        extract(dow from execution_ts) as execution_dow, -- 0=Sunday, 6=Saturday
        case 
            when extract(dow from execution_ts) in (0, 6) then 'Weekend'
            when extract(hour from execution_ts) between 9 and 16 then 'Market Hours'
            else 'After Hours'
        end as trading_session,
        
        -- Data quality flags
        case 
            when price < {{ var('min_price') }} or price > {{ var('max_price') }} then true
            else false
        end as price_outlier_flag,
        
        case 
            when quantity < {{ var('min_quantity') }} or quantity > {{ var('max_quantity') }} then true
            else false
        end as quantity_outlier_flag,
        
        -- Business logic fields
        case 
            when side = 'BUY' then quantity * price
            else -(quantity * price)
        end as net_value,
        
        -- Categorize trade size
        case 
            when quantity < 100 then 'Small'
            when quantity < 1000 then 'Medium'
            when quantity < 10000 then 'Large'
            else 'Block'
        end as trade_size_category

    from source_data
)

select * from cleaned_trades

-- Data quality check: ensure no duplicate trades
{{ dbt_utils.group_by(n=11) }}
having count(*) = 1

