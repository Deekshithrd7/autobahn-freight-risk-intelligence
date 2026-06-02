{{ config(materialized='table') }}

with source as (

    select
        snapshot_id,
        road_id,
        display_type,
        identifier,
        title,
        subtitle,
        description,
        latitude,
        longitude,
        point,
        geometry,
        impact,
        raw_json
    from {{ ref('stg_warnings') }}

),

base as (

    select
        md5(
            coalesce(snapshot_id::text, '') || '|' ||
            coalesce(identifier::text, '')
        ) as warning_row_id,

        snapshot_id,

        (
            substr(snapshot_id::text, 1, 4) || '-' ||
            substr(snapshot_id::text, 5, 2) || '-' ||
            substr(snapshot_id::text, 7, 2) || ' ' ||
            substr(snapshot_id::text, 10, 2) || ':' ||
            substr(snapshot_id::text, 12, 2) || ':' ||
            substr(snapshot_id::text, 14, 2) ||
            substr(snapshot_id::text, 16)
        )::timestamptz as snapshot_at,

        to_date(substr(snapshot_id::text, 1, 8), 'YYYYMMDD') as snapshot_date,

        road_id,
        display_type,
        lower(display_type) as display_type_lower,

        case
            when display_type = 'CLOSURE'
                then 'closure_from_warning_endpoint'
            when display_type = 'WARNING'
                then 'warning'
            else 'unknown_warning_record'
        end as warning_record_type,

        identifier,

        trim(title) as title,
        trim(subtitle) as subtitle,

        description,
        array_to_string(
            array(
                select jsonb_array_elements_text(description)
            ),
            ' | '
        ) as description_text,

        lower(
            array_to_string(
                array(
                    select jsonb_array_elements_text(description)
                ),
                ' | '
            )
        ) as description_text_lower,

        (
            select trim(x.line)
            from jsonb_array_elements_text(description) as x(line)
            where trim(x.line) ~* '^[AB][0-9]+:'
               or trim(x.line) ~* '^Von\s+[AB][0-9]+:'
               or trim(x.line) ~* '^Von\s+Abfahrt'
               or trim(x.line) ~* '^Abfahrt\s+von'
            limit 1
        ) as route_section_text,

        (
            select trim(replace(x.line, 'Ereignisnummer:', ''))
            from jsonb_array_elements_text(description) as x(line)
            where trim(x.line) ~* '^Ereignisnummer:'
            limit 1
        ) as event_number,

        latitude::double precision as latitude,
        longitude::double precision as longitude,
        point,

        geometry,
        geometry -> 'coordinates' as geometry_coordinates,
        geometry ->> 'type' as geometry_type,

        case
            when geometry ->> 'type' = 'LineString'
             and jsonb_typeof(geometry -> 'coordinates') = 'array'
                then jsonb_array_length(geometry -> 'coordinates')
            else null
        end as geometry_point_count,

        impact,
        raw_json,

        raw_json ->> 'source' as warning_source,
        raw_json ->> 'icon' as icon_code,
        raw_json ->> 'startTimestamp' as start_timestamp_raw,
        raw_json ->> 'startLcPosition' as start_lc_position_raw,
        raw_json ->> 'abnormalTrafficType' as abnormal_traffic_type,
        raw_json ->> 'delayTimeValue' as delay_time_value_raw,
        raw_json ->> 'averageSpeed' as average_speed_raw,
        raw_json ->> 'isBlocked' as is_blocked_raw,
        raw_json ->> 'future' as future_raw,

        case
            when raw_json ->> 'startTimestamp' is not null
                then (raw_json ->> 'startTimestamp')::timestamptz
            else null
        end as warning_start_at,

        case
            when raw_json ->> 'delayTimeValue' ~ '^[0-9]+(\.[0-9]+)?$'
                then (raw_json ->> 'delayTimeValue')::numeric
            else null
        end as delay_minutes,

        case
            when raw_json ->> 'averageSpeed' ~ '^[0-9]+(\.[0-9]+)?$'
                then (raw_json ->> 'averageSpeed')::numeric
            else null
        end as average_speed_kmh,

        case
            when raw_json ->> 'startLcPosition' ~ '^[0-9]+(\.[0-9]+)?$'
                then (raw_json ->> 'startLcPosition')::numeric
            else null
        end as start_lc_position,

        (raw_json ->> 'isBlocked') = 'true' as is_blocked,
        (raw_json ->> 'future') = 'true' as is_future

    from source

),

parsed as (

    select
        *,

        case
            when warning_start_at is not null
                then warning_start_at::date
            else null
        end as warning_start_date,

        case
            when warning_start_at is not null
                then extract(hour from warning_start_at)::integer
            else null
        end as warning_start_hour,

        case
            when warning_start_at is not null and snapshot_at is not null
                then round((extract(epoch from (snapshot_at - warning_start_at)) / 3600.0)::numeric, 2)
            else null
        end as warning_age_hours_at_snapshot,

        case
            when delay_minutes is not null then true
            else false
        end as has_delay,

        case
            when average_speed_kmh is not null then true
            else false
        end as has_average_speed,

        case
            when description_text_lower like '%unfall%' then true
            else false
        end as is_accident_warning,

        case
            when description_text_lower like '%vollsperrung%'
              or display_type = 'CLOSURE'
                then true
            else false
        end as is_full_closure_warning,

        case
            when description_text_lower like '%fahrstreifen gesperrt%' then true
            else false
        end as is_lane_closure_warning,

        case
            when description_text_lower like '%für schwerlastverkehr gesperrt%' then true
            else false
        end as is_heavy_goods_restriction,

        case
            when description_text_lower like '%fahrbahnschäden%' then true
            else false
        end as is_road_damage,

        case
            when description_text_lower like '%störung im tunnel%' then true
            else false
        end as is_tunnel_issue,

        case
            when description_text_lower like '%ausfall notrufsäule%' then true
            else false
        end as is_emergency_phone_issue,

        case
            when description_text_lower like '%fahrbahnmanagement%' then true
            else false
        end as is_traffic_management,

        case
            when description_text_lower like '%zusammengesetzte verkehrsinformation%' then true
            else false
        end as is_combined_traffic_info,

        case
            when description_text_lower like '%pannenfahrzeug%' then true
            else false
        end as is_broken_down_vehicle,

        case
            when description_text_lower like '%im stillstand%'
              or abnormal_traffic_type = 'QUEUING_TRAFFIC'
                then true
            else false
        end as is_standstill_warning,

        case
            when description_text_lower like '%stockender verkehr%'
              or abnormal_traffic_type = 'SLOW_TRAFFIC'
                then true
            else false
        end as is_slow_traffic_warning,

        case
            when abnormal_traffic_type = 'HEAVY_TRAFFIC' then true
            else false
        end as is_heavy_traffic_warning,

        case
            when abnormal_traffic_type in ('QUEUING_TRAFFIC', 'SLOW_TRAFFIC', 'HEAVY_TRAFFIC')
              or description_text_lower like '%angespannte verkehrslage%'
              or description_text_lower like '%im stillstand%'
              or description_text_lower like '%stockender verkehr%'
                then true
            else false
        end as is_congestion_warning,

        case
            when description_text ~* '[0-9]+\s+Fahrstreifen gesperrt'
                then ((regexp_match(description_text, '([0-9]+)\s+Fahrstreifen gesperrt'))[1])::integer
            else null
        end as closed_lanes_count,

        case
            when description_text ~* '[0-9]+\s+Fahrstreifen gesperrt'
                then true
            else false
        end as lane_closure_count_known,

        case
            when title ~ '^[AB][0-9]+\s+\|\s+.+\s+-\s+.+'
                then 'road_pipe_from_to_section'
            when title ~ '^\s*\|\s+.+\s+-\s+.+'
                then 'missing_road_pipe_from_to_section'
            when title ~ '^[AB][0-9]+\s+\|\s+Verkehrsmeldung$'
                then 'road_pipe_generic_traffic_message'
            when title ~ '^[AB][0-9]+'
                then 'road_title_other'
            else 'unknown_title_pattern'
        end as title_pattern,

        case
            when subtitle ~ '.+\s+->\s+.+'
                then 'direction_from_to'
            when subtitle ~* 'km\s+-?[0-9]+\.?[0-9]*\s*-->\s*km\s+-?[0-9]+\.?[0-9]*'
                then 'km_marker_section'
            when subtitle ~* 'Abfahrt|Auffahrt|AS\s+.+\(aus Richtung'
                then 'ramp_or_access_section'
            when subtitle is null or trim(subtitle) = ''
                then 'missing_subtitle'
            else 'other_subtitle'
        end as subtitle_pattern,

        case
            when route_section_text ~* '^Von\s+' then 'from_to_complex_section'
            when route_section_text ~* '^[AB][0-9]+:\s*km\s+-?[0-9]+\.?[0-9]*\s*-->\s*km\s+-?[0-9]+\.?[0-9]*'
              or subtitle ~* 'km\s+-?[0-9]+\.?[0-9]*\s*-->\s*km\s+-?[0-9]+\.?[0-9]*'
                then 'km_marker_section'
            when route_section_text ~* '^Abfahrt\s+von'
              or subtitle ~* 'Abfahrt|Auffahrt|AS\s+.+\(aus Richtung'
                then 'ramp_or_access_section'
            when route_section_text ~* '^[AB][0-9]+:\s+.+\s+->\s+.+,\s+zwischen\s+.+\s+und\s+.+'
                then 'directional_section'
            when route_section_text ~* '^[AB][0-9]+:\s+.+\s+->\s+.+,\s+([0-9]+\.?[0-9]*\s+km\s+vor|[0-9]+\.?[0-9]*\s+km\s+hinter|in\s+Höhe)\s+.+'
                then 'directional_point_section'
            when title ~ '^[AB][0-9]+\s+\|\s+Verkehrsmeldung$'
                then 'generic_traffic_message'
            else 'unknown_or_unparsed_section'
        end as route_context_type,

        case
            when subtitle ~ '.+\s+->\s+.+'
                then trim((regexp_match(subtitle, '^\s*(.*?)\s+->\s+(.*?)\s*$'))[1])
            when route_section_text ~* '^[AB][0-9]+:\s+.+\s+->\s+.+,'
                then trim((regexp_match(route_section_text, '^[AB][0-9]+:\s*(.*?)\s+->\s+(.*?),'))[1])
            else null
        end as route_direction_from,

        case
            when subtitle ~ '.+\s+->\s+.+'
                then trim((regexp_match(subtitle, '^\s*(.*?)\s+->\s+(.*?)\s*$'))[2])
            when route_section_text ~* '^[AB][0-9]+:\s+.+\s+->\s+.+,'
                then trim((regexp_match(route_section_text, '^[AB][0-9]+:\s*(.*?)\s+->\s+(.*?),'))[2])
            else null
        end as route_direction_to,

        case
            when title ~ '^[AB][0-9]+\s+\|\s+.+\s+-\s+.+'
                then trim((regexp_match(title, '^[AB][0-9]+\s+\|\s*(.*?)\s+-\s+(.*)$'))[1])
            when title ~ '^\s*\|\s+.+\s+-\s+.+'
                then trim((regexp_match(title, '^\s*\|\s*(.*?)\s+-\s+(.*)$'))[1])
            else null
        end as title_section_from,

        case
            when title ~ '^[AB][0-9]+\s+\|\s+.+\s+-\s+.+'
                then trim((regexp_match(title, '^[AB][0-9]+\s+\|\s*(.*?)\s+-\s+(.*)$'))[2])
            when title ~ '^\s*\|\s+.+\s+-\s+.+'
                then trim((regexp_match(title, '^\s*\|\s*(.*?)\s+-\s+(.*)$'))[2])
            else null
        end as title_section_to,

        case
            when coalesce(route_section_text, subtitle) ~* 'km\s+-?[0-9]+\.?[0-9]*\s*-->\s*km\s+-?[0-9]+\.?[0-9]*'
                then ((regexp_match(coalesce(route_section_text, subtitle), 'km\s+(-?[0-9]+\.?[0-9]*)\s*-->\s*km\s+(-?[0-9]+\.?[0-9]*)'))[1])::numeric
            else null
        end as km_start,

        case
            when coalesce(route_section_text, subtitle) ~* 'km\s+-?[0-9]+\.?[0-9]*\s*-->\s*km\s+-?[0-9]+\.?[0-9]*'
                then ((regexp_match(coalesce(route_section_text, subtitle), 'km\s+(-?[0-9]+\.?[0-9]*)\s*-->\s*km\s+(-?[0-9]+\.?[0-9]*)'))[2])::numeric
            else null
        end as km_end

    from base

),

classified as (

    select
        *,

        case
            when is_full_closure_warning = true
                then 'full_closure'
            when is_accident_warning = true
                then 'accident'
            when is_heavy_goods_restriction = true
                then 'heavy_goods_restriction'
            when is_road_damage = true
                then 'road_damage'
            when is_tunnel_issue = true
                then 'tunnel_issue'
            when is_emergency_phone_issue = true
                then 'emergency_phone_issue'
            when is_broken_down_vehicle = true
                then 'broken_down_vehicle'
            when is_lane_closure_warning = true
                then 'lane_closure'
            when is_standstill_warning = true
                then 'congestion_standstill'
            when is_slow_traffic_warning = true
                then 'congestion_slow'
            when is_heavy_traffic_warning = true
                then 'congestion_heavy'
            when is_traffic_management = true
                then 'traffic_management'
            when is_combined_traffic_info = true
                then 'combined_traffic_info'
            when display_type = 'WARNING'
                then 'other_warning'
            when display_type = 'CLOSURE'
                then 'other_closure_from_warning_endpoint'
            else 'unknown'
        end as warning_category,

        case
            when is_full_closure_warning = true
              or is_blocked = true
                then 'critical'
            when is_accident_warning = true
              and (
                    is_lane_closure_warning = true
                    or closed_lanes_count >= 2
                  )
                then 'high'
            when is_heavy_goods_restriction = true
                then 'high'
            when delay_minutes >= 30
                then 'high'
            when average_speed_kmh is not null and average_speed_kmh <= 10
                then 'high'
            when is_accident_warning = true
                then 'medium'
            when is_lane_closure_warning = true
                then 'medium'
            when delay_minutes >= 10
                then 'medium'
            when average_speed_kmh is not null and average_speed_kmh <= 25
                then 'medium'
            when is_congestion_warning = true
                then 'low'
            else 'low'
        end as severity_level,

        case
            when is_full_closure_warning = true
              or is_blocked = true
                then 5
            when is_accident_warning = true
              and (
                    is_lane_closure_warning = true
                    or closed_lanes_count >= 2
                  )
                then 4
            when is_heavy_goods_restriction = true
                then 4
            when delay_minutes >= 30
                then 4
            when average_speed_kmh is not null and average_speed_kmh <= 10
                then 4
            when is_accident_warning = true
                then 3
            when is_lane_closure_warning = true
                then 3
            when delay_minutes >= 10
                then 3
            when average_speed_kmh is not null and average_speed_kmh <= 25
                then 3
            when is_congestion_warning = true
                then 2
            else 1
        end as warning_severity_score

    from parsed

),

final as (

    select
        warning_row_id,

        snapshot_id,
        snapshot_at,
        snapshot_date,

        road_id,
        display_type,
        warning_record_type,
        warning_source,
        icon_code,

        identifier,
        event_number,

        title,
        subtitle,
        title_pattern,
        subtitle_pattern,

        route_context_type,
        route_section_text,
        route_direction_from,
        route_direction_to,
        title_section_from,
        title_section_to,
        km_start,
        km_end,

        warning_start_at,
        warning_start_date,
        warning_start_hour,
        warning_age_hours_at_snapshot,
        start_timestamp_raw,
        start_lc_position,
        start_lc_position_raw,

        warning_category,
        severity_level,
        warning_severity_score,

        abnormal_traffic_type,
        delay_minutes,
        average_speed_kmh,
        closed_lanes_count,
        lane_closure_count_known,

        has_delay,
        has_average_speed,

        is_congestion_warning,
        is_standstill_warning,
        is_slow_traffic_warning,
        is_heavy_traffic_warning,
        is_accident_warning,
        is_lane_closure_warning,
        is_full_closure_warning,
        is_heavy_goods_restriction,
        is_road_damage,
        is_tunnel_issue,
        is_emergency_phone_issue,
        is_traffic_management,
        is_combined_traffic_info,
        is_broken_down_vehicle,

        is_blocked,
        is_future,

        latitude,
        longitude,
        point,

        geometry_type,
        geometry_point_count,
        geometry,
        geometry_coordinates,

        description,
        description_text,
        raw_json,
        impact,

        current_timestamp as transformed_at

    from classified

)

select * from final