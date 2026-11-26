-- Played matches with result and de-vigged market probabilities
-- (proportional, as baselines.bookmaker_probs).
select
  r.season, r.kickoff_utc, r.home, r.away, r.home_goals, r.away_goals,
  case when r.home_goals > r.away_goals then 'H' when r.home_goals = r.away_goals then 'D' else 'A' end as outcome,
  o.odds_source, o.odds_home, o.odds_draw, o.odds_away,
  (1 / o.odds_home) / (1 / o.odds_home + 1 / o.odds_draw + 1 / o.odds_away) as book_home,
  (1 / o.odds_draw) / (1 / o.odds_home + 1 / o.odds_draw + 1 / o.odds_away) as book_draw,
  (1 / o.odds_away) / (1 / o.odds_home + 1 / o.odds_draw + 1 / o.odds_away) as book_away
from {{ ref('stg_results') }} r
join {{ ref('stg_odds') }} o using (season, home, away)
