select
  season, matchday, is_retro,
  count(*) as matches,
  avg(rps_model) as mean_rps_model,
  avg(rps_bookmaker) as mean_rps_bookmaker
from {{ ref('mart_forecast_accuracy') }}
group by season, matchday, is_retro
