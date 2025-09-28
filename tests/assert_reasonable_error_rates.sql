-- Test to ensure error rates are within reasonable bounds (0-100%)
select
    run_id,
    error_rate_percent,
    success_rate_percent
from {{ ref('stg_ingestion_runs') }}
where 
    error_rate_percent < 0 
    or error_rate_percent > 100 
    or success_rate_percent < 0 
    or success_rate_percent > 100

