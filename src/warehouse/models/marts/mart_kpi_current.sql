-- Gap analysis (report Section 2.3): the current value of each KPI, measured or cited.
-- Cited values come from secondary sources (seed kpi_evidence, docs/reference/stakeholder-evidence.md).
-- Where the share needs a denominator the warehouse has, it is computed here: rice damaged by
-- salinity (cited hectares) over the winter-spring rice planted that year (NSO, mart_rice_season).
with evidence as (
    select * from {{ ref('kpi_evidence') }}
),

planted as (
    select former_province, year, planted_area_kha
    from {{ ref('mart_rice_season') }}
    where season = 'winter_spring'
)

select
    e.kpi_code,
    e.scope,
    e.period,
    case
        when e.kpi_code = 'G5_rice_damaged_share'
            then round((100 * e.value / (p.planted_area_kha * 1000))::numeric, 2)::double precision
        else e.value
    end as current_value,
    case when e.kpi_code = 'G5_rice_damaged_share' then '% of planted area' else e.unit end
        as unit,
    case
        when e.kpi_code = 'G5_rice_damaged_share' then 'cited hectares / warehouse planted area'
        when e.value is null then 'qualitative (cited)'
        else 'cited'
    end as how_measured,
    e.value as cited_value,
    e.unit as cited_unit,
    p.planted_area_kha as dw_planted_area_kha,
    e.source_key,
    e.evidence_id,
    e.note
from evidence as e
left join planted as p
    on p.former_province = e.former_province and p.year = e.dw_year
