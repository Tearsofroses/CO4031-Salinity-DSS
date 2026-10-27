select
    cast(to_char(d, 'YYYYMMDD') as integer) as date_key,
    cast(d as date) as date,
    cast(extract(year from d) as integer) as year,
    cast(extract(quarter from d) as integer) as quarter,
    cast(extract(month from d) as integer) as month,
    -- Mekong Delta rice seasons: winter-spring (Dec-Apr), summer-autumn (May-Aug), autumn-winter (Sep-Nov)
    case
        when extract(month from d) in (12, 1, 2, 3, 4) then 'winter_spring'
        when extract(month from d) in (5, 6, 7, 8) then 'summer_autumn'
        else 'autumn_winter'
    end as season
from generate_series(date '1985-01-01', date '2030-12-31', interval '1 day') as t(d)
