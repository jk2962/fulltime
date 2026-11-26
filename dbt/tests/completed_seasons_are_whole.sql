-- validate_completed_season: 380 matches, 20 teams, 19 home and 19 away each.
with home as (
  select season, home as team, count(*) as n from {{ ref('stg_results') }}
  where season != (select max(season) from {{ ref('stg_results') }}) group by 1, 2
),
away as (
  select season, away as team, count(*) as n from {{ ref('stg_results') }}
  where season != (select max(season) from {{ ref('stg_results') }}) group by 1, 2
),
seasons as (
  select season, count(*) as matches from {{ ref('stg_results') }}
  where season != (select max(season) from {{ ref('stg_results') }}) group by 1
)
select season, 'matches' as problem from seasons where matches != 380
union all
select season, 'teams' from home group by season having count(*) != 20
union all
select season, concat(team, ' home ', cast(n as string)) from home where n != 19
union all
select season, concat(team, ' away ', cast(n as string)) from away where n != 19
