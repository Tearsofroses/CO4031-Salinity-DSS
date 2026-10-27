-- OLAP Explorer, prices: WFP wholesale rice price per market and month.
select d.date, d.year, d.month, f.market, f.price_vnd_per_kg, f.price_usd_per_kg
from {{ ref('fact_rice_price_month') }} as f
join {{ ref('dim_date') }} as d using (date_key)
