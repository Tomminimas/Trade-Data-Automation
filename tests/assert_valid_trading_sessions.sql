-- Test to ensure trading sessions are properly categorized
select
    trade_id,
    execution_ts,
    execution_dow,
    execution_hour,
    trading_session
from {{ ref('stg_trades') }}
where trading_session not in ('Market Hours', 'After Hours', 'Weekend')

