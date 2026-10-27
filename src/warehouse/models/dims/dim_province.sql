-- SCD Type 2 for the 2025 merger (63 -> 34 provinces): each pre-merger province keeps a
-- historical row up to the merger, and each merged province has a current row from then on.
-- Facts look up the row valid on their date; history rolls up via new_province_name.
with versions as (
    select
        cast(old_province_code as varchar) as province_code,
        old_province_name as province_name,
        nso_area,
        new_province_name,
        date '1900-01-01' as valid_from,
        cast(merged_on as date) - 1 as valid_to,
        false as is_current
    from {{ ref('province_mapping') }}
    union all
    select distinct
        'new_' || new_province_name,
        new_province_name,
        cast(null as varchar),
        new_province_name,
        cast(merged_on as date),
        date '9999-12-31',
        true
    from {{ ref('province_mapping') }}
)
select row_number() over (order by valid_from, province_code) as province_key, *
from versions
