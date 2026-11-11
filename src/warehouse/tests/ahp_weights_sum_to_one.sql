-- Every AHP session's weights add up to 1. Returns the sessions that do not.
select session_id, sum(weight) as total
from {{ source('dss', 'ahp_weight') }}
group by session_id
having abs(sum(weight) - 1) > 1e-6
