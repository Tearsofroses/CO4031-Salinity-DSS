-- OLAP Explorer, crops: every NSO measure by former province and year, with the merged city
-- for roll-up. Ratios (yield, per capita) are flagged: never sum them across provinces.
select
    p.province_name as former_province,
    p.new_province_name as city,
    f.year,
    f.table_id,
    f.measure,
    f.unit,
    f.value,
    f.is_preliminary,
    f.unit not ilike '%/ha' and f.unit <> 'Kg' as is_additive
from {{ ref('fact_crop_year') }} as f
join {{ ref('dim_province') }} as p using (province_key)
