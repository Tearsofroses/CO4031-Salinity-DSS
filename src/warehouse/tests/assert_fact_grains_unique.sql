-- Each fact has exactly one row per grain; any row returned here fails the build.
select 'fact_crop_year' as fact, count(*) as rows
from {{ ref('fact_crop_year') }}
group by province_key, year, table_id having count(*) > 1
union all
select 'fact_weather_daily', count(*)
from {{ ref('fact_weather_daily') }}
group by point_key, date_key having count(*) > 1
union all
select 'fact_rice_price_month', count(*)
from {{ ref('fact_rice_price_month') }}
group by market, date_key having count(*) > 1
