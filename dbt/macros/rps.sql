{# RPS for one H/D/A forecast, same formula as pipeline/scoring.rps_many. #}
{% macro rps(h, d, o) %}
  0.5 * (
    pow({{ h }} - if({{ o }} = 'H', 1, 0), 2)
    + pow({{ h }} + {{ d }} - if({{ o }} in ('H', 'D'), 1, 0), 2)
  )
{% endmacro %}
