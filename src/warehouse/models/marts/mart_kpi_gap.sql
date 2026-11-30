-- Gap analysis: current value against target for each KPI (Home page, report Section 2.3).
-- gap = current - target, in the KPI's unit; met is null when the KPI has no number.
select
    t.kpi_code,
    t.goal,
    t.kpi,
    c.scope,
    c.period,
    c.current_value,
    t.target_value,
    t.unit,
    t.direction,
    round((c.current_value - t.target_value)::numeric, 2)::double precision as gap,
    case
        when c.current_value is null or t.target_value is null then null
        when t.direction = 'at_most' then c.current_value <= t.target_value
        when t.direction = 'at_least' then c.current_value >= t.target_value
    end as met,
    c.how_measured,
    t.target_source,
    c.source_key,
    c.evidence_id,
    c.note
from {{ ref('kpi_target') }} as t
left join {{ ref('mart_kpi_current') }} as c using (kpi_code)
