-- One row per played match, as ingest.standardize_season builds it (without odds).
-- Kickoffs in the source are UK local time; BigQuery applies GMT/BST.
select
  concat('20', substr(r.season_code, 1, 2), '-', substr(r.season_code, 3, 2)) as season,
  timestamp(
    datetime(parse_date('%d/%m/%Y', r.Date), parse_time('%H:%M', r.Time)),
    'Europe/London'
  ) as kickoff_utc,
  h.canonical as home,
  a.canonical as away,
  cast(r.FTHG as int64) as home_goals,
  cast(r.FTAG as int64) as away_goals
from {{ source('raw', 'results') }} r
left join {{ source('raw', 'teams') }} h on h.fd_couk_name = r.HomeTeam
left join {{ source('raw', 'teams') }} a on a.fd_couk_name = r.AwayTeam
