select
    point_id,
    cast(date as date) as date,
    t2m_max as tmax_c,
    t2m_min as tmin_c,
    t2m as tmean_c,
    prectotcorr as rain_mm,
    rh2m as humidity_pct,
    evptrns as evapotranspiration_mj_m2,
    gwetroot as root_zone_wetness
from {{ source('raw', 'nasa_power__weather_daily') }}
