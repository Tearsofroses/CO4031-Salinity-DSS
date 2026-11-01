-- OLAP Explorer, rice by season: planted area and production, both additive, so yield can be
-- rolled up correctly as production / area at any level. NSO "spring" rice is the
-- winter-spring crop (Đông Xuân), "autumn" is summer-autumn (Hè Thu), "winter" is autumn-winter.
with tables as (
    select * from (values
        ('E06.16', 'winter_spring', 'area'), ('E06.18', 'winter_spring', 'production'),
        ('E06.19', 'summer_autumn', 'area'), ('E06.21', 'summer_autumn', 'production'),
        ('E06.22', 'autumn_winter', 'area'), ('E06.24', 'autumn_winter', 'production')
    ) as t(table_id, season, metric)
)
select
    p.province_name as former_province,
    p.new_province_name as city,
    f.year,
    t.season,
    sum(case when t.metric = 'area' then f.value end) as planted_area_kha,
    sum(case when t.metric = 'production' then f.value end) as production_kt,
    bool_or(f.is_preliminary) as is_preliminary
from {{ ref('fact_crop_year') }} as f
join tables as t using (table_id)
join {{ ref('dim_province') }} as p using (province_key)
group by 1, 2, 3, 4
