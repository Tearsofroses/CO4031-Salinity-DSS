select
    cast(strftime(d, '%Y%m%d') as integer) as date_key,
    cast(d as date) as date,
    year(d) as year,
    quarter(d) as quarter,
    month(d) as month,
    -- Mekong Delta rice seasons: winter-spring (Dec-Apr), summer-autumn (May-Aug), autumn-winter (Sep-Nov)
    case
        when month(d) in (12, 1, 2, 3, 4) then 'winter_spring'
        when month(d) in (5, 6, 7, 8) then 'summer_autumn'
        else 'autumn_winter'
    end as season
from range(date '2000-01-01', date '2031-01-01', interval 1 day) as t(d)
