-- Weather points carry the former province they sit in (historical row of dim_province);
-- points outside merged Cần Thơ City have no province_key.
select
    row_number() over (order by p.point_id) as point_key,
    p.point_id,
    p.place,
    p.old_province,
    p.latitude,
    p.longitude,
    p.in_merged_can_tho,
    d.province_key
from {{ ref('stg_weather_points') }} as p
left join {{ ref('dim_province') }} as d
    on d.province_name = p.old_province and not d.is_current
