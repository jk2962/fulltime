-- Each lock file is mirrored once: one row per match, all from a single load.
-- A file loaded twice or rewritten in place shows up here.
select source_path, match_id
from {{ source('raw', 'forecasts') }}
group by source_path, match_id
having count(*) > 1
union all
select source_path, null
from {{ source('raw', 'forecasts') }}
group by source_path
having count(distinct _loaded_at) > 1
