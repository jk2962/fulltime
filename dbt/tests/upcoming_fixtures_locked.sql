-- Missed-kickoff alarm, the warehouse twin of `pipeline.run --assert-locked`:
-- a fixture kicking off within 2h with no locked forecast for that date
-- (same 1-day reschedule tolerance as run.lock_units).
{{ config(tags=['alarm']) }}
select fx.*
from {{ ref('stg_fixtures') }} fx
where fx.kickoff_utc > current_timestamp()
  and fx.kickoff_utc < timestamp_add(current_timestamp(), interval 2 hour)
  and not exists (
    select 1 from {{ ref('stg_forecasts') }} f
    where f.home = fx.home and f.away = fx.away
      and abs(timestamp_diff(f.kickoff_utc, fx.kickoff_utc, minute)) <= 24 * 60
  )
