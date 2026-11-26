-- Closing odds per match, first source with all three prices
-- (same priority as ingest.ODDS_SOURCES). Benchmark only, never a model input.
with typed as (
  select
    concat('20', substr(r.season_code, 1, 2), '-', substr(r.season_code, 3, 2)) as season,
    h.canonical as home,
    a.canonical as away,
    cast(r.PSCH as float64) as psch, cast(r.PSCD as float64) as pscd, cast(r.PSCA as float64) as psca,
    cast(r.AvgCH as float64) as avgch, cast(r.AvgCD as float64) as avgcd, cast(r.AvgCA as float64) as avgca,
    cast(r.AvgH as float64) as avgh, cast(r.AvgD as float64) as avgd, cast(r.AvgA as float64) as avga
  from {{ source('raw', 'results') }} r
  left join {{ source('raw', 'teams') }} h on h.fd_couk_name = r.HomeTeam
  left join {{ source('raw', 'teams') }} a on a.fd_couk_name = r.AwayTeam
),
picked as (
  select
    *,
    case
      when psch is not null and pscd is not null and psca is not null then 'pinnacle_close'
      when avgch is not null and avgcd is not null and avgca is not null then 'avg_close'
      when avgh is not null and avgd is not null and avga is not null then 'avg_open'
      else 'none'
    end as odds_source
  from typed
)
select
  season, home, away, odds_source,
  case odds_source when 'pinnacle_close' then psch when 'avg_close' then avgch when 'avg_open' then avgh end as odds_home,
  case odds_source when 'pinnacle_close' then pscd when 'avg_close' then avgcd when 'avg_open' then avgd end as odds_draw,
  case odds_source when 'pinnacle_close' then psca when 'avg_close' then avgca when 'avg_open' then avga end as odds_away
from picked
