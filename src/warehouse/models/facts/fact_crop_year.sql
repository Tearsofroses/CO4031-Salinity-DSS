-- Grain: one NSO measure (table) x former province x year. NSO publishes under the old
-- boundaries, so each row joins the province version valid on 1 January of its year.
select
    d.province_key,
    cast(s.year * 10000 + 101 as integer) as date_key,
    s.year,
    s.table_id,
    s.measure,
    s.unit,
    s.value,
    s.is_preliminary
from {{ ref('stg_nso_province_year') }} as s
join {{ ref('dim_province') }} as d
    on d.nso_area = s.nso_area
    and make_date(s.year, 1, 1) between d.valid_from and d.valid_to
