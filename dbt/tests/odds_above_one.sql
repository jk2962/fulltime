-- validate_odds: every price present must be > 1.0.
select * from {{ ref('stg_odds') }}
where odds_home <= 1 or odds_draw <= 1 or odds_away <= 1
