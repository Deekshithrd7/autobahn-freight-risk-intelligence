select
    *
from {{ ref('stg_autobahn_items') }}
where endpoint = 'parking_lorry'
