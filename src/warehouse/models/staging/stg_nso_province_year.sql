-- The three former provinces of merged Cần Thơ City; ".." in NSO (not available) is dropped.
select
    table_id,
    measure,
    unit,
    area as nso_area,
    cast(year as integer) as year,
    preliminary as is_preliminary,
    value
from {{ source('raw', 'nso__province_year_long') }}
where merged_can_tho and value is not null
