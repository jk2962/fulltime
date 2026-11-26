-- The warehouse version of run.score_forecasts' late-lock check.
-- Retrospective forecasts are after the fact by design.
select * from {{ ref('stg_forecasts') }}
where not is_retro and forecast_made_at >= kickoff_utc
