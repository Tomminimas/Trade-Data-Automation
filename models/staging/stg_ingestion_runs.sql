{{
  config(
    materialized='view'
  )
}}

with source_data as (
    select * from {{ source('public', 'ingestion_runs') }}
),

enhanced_runs as (
    select
        run_id,
        started_at,
        ended_at,
        status,
        rows_total,
        rows_loaded,
        rows_failed,
        
        -- Calculated fields
        case 
            when ended_at is not null and started_at is not null
            then extract(epoch from (ended_at - started_at))
            else null
        end as duration_seconds,
        
        case 
            when rows_total > 0 
            then round((rows_failed::numeric / rows_total::numeric) * 100, 2)
            else 0
        end as error_rate_percent,
        
        case 
            when rows_total > 0 
            then round((rows_loaded::numeric / rows_total::numeric) * 100, 2)
            else 0
        end as success_rate_percent,
        
        -- Throughput calculation (rows per minute)
        case 
            when ended_at is not null and started_at is not null 
                and extract(epoch from (ended_at - started_at)) > 0
            then round(
                rows_loaded::numeric / 
                (extract(epoch from (ended_at - started_at)) / 60), 
                2
            )
            else null
        end as throughput_rows_per_minute,
        
        -- Categorize run size
        case 
            when rows_total < 1000 then 'Small'
            when rows_total < 10000 then 'Medium'
            when rows_total < 100000 then 'Large'
            else 'Massive'
        end as run_size_category,
        
        -- Run quality assessment
        case 
            when status = 'completed' and (rows_failed::numeric / nullif(rows_total, 0)) <= {{ var('error_threshold') }}
                then 'High Quality'
            when status = 'completed' and (rows_failed::numeric / nullif(rows_total, 0)) <= 0.1
                then 'Good Quality'
            when status = 'completed'
                then 'Poor Quality'
            when status = 'failed'
                then 'Failed'
            else 'Unknown'
        end as quality_assessment,
        
        -- Time categorization
        date_trunc('day', started_at) as run_date,
        extract(hour from started_at) as run_hour,
        extract(dow from started_at) as run_dow

    from source_data
)

select * from enhanced_runs

