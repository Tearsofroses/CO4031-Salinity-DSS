select
    row_number() over (order by land_use_code) as land_use_key,
    land_use_code,
    land_use_name,
    is_aquaculture
from {{ ref('land_use') }}
