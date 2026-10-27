select
    cast(date as date) as date,
    market,
    price as price_vnd_per_kg,
    usdprice as price_usd_per_kg
from {{ source('raw', 'wfp__food_prices') }}
where commodity = 'Rice' and currency = 'VND' and pricetype = 'Wholesale'
