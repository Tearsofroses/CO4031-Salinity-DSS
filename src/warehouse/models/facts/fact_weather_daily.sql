-- Grain: one weather point x day.
select
    p.point_key,
    cast(to_char(w.date, 'YYYYMMDD') as integer) as date_key,
    w.tmax_c,
    w.tmin_c,
    w.tmean_c,
    w.rain_mm,
    w.humidity_pct,
    w.evapotranspiration_mj_m2,
    w.root_zone_wetness
from {{ ref('stg_weather_daily') }} as w
join {{ ref('dim_weather_point') }} as p on p.point_id = w.point_id
