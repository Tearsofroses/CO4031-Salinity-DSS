-- OLAP Explorer, weather: monthly totals per point. dry_season_year labels the December-April
-- dry season by the year it ends in (December 2015 belongs to the 2016 dry season).
select
    p.point_id,
    p.place,
    p.old_province as former_province,
    p.in_merged_can_tho,
    d.year,
    d.month,
    case when d.month = 12 then d.year + 1 when d.month <= 4 then d.year end as dry_season_year,
    sum(f.rain_mm) as rain_mm,
    count(*) filter (where f.rain_mm < 1) as dry_days,
    avg(f.tmax_c) as mean_tmax_c,
    sum(f.evapotranspiration_mj_m2) as evapotranspiration_mj_m2
from {{ ref('fact_weather_daily') }} as f
join {{ ref('dim_weather_point') }} as p using (point_key)
join {{ ref('dim_date') }} as d using (date_key)
group by 1, 2, 3, 4, 5, 6, 7
