select season, home, away, count(*) as n
from {{ ref('stg_results') }}
group by season, home, away
having n > 1
