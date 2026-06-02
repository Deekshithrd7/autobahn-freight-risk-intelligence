select
    *
from {{ ref('stg_autobahn_items') }}
where endpoint = 'closure'
