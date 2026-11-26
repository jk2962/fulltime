select match_id, matchday, kickoff_utc, home, away, fixtures_source
from {{ source('raw', 'fixtures') }}
