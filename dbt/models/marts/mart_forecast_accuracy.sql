-- One row per scored forecast: model and market RPS, as run.score_forecasts.
-- A forecast counts only for the date the match was actually played
-- (within run.RESCHEDULE_TOLERANCE = 1 day). Naive RPS stays in scores.csv.
select
  f.season, f.matchday, f.match_id, f.source_path, f.home, f.away, f.kickoff_utc,
  f.forecast_made_at, f.lock_commit, f.model_version, f.is_retro,
  m.home_goals, m.away_goals, m.outcome, m.odds_source,
  {{ rps('f.p_home', 'f.p_draw', 'm.outcome') }} as rps_model,
  {{ rps('m.book_home', 'm.book_draw', 'm.outcome') }} as rps_bookmaker
from {{ ref('stg_forecasts') }} f
join {{ ref('fct_matches') }} m using (season, home, away)
where abs(timestamp_diff(m.kickoff_utc, f.kickoff_utc, minute)) <= 24 * 60
