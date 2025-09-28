{% macro calculate_trade_value(quantity, price) %}
    {{ quantity }} * {{ price }}
{% endmacro %}

{% macro calculate_net_value(side, quantity, price) %}
    case 
        when {{ side }} = 'BUY' then {{ quantity }} * {{ price }}
        else -({{ quantity }} * {{ price }})
    end
{% endmacro %}

{% macro categorize_trade_size(quantity) %}
    case 
        when {{ quantity }} < 100 then 'Small'
        when {{ quantity }} < 1000 then 'Medium'
        when {{ quantity }} < 10000 then 'Large'
        else 'Block'
    end
{% endmacro %}

{% macro is_market_hours(timestamp_col) %}
    case 
        when extract(dow from {{ timestamp_col }}) in (0, 6) then 'Weekend'
        when extract(hour from {{ timestamp_col }}) between 9 and 16 then 'Market Hours'
        else 'After Hours'
    end
{% endmacro %}

{% macro calculate_buy_sell_ratio(buy_count, sell_count) %}
    case 
        when {{ sell_count }} > 0 
        then round({{ buy_count }}::numeric / {{ sell_count }}::numeric, 2)
        else null
    end
{% endmacro %}

{% macro is_outlier(value_col, min_threshold, max_threshold) %}
    case 
        when {{ value_col }} < {{ min_threshold }} or {{ value_col }} > {{ max_threshold }} then true
        else false
    end
{% endmacro %}

{% macro calculate_coefficient_of_variation(stddev_col, mean_col) %}
    round({{ stddev_col }} / nullif({{ mean_col }}, 0), 2)
{% endmacro %}

{% macro categorize_performance(percentile_col) %}
    case 
        when {{ percentile_col }} >= 0.9 then 'Top 10%'
        when {{ percentile_col }} >= 0.75 then 'Top 25%'
        when {{ percentile_col }} >= 0.5 then 'Above Average'
        else 'Below Average'
    end
{% endmacro %}

{% macro calculate_error_rate(failed_count, total_count) %}
    case 
        when {{ total_count }} > 0 
        then round(({{ failed_count }}::numeric / {{ total_count }}::numeric) * 100, 2)
        else 0
    end
{% endmacro %}

{% macro assess_data_quality(error_rate) %}
    case 
        when {{ error_rate }} <= 1 then 'Excellent'
        when {{ error_rate }} <= 5 then 'Good'
        when {{ error_rate }} <= 10 then 'Fair'
        else 'Poor'
    end
{% endmacro %}

{% macro get_business_days_between(start_date, end_date) %}
    (
        select count(*)
        from generate_series({{ start_date }}::date, {{ end_date }}::date, '1 day'::interval) as day
        where extract(dow from day) between 1 and 5
    )
{% endmacro %}

{% macro safe_divide(numerator, denominator, default_value=0) %}
    case 
        when {{ denominator }} = 0 or {{ denominator }} is null then {{ default_value }}
        else {{ numerator }}::numeric / {{ denominator }}::numeric
    end
{% endmacro %}

