-- Grain: one market x month (WFP dates are mid-month). Market is a degenerate dimension:
-- the three WFP markets lie outside merged Cần Thơ City.
select
    cast(to_char(date, 'YYYYMMDD') as integer) as date_key,
    market,
    price_vnd_per_kg,
    price_usd_per_kg
from {{ ref('stg_wfp_rice_price') }}
