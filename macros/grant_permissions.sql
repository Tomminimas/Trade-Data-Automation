{% macro grant_select_on_schemas(schemas, role) %}
  {% if execute %}
    {% for schema in schemas %}
      {% set grant_sql %}
        grant select on all tables in schema {{ schema }} to {{ role }};
        grant usage on schema {{ schema }} to {{ role }};
      {% endset %}
      
      {% do log("Granting permissions on schema " ~ schema ~ " to role " ~ role, info=True) %}
      {% do run_query(grant_sql) %}
    {% endfor %}
  {% endif %}
{% endmacro %}

