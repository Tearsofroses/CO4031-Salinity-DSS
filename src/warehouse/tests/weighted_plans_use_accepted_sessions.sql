-- A plan solved with AHP weights must use an accepted AHP-P session.
select r.run_id, r.ahp_session_id, s.purpose, s.accepted
from {{ source('dss', 'plan_run') }} as r
join {{ source('dss', 'ahp_session') }} as s on s.session_id = r.ahp_session_id
where r.objective = 'weighted' and (s.purpose <> 'plan' or not s.accepted)
