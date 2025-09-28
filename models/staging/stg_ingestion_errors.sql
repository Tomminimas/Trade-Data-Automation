{{
  config(
    materialized='view'
  )
}}

with source_data as (
    select * from {{ source('public', 'ingestion_errors') }}
),

enhanced_errors as (
    select
        error_id,
        run_id,
        row_number,
        column_name as column,
        message,
        error_type,
        raw_payload,
        created_at,
        
        -- Extract common error patterns
        case 
            when lower(message) like '%null%' or lower(message) like '%missing%' 
                then 'Missing Data'
            when lower(message) like '%format%' or lower(message) like '%invalid%' 
                then 'Format Error'
            when lower(message) like '%duplicate%' or lower(message) like '%unique%' 
                then 'Duplicate Data'
            when lower(message) like '%constraint%' or lower(message) like '%validation%' 
                then 'Validation Error'
            when lower(message) like '%type%' or lower(message) like '%cast%' 
                then 'Data Type Error'
            else 'Other'
        end as error_category,
        
        -- Severity assessment
        case 
            when error_type = 'system' then 'Critical'
            when error_type = 'database' then 'High'
            when error_type = 'validation' and lower(message) like '%null%' then 'High'
            when error_type = 'validation' then 'Medium'
            when error_type = 'transformation' then 'Medium'
            else 'Low'
        end as severity_level,
        
        -- Time fields
        date_trunc('day', created_at) as error_date,
        extract(hour from created_at) as error_hour,
        
        -- Check if error is in business hours
        case 
            when extract(hour from created_at) between 9 and 17 
                and extract(dow from created_at) between 1 and 5
                then true
            else false
        end as during_business_hours

    from source_data
)

select * from enhanced_errors

