-- Test to ensure all trade values are positive
select
    trade_id,
    symbol,
    quantity,
    price,
    trade_value
from {{ ref('stg_trades') }}
where trade_value <= 0

