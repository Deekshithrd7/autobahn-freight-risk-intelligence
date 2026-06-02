select
    id,
    snapshot_id,
    snapshot_time,
    snapshot_time::date as snapshot_date,

    road_id,
    endpoint,
    identifier,
    display_type,

    raw_json ->> 'title' as title,
    raw_json ->> 'subtitle' as subtitle,
    raw_json -> 'description' as description,

    coalesce(
    raw_json -> 'coordinate' ->> 'lat',
    raw_json -> 'coordinate' -> 'coordinates' ->> 1) as latitude,
    coalesce(
    raw_json -> 'coordinate' ->> 'long',
    raw_json -> 'coordinate' -> 'coordinates' ->> 0) as longitude,
    
    raw_json ->> 'point' as point,
    raw_json ->> 'isBlocked' as is_blocked,
    raw_json ->> 'future' as future,
    raw_json ->> 'startTimestamp' as start_timestamp_raw,

    raw_json -> 'impact' as impact,
    raw_json -> 'geometry' as geometry,
    raw_json,

    inserted_at

from {{ source('autobahn_raw', 'raw_autobahn_items') }}
