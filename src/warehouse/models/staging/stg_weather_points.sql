select point_id, place, old_province, latitude, longitude, in_merged_can_tho
from {{ source('raw', 'nasa_power__weather_points') }}
