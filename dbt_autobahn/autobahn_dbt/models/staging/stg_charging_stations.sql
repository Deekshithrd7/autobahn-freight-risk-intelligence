select
    *
from {{ ref('stg_autobahn_items') }}
where endpoint = 'electric_charging_station'
