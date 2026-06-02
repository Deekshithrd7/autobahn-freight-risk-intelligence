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
    from {{ ref('stg_closures') }}

),

description_lines as (

    select
        s.snapshot_id,
        s.identifier,
        s.display_type,
        t.ordinality as line_number,
        trim(t.description_line) as description_line
    from source s
    cross join lateral jsonb_array_elements_text(s.description)
        with ordinality as t(description_line, ordinality)

),

line_rollup as (

    select
        snapshot_id,
        identifier,
        display_type,

        max(description_line) filter (
            where description_line ~* '^Beginn:'
        ) as phase_begin_line,

        max(description_line) filter (
            where description_line ~* '^Ende:'
        ) as phase_end_line,

        max(description_line) filter (
            where description_line ~* '^\(Ende der Gesamtmaßnahme:'
        ) as overall_project_end_line,

        max(description_line) filter (
            where description_line ~* '^Länge:'
        ) as length_line,

        max(description_line) filter (
            where description_line ~* '^[AB][0-9]+:'
               or description_line ~* '^Von\s+[AB][0-9]+:'
               or description_line ~* '^Von\s+Abfahrt'
               or description_line ~* '^Von\s+Auffahrt'
               or description_line ~* '^Abfahrt\s+von'
               or description_line ~* '^Auffahrt\s+auf'
               or description_line ~* '^Zufahrtsstraße:'
        ) as route_section_text,

        count(*) filter (
            where description_line ~* '^Beginn:\s+[0-9]{2}\.[0-9]{2}\.[0-9]{2}\s+um\s+[0-9]{2}:[0-9]{2}\s+Uhr'
        ) as begin_line_count,

        count(*) filter (
            where description_line ~* '^Ende:\s+[0-9]{2}\.[0-9]{2}\.[0-9]{2}\s+um\s+[0-9]{2}:[0-9]{2}\s+Uhr'
        ) as end_line_count,

        count(*) filter (
            where description_line ~* '^[0-9]{2}\.[0-9]{2}\.[0-9]{2}\s+[0-9]{2}:[0-9]{2}\s+bis\s+zum\s+[0-9]{2}\.[0-9]{2}\.[0-9]{2}\s+[0-9]{2}:[0-9]{2}\s+Uhr\.?$'
        ) as explicit_start_until_end_count,

        count(*) filter (
            where description_line ~* '^[0-9]{2}\.[0-9]{2}\.[0-9]{2}\s+von\s+[0-9]{2}:[0-9]{2}\s+bis\s+[0-9]{2}:[0-9]{2}\s+Uhr\.?$'
        ) as single_date_from_to_count,

        count(*) filter (
            where description_line ~* '^Jeden\s+.+\s+zwischen\s+dem\s+[0-9]{2}\.[0-9]{2}\.[0-9]{2}\s+und\s+dem\s+[0-9]{2}\.[0-9]{2}\.[0-9]{2}\s+von\s+[0-9]{2}:[0-9]{2}\s+bis\s+[0-9]{2}:[0-9]{2}\s+Uhr\.?$'
        ) as recurring_weekday_window_count

    from description_lines
    group by snapshot_id, identifier, display_type

),

base as (

    select
        md5(
            coalesce(s.snapshot_id::text, '') || '|' ||
            coalesce(s.identifier::text, '')
        ) as closure_row_id,

        s.snapshot_id,

        (
            substr(s.snapshot_id::text, 1, 4) || '-' ||
            substr(s.snapshot_id::text, 5, 2) || '-' ||
            substr(s.snapshot_id::text, 7, 2) || ' ' ||
            substr(s.snapshot_id::text, 10, 2) || ':' ||
            substr(s.snapshot_id::text, 12, 2) || ':' ||
            substr(s.snapshot_id::text, 14, 2) ||
            substr(s.snapshot_id::text, 16)
        )::timestamptz as snapshot_at,

        to_date(substr(s.snapshot_id::text, 1, 8), 'YYYYMMDD') as snapshot_date,

        s.road_id,
        s.display_type,

        case
            when s.display_type = 'CLOSURE' then 'mainline_closure'
            when s.display_type = 'CLOSURE_ENTRY_EXIT' then 'entry_exit_closure'
            else 'unknown_closure_record'
        end as closure_record_type,

        s.identifier,

        trim(s.title) as title,
        trim(s.subtitle) as subtitle,

        s.description,
        array_to_string(
            array(
                select jsonb_array_elements_text(s.description)
            ),
            ' | '
        ) as description_text,

        lower(
            array_to_string(
                array(
                    select jsonb_array_elements_text(s.description)
                ),
                ' | '
            )
        ) as description_text_lower,

        lr.phase_begin_line,
        lr.phase_end_line,
        lr.overall_project_end_line,
        lr.length_line,
        lr.route_section_text,

        lr.begin_line_count,
        lr.end_line_count,
        lr.explicit_start_until_end_count,
        lr.single_date_from_to_count,
        lr.recurring_weekday_window_count,

        case
            when lr.begin_line_count > 0 and lr.end_line_count > 0
                then 'construction_phase_begin_end'
            when lr.explicit_start_until_end_count > 0
              or lr.single_date_from_to_count > 0
              or lr.recurring_weekday_window_count > 0
                then 'schedule_windows'
            else 'unparsed_or_no_schedule'
        end as closure_timing_family,

        s.latitude::double precision as latitude,
        s.longitude::double precision as longitude,
        s.point,

        s.geometry,
        s.geometry -> 'coordinates' as geometry_coordinates,
        s.geometry ->> 'type' as geometry_type,

        case
            when s.geometry ->> 'type' = 'LineString'
             and jsonb_typeof(s.geometry -> 'coordinates') = 'array'
                then jsonb_array_length(s.geometry -> 'coordinates')
            else null
        end as geometry_point_count,

        s.impact,
        s.impact -> 'symbols' as impact_symbols,

        case
            when jsonb_typeof(s.impact -> 'symbols') = 'array'
                then jsonb_array_length(s.impact -> 'symbols')
            else null
        end as impact_symbol_count,

        (
            select count(*)
            from jsonb_array_elements_text(s.impact -> 'symbols') as x(symbol)
            where x.symbol = 'CLOSED'
        ) as closed_symbol_count,

        (
            select count(*)
            from jsonb_array_elements_text(s.impact -> 'symbols') as x(symbol)
            where x.symbol = 'BREAKDOWN_LANE'
        ) as breakdown_lane_symbol_count,

        s.impact ->> 'lower' as impact_lower,
        s.impact ->> 'upper' as impact_upper,

        s.raw_json,

        s.raw_json ->> 'icon' as icon_code,
        s.raw_json ->> 'startTimestamp' as start_timestamp_raw,
        s.raw_json ->> 'startLcPosition' as start_lc_position_raw,
        s.raw_json ->> 'isBlocked' as is_blocked_raw,
        s.raw_json ->> 'future' as future_raw,

        (s.raw_json ->> 'isBlocked') = 'true' as is_blocked,
        (s.raw_json ->> 'future') = 'true' as is_future,

        case
            when s.raw_json ->> 'startTimestamp' is not null
                then (s.raw_json ->> 'startTimestamp')::timestamptz
            else null
        end as api_start_at,

        case
            when s.raw_json ->> 'startLcPosition' ~ '^-?[0-9]+(\.[0-9]+)?$'
                then (s.raw_json ->> 'startLcPosition')::numeric
            else null
        end as start_lc_position

    from source s
    left join line_rollup lr
        on s.snapshot_id = lr.snapshot_id
       and s.identifier = lr.identifier
       and s.display_type = lr.display_type

),

parsed_dates as (

    select
        *,

        case
            when phase_begin_line ~* '^Beginn:\s+[0-9]{2}\.[0-9]{2}\.[0-9]{2}\s+um\s+[0-9]{2}:[0-9]{2}\s+Uhr'
                then to_timestamp(
                    (regexp_match(phase_begin_line, '([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+um\s+([0-9]{2}:[0-9]{2})'))[1] || ' ' ||
                    (regexp_match(phase_begin_line, '([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+um\s+([0-9]{2}:[0-9]{2})'))[2],
                    'DD.MM.YY HH24:MI'
                )
            else null
        end as phase_start_at,

        case
            when phase_end_line ~* '^Ende:\s+[0-9]{2}\.[0-9]{2}\.[0-9]{2}\s+um\s+[0-9]{2}:[0-9]{2}\s+Uhr'
                then to_timestamp(
                    (regexp_match(phase_end_line, '([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+um\s+([0-9]{2}:[0-9]{2})'))[1] || ' ' ||
                    (regexp_match(phase_end_line, '([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+um\s+([0-9]{2}:[0-9]{2})'))[2],
                    'DD.MM.YY HH24:MI'
                )
            else null
        end as phase_end_at,

        case
            when overall_project_end_line ~* '^\(Ende der Gesamtmaßnahme:\s+[0-9]{2}\.[0-9]{2}\.[0-9]{2}\)'
                then to_date(
                    (regexp_match(overall_project_end_line, '([0-9]{2}\.[0-9]{2}\.[0-9]{2})'))[1],
                    'DD.MM.YY'
                )
            else null
        end as overall_project_end_date_raw

    from base

),

parsed_route as (

    select
        *,

        case
            when title ~ '^[AB][0-9]+\s+\|\s+.+\s+-\s+.+'
                then 'road_pipe_from_to_section'
            when title ~ '^\s*\|\s+.+\s+-\s+.+'
                then 'missing_road_pipe_from_to_section'
            when title ~ '^[AB][0-9]+\s+\|\s+Verkehrsmeldung$'
                then 'road_pipe_generic_traffic_message'
            when title ~ '^[AB][0-9]+'
                then 'road_title_other'
            when title is null or trim(title) = ''
                then 'missing_title'
            else 'unknown_title_pattern'
        end as title_pattern,

        case
            when subtitle ~ '.+\s+->\s+.+'
                then 'direction_from_to'
            when subtitle ~* 'km\s+-?[0-9]+\.?[0-9]*\s*-->\s*km\s+-?[0-9]+\.?[0-9]*'
                then 'km_marker_section'
            when subtitle ~* 'Abfahrt|Auffahrt|AS\s+.+\(aus Richtung|AK\s+.+\(aus Richtung'
                then 'ramp_or_access_section'
            when subtitle is null or trim(subtitle) = ''
                then 'missing_subtitle'
            else 'other_subtitle'
        end as subtitle_pattern,

        case
            when route_section_text ~* '^Zufahrtsstraße:' then 'access_road'
            when route_section_text ~* '^Auffahrt\s+auf' then 'entry_ramp'
            when route_section_text ~* '^Abfahrt\s+von' then 'exit_ramp'
            when route_section_text ~* '^Von\s+Abfahrt' then 'from_exit_to_main_or_other'
            when route_section_text ~* '^Von\s+Auffahrt' then 'from_entry_to_main_or_other'
            when route_section_text ~* '^Von\s+[AB][0-9]+:' then 'from_main_to_ramp_or_other'
            when route_section_text ~* '^[AB][0-9]+:' then 'mainline_or_directional'
            when route_section_text is null and display_type = 'CLOSURE_ENTRY_EXIT' then 'missing_route_section_text'
            else 'unknown_route_section_group'
        end as route_section_group,

        case
            when route_section_text ~* '^Zufahrtsstraße:' then 'access_road_closure'
            when route_section_text ~* '^Auffahrt\s+auf' then 'entry_ramp_closure'
            when route_section_text ~* '^Abfahrt\s+von' then 'exit_ramp_closure'
            when route_section_text ~* '^Von\s+Auffahrt' then 'entry_to_main_connection_closure'
            when route_section_text ~* '^Von\s+Abfahrt' then 'exit_to_main_connection_closure'
            when route_section_text ~* '^Von\s+[AB][0-9]+:' then 'main_to_ramp_or_connection_closure'
            when route_section_text ~* '^[AB][0-9]+:' then 'mainline_directional_closure'
            when route_section_text is null and display_type = 'CLOSURE_ENTRY_EXIT' then 'project_level_entry_exit_closure'
            else 'unknown_closure_type'
        end as closure_type,

        case
            when subtitle ~ '.+\s+->\s+.+'
                then trim((regexp_match(subtitle, '^\s*(.*?)\s+->\s+(.*?)\s*$'))[1])
            when route_section_text ~* '^[AB][0-9]+:\s+.+\s+->\s+.+,'
                then trim((regexp_match(route_section_text, '^[AB][0-9]+:\s*(.*?)\s+->\s+(.*?),'))[1])
            when route_section_text ~* '^Von\s+[AB][0-9]+:\s+.+\s+->\s+.+,'
                then trim((regexp_match(route_section_text, '^Von\s+[AB][0-9]+:\s*(.*?)\s+->\s+(.*?),'))[1])
            else null
        end as route_direction_from,

        case
            when subtitle ~ '.+\s+->\s+.+'
                then trim((regexp_match(subtitle, '^\s*(.*?)\s+->\s+(.*?)\s*$'))[2])
            when route_section_text ~* '^[AB][0-9]+:\s+.+\s+->\s+.+,'
                then trim((regexp_match(route_section_text, '^[AB][0-9]+:\s*(.*?)\s+->\s+(.*?),'))[2])
            when route_section_text ~* '^Von\s+[AB][0-9]+:\s+.+\s+->\s+.+,'
                then trim((regexp_match(route_section_text, '^Von\s+[AB][0-9]+:\s*(.*?)\s+->\s+(.*?),'))[2])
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
        end as title_section_to

    from parsed_dates

),

classified as (

    select
        *,

        case
            when overall_project_end_date_raw < date '2020-01-01' then null
            else overall_project_end_date_raw
        end as overall_project_end_date,

        case
            when overall_project_end_date_raw < date '2020-01-01' then true
            else false
        end as has_suspicious_project_end_date,

        case
            when phase_start_at is not null and phase_end_at is not null
                then round((extract(epoch from (phase_end_at - phase_start_at)) / 3600.0)::numeric, 2)
            else null
        end as phase_duration_hours,

        case
            when phase_start_at is not null and phase_end_at is not null
                then phase_end_at::date - phase_start_at::date
            else null
        end as phase_duration_days,

        case
            when phase_start_at is not null and phase_end_at is not null and phase_end_at < phase_start_at
                then true
            else false
        end as has_invalid_phase_order,

        case
            when description_text_lower like '%vollsperrung%' then true
            else false
        end as is_full_closure_text,

        case
            when description_text_lower like '%beide fahrtrichtungen%' then true
            else false
        end as is_both_directions_closure,

        case
            when description_text_lower like '%vollsperrung%'
              and description_text_lower like '%beide fahrtrichtungen%'
                then true
            else false
        end as is_both_directions_full_closure,

        case
            when description_text_lower like '%unfall%' then true
            else false
        end as is_accident_related,

        case
            when description_text_lower like '%baustelle%'
              or description_text_lower like '%bauphase%'
                then true
            else false
        end as is_roadwork_related,

        case
            when description_text_lower like '%schutzplanken%' then true
            else false
        end as is_guardrail_repair,

        case
            when description_text_lower like '%fahrbahninstandsetzung%' then true
            else false
        end as is_carriageway_repair,

        case
            when description_text_lower like '%brücke%'
              or description_text_lower like '%ersatzneubau%'
                then true
            else false
        end as is_bridge_or_rebuild_related,

        case
            when closure_type = 'mainline_directional_closure' then true
            else false
        end as is_mainline_closure,

        case
            when display_type = 'CLOSURE_ENTRY_EXIT' then true
            else false
        end as is_entry_exit_closure,

        case
            when closure_type = 'entry_ramp_closure' then true
            else false
        end as is_entry_ramp_closure,

        case
            when closure_type = 'exit_ramp_closure' then true
            else false
        end as is_exit_ramp_closure,

        case
            when closure_type = 'access_road_closure' then true
            else false
        end as is_access_road_closure,

        case
            when closure_type in (
                'entry_to_main_connection_closure',
                'exit_to_main_connection_closure',
                'main_to_ramp_or_connection_closure'
            )
                then true
            else false
        end as is_connection_closure,

        case
            when is_future = true then 'future'
            else 'current_or_active'
        end as closure_temporal_status

    from parsed_route

),

final as (

    select
        closure_row_id,

        snapshot_id,
        snapshot_at,
        snapshot_date,

        road_id,
        display_type,
        closure_record_type,

        identifier,

        title,
        subtitle,
        title_pattern,
        subtitle_pattern,

        closure_type,
        route_section_group,
        route_section_text,
        route_direction_from,
        route_direction_to,
        title_section_from,
        title_section_to,

        closure_timing_family,
        phase_begin_line,
        phase_end_line,
        phase_start_at,
        phase_end_at,
        phase_duration_hours,
        phase_duration_days,
        has_invalid_phase_order,

        case
            when phase_duration_hours is null then null
            when phase_duration_hours < 24 then '< 1 day'
            when phase_duration_hours < 168 then '1-7 days'
            when phase_duration_hours < 720 then '7-30 days'
            when phase_duration_hours < 4320 then '1-6 months'
            when phase_duration_hours < 8760 then '6-12 months'
            when phase_duration_hours < 17520 then '1-2 years'
            else '2 years+'
        end as phase_duration_bucket,

        api_start_at,
        start_timestamp_raw,
        start_lc_position,
        start_lc_position_raw,

        overall_project_end_line,
        overall_project_end_date_raw,
        overall_project_end_date,
        has_suspicious_project_end_date,

        closure_temporal_status,
        is_future,
        is_blocked,

        is_full_closure_text,
        is_both_directions_closure,
        is_both_directions_full_closure,
        is_accident_related,
        is_roadwork_related,
        is_guardrail_repair,
        is_carriageway_repair,
        is_bridge_or_rebuild_related,

        is_mainline_closure,
        is_entry_exit_closure,
        is_entry_ramp_closure,
        is_exit_ramp_closure,
        is_access_road_closure,
        is_connection_closure,

        case
            when is_both_directions_full_closure = true
                then 'both_directions_full_closure'
            when display_type = 'CLOSURE'
              and is_full_closure_text = true
                then 'mainline_full_closure'
            when closure_type = 'mainline_directional_closure'
                then 'mainline_closure'
            when closure_type in (
                'entry_to_main_connection_closure',
                'exit_to_main_connection_closure',
                'main_to_ramp_or_connection_closure'
            )
                then 'connection_closure'
            when closure_type in (
                'entry_ramp_closure',
                'exit_ramp_closure',
                'access_road_closure'
            )
                then 'entry_exit_or_access_closure'
            when closure_type = 'project_level_entry_exit_closure'
                then 'project_level_entry_exit_closure'
            else 'unknown_closure_scope'
        end as closure_scope,

        case
            when is_both_directions_full_closure = true
                then 'critical'
            when display_type = 'CLOSURE'
              and is_full_closure_text = true
                then 'critical'
            when closure_type = 'mainline_directional_closure'
                then 'high'
            when closure_type in (
                'entry_to_main_connection_closure',
                'exit_to_main_connection_closure',
                'main_to_ramp_or_connection_closure'
            )
                then 'medium'
            when closure_type in (
                'entry_ramp_closure',
                'exit_ramp_closure',
                'access_road_closure',
                'project_level_entry_exit_closure'
            )
                then 'medium'
            else 'low'
        end as closure_severity_level,

        case
            when is_both_directions_full_closure = true
                then 5
            when display_type = 'CLOSURE'
              and is_full_closure_text = true
                then 5
            when closure_type = 'mainline_directional_closure'
                then 4
            when closure_type in (
                'entry_to_main_connection_closure',
                'exit_to_main_connection_closure',
                'main_to_ramp_or_connection_closure'
            )
                then 3
            when closure_type in (
                'entry_ramp_closure',
                'exit_ramp_closure',
                'access_road_closure',
                'project_level_entry_exit_closure'
            )
                then 3
            else 1
        end as closure_severity_score,

        icon_code,
        impact_lower,
        impact_upper,
        impact_symbols,
        impact_symbol_count,
        closed_symbol_count,
        breakdown_lane_symbol_count,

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