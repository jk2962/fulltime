-- Mirror of the locked CSVs in git (the audit record). Append-only source.
select
  season, source_path, match_id, matchday, kickoff_utc, home, away,
  p_home, p_draw, p_away, exp_home_goals, exp_away_goals,
  model_version, prior_strength, forecast_made_at, lock_commit, lock_reason,
  coalesce(lock_reason = 'retrospective', false) as is_retro
from {{ source('raw', 'forecasts') }}
