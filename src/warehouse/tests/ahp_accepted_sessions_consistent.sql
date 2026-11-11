-- A session marked accepted must have CR <= 0.10 (Saaty's limit), and the reverse.
select session_id, consistency_ratio, accepted
from {{ source('dss', 'ahp_session') }}
where accepted <> (consistency_ratio <= 0.10)
