{{ config(materialized='table') }}

with source as (

    select *
    from {{ ref('stg_roadworks') }}

),

description_lines as (

    select
        s.id,
        t.ordinality,
        t.description_line
    from source s
    cross join lateral jsonb_array_elements_text(
        case
            when jsonb_typeof(s.description) = 'array' then s.description
            else '[]'::jsonb
        end
    ) with ordinality as t(description_line, ordinality)

),

description_agg as (

    select
        s.id,

        string_agg(dl.description_line, ' | ' order by dl.ordinality) as description_text,

        (
            array_agg(dl.description_line order by dl.ordinality)
            filter (
                where trim(dl.description_line) <> ''
                  and (
                        dl.description_line ilike s.road_id || ':%'
                     or dl.description_line ilike 'Auffahrt %'
                     or dl.description_line ilike 'Abfahrt %'
                     or dl.description_line ilike 'Von Auffahrt%'
                     or dl.description_line ilike 'Von Abfahrt%'
                  )
            )
        )[1] as route_section_text,

        (
            array_agg(dl.description_line order by dl.ordinality desc)
            filter (
                where trim(dl.description_line) <> ''
            )
        )[1] as roadwork_description_text,

        count(*) filter (
            where dl.description_line !~* 'Die Baustelle gilt nicht an folgenden Tagen'
              and dl.description_line ~* '([0-9]{2}\.[0-9]{2}\.[0-9]{2}|Jeden).*(von|bis|zwischen|zum|Uhr)'
        ) as schedule_window_count,

        (
            array_agg(dl.description_line order by dl.ordinality)
            filter (
                where dl.description_line !~* 'Die Baustelle gilt nicht an folgenden Tagen'
                  and dl.description_line ~* '([0-9]{2}\.[0-9]{2}\.[0-9]{2}|Jeden).*(von|bis|zwischen|zum|Uhr)'
            )
        )[1] as first_schedule_line,

        (
            array_agg(dl.description_line order by dl.ordinality desc)
            filter (
                where dl.description_line !~* 'Die Baustelle gilt nicht an folgenden Tagen'
                  and dl.description_line ~* '([0-9]{2}\.[0-9]{2}\.[0-9]{2}|Jeden).*(von|bis|zwischen|zum|Uhr)'
            )
        )[1] as last_schedule_line,

        bool_or(dl.description_line ilike '%Die Baustelle gilt nicht an folgenden Tagen:%') as has_schedule_exception,

        (
            array_agg(dl.description_line order by dl.ordinality)
            filter (
                where dl.description_line ilike '%Die Baustelle gilt nicht an folgenden Tagen:%'
            )
        )[1] as schedule_exception_line

    from source s
    left join description_lines dl
        on s.id = dl.id
    group by s.id

),

exception_dates as (

    select
        exc.id,

        (
            array_agg(next_line.description_line order by next_line.ordinality)
            filter (
                where trim(next_line.description_line) <> ''
                  and next_line.description_line ~ '[0-9]{2}\.[0-9]{2}\.[0-9]{2}'
            )
        )[1] as schedule_exception_dates_text

    from description_lines exc
    join description_lines next_line
        on exc.id = next_line.id
       and next_line.ordinality > exc.ordinality

    where exc.description_line ilike '%Die Baustelle gilt nicht an folgenden Tagen:%'

    group by exc.id

),

cleaned as (

    select
        s.id,
        s.snapshot_id,
        s.snapshot_time,
        s.snapshot_date,

        s.road_id,
        s.endpoint,
        s.identifier,
        s.display_type,

        s.title,
        s.subtitle,

        s.description,

        case
            when jsonb_typeof(s.description) = 'array' then da.description_text
            else s.description::text
        end as description_text,

        da.route_section_text,
        da.roadwork_description_text,

        coalesce(da.schedule_window_count, 0) as schedule_window_count,
        da.first_schedule_line,
        da.last_schedule_line,

        coalesce(da.has_schedule_exception, false) as has_schedule_exception,
        da.schedule_exception_line,
        ed.schedule_exception_dates_text,

        s.latitude::numeric as latitude,
        s.longitude::numeric as longitude,
        s.point,

        case
            when lower(nullif(s.is_blocked, '')) = 'true' then true
            when lower(nullif(s.is_blocked, '')) = 'false' then false
            else null
        end as is_blocked,

        case
            when lower(nullif(s.future, '')) = 'true' then true
            when lower(nullif(s.future, '')) = 'false' then false
            else null
        end as is_future,

        case
            when nullif(s.start_timestamp_raw, '') is not null
                then s.start_timestamp_raw::timestamptz
            else null
        end as start_timestamp,

        s.start_timestamp_raw,

        s.impact,
        s.impact ->> 'lower' as impact_lower,
        s.impact ->> 'upper' as impact_upper,
        s.impact -> 'symbols' as impact_symbols,

        s.geometry,
        s.geometry ->> 'type' as geometry_type,
        s.geometry -> 'coordinates' as geometry_coordinates,

        s.raw_json,
        s.raw_json ->> 'icon' as icon_code,
        s.raw_json ->> 'startLcPosition' as start_lc_position,
        s.raw_json -> 'routeRecommendation' as route_recommendation,
        s.raw_json -> 'lorryParkingFeatureIcons' as lorry_parking_feature_icons,

        s.inserted_at

    from source s
    left join description_agg da
        on s.id = da.id
    left join exception_dates ed
        on s.id = ed.id

),

extracted as (

    select
        *,

        replace(
            (regexp_match(description_text, 'Länge:\s*([0-9]+(?:[,.][0-9]+)?)\s*km'))[1],
            ',',
            '.'
        )::numeric as length_km,

        replace(
            (regexp_match(description_text, 'Max\.\s*([0-9]+(?:[,.][0-9]+)?)\s*km/h'))[1],
            ',',
            '.'
        )::numeric as max_speed_kmh,

        replace(
            (regexp_match(description_text, 'Maximale Durchfahrtsbreite:\s*([0-9]+(?:[,.][0-9]+)?)\s*m'))[1],
            ',',
            '.'
        )::numeric as max_width_m,

        (regexp_match(description_text, 'Beginn:\s*([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+um\s+([0-9]{2}:[0-9]{2})\s+Uhr'))[1]
            as description_begin_date_text,

        (regexp_match(description_text, 'Beginn:\s*([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+um\s+([0-9]{2}:[0-9]{2})\s+Uhr'))[2]
            as description_begin_time_text,

        (regexp_match(description_text, 'Ende:\s*([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+um\s+([0-9]{2}:[0-9]{2})\s+Uhr'))[1]
            as description_end_date_text,

        (regexp_match(description_text, 'Ende:\s*([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+um\s+([0-9]{2}:[0-9]{2})\s+Uhr'))[2]
            as description_end_time_text,

        (regexp_match(description_text, '\(Ende der Gesamtmaßnahme:\s*([0-9]{2}\.[0-9]{2}\.[0-9]{2})\)'))[1]
            as overall_measure_end_text,

        coalesce(
            (regexp_match(first_schedule_line, 'zwischen dem\s+([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+und dem\s+([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+von\s+([0-9]{2}:[0-9]{2}|24:00)\s+bis\s+([0-9]{2}:[0-9]{2}|24:00)'))[1],
            (regexp_match(first_schedule_line, '^([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+von\s+([0-9]{2}:[0-9]{2}|24:00)\s+bis\s+([0-9]{2}:[0-9]{2}|24:00)'))[1],
            (regexp_match(first_schedule_line, '^([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+([0-9]{2}:[0-9]{2}|24:00)\s+bis zum\s+([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+([0-9]{2}:[0-9]{2}|24:00)'))[1],
            (regexp_match(first_schedule_line, '^([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+([0-9]{2}:[0-9]{2}|24:00)\s+Uhr\s+bis zum\s+([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+([0-9]{2}:[0-9]{2}|24:00)\s+Uhr'))[1]
        ) as schedule_start_date_text,

        coalesce(
            (regexp_match(first_schedule_line, 'zwischen dem\s+([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+und dem\s+([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+von\s+([0-9]{2}:[0-9]{2}|24:00)\s+bis\s+([0-9]{2}:[0-9]{2}|24:00)'))[3],
            (regexp_match(first_schedule_line, '^([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+von\s+([0-9]{2}:[0-9]{2}|24:00)\s+bis\s+([0-9]{2}:[0-9]{2}|24:00)'))[2],
            (regexp_match(first_schedule_line, '^([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+([0-9]{2}:[0-9]{2}|24:00)\s+bis zum\s+([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+([0-9]{2}:[0-9]{2}|24:00)'))[2],
            (regexp_match(first_schedule_line, '^([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+([0-9]{2}:[0-9]{2}|24:00)\s+Uhr\s+bis zum\s+([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+([0-9]{2}:[0-9]{2}|24:00)\s+Uhr'))[2]
        ) as schedule_start_time_text,

        coalesce(
            (regexp_match(last_schedule_line, 'zwischen dem\s+([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+und dem\s+([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+von\s+([0-9]{2}:[0-9]{2}|24:00)\s+bis\s+([0-9]{2}:[0-9]{2}|24:00)'))[2],
            (regexp_match(last_schedule_line, '^([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+von\s+([0-9]{2}:[0-9]{2}|24:00)\s+bis\s+([0-9]{2}:[0-9]{2}|24:00)'))[1],
            (regexp_match(last_schedule_line, '^([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+([0-9]{2}:[0-9]{2}|24:00)\s+bis zum\s+([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+([0-9]{2}:[0-9]{2}|24:00)'))[3],
            (regexp_match(last_schedule_line, '^([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+([0-9]{2}:[0-9]{2}|24:00)\s+Uhr\s+bis zum\s+([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+([0-9]{2}:[0-9]{2}|24:00)\s+Uhr'))[3]
        ) as schedule_end_date_text,

        coalesce(
            (regexp_match(last_schedule_line, 'zwischen dem\s+([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+und dem\s+([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+von\s+([0-9]{2}:[0-9]{2}|24:00)\s+bis\s+([0-9]{2}:[0-9]{2}|24:00)'))[4],
            (regexp_match(last_schedule_line, '^([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+von\s+([0-9]{2}:[0-9]{2}|24:00)\s+bis\s+([0-9]{2}:[0-9]{2}|24:00)'))[3],
            (regexp_match(last_schedule_line, '^([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+([0-9]{2}:[0-9]{2}|24:00)\s+bis zum\s+([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+([0-9]{2}:[0-9]{2}|24:00)'))[4],
            (regexp_match(last_schedule_line, '^([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+([0-9]{2}:[0-9]{2}|24:00)\s+Uhr\s+bis zum\s+([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+([0-9]{2}:[0-9]{2}|24:00)\s+Uhr'))[4]
        ) as schedule_end_time_text,

        -- Route direction from route_section_text.
        -- Important: no ^ anchor, because connection rows can contain embedded "Axx: from -> to, zwischen ..."
        (regexp_match(route_section_text, '[A-Z][0-9]+:\s*(.+?)\s*->\s*(.+?),\s*zwischen\s+'))[1]
            as route_direction_from,

        (regexp_match(route_section_text, '[A-Z][0-9]+:\s*(.+?)\s*->\s*(.+?),\s*zwischen\s+'))[2]
            as route_direction_to,

        -- Fallback direction from subtitle
        (regexp_match(subtitle, '^\s*(.+?)\s*->\s*(.+?)\s*$'))[1]
            as subtitle_direction_from,

        (regexp_match(subtitle, '^\s*(.+?)\s*->\s*(.+?)\s*$'))[2]
            as subtitle_direction_to,

        -- Fallback section pair from title, e.g. A7 | Memmingen - Buxheimer Wald
        (regexp_match(title, '^[A-Z][0-9]+\s*\|\s*(.+?)\s+-\s+(.+)$'))[1]
            as section_title_from,

        (regexp_match(title, '^[A-Z][0-9]+\s*\|\s*(.+?)\s+-\s+(.+)$'))[2]
            as section_title_to,

        replace(
            (regexp_match(route_section_text, 'zwischen\s+([0-9]+(?:[,.][0-9]+)?)\s*km\s+hinter\s+'))[1],
            ',',
            '.'
        )::numeric as section_start_offset_km,

        replace(
            (regexp_match(route_section_text, 'und\s+([0-9]+(?:[,.][0-9]+)?)\s*km\s+vor\s+'))[1],
            ',',
            '.'
        )::numeric as section_end_offset_km,

        coalesce(
            (regexp_match(route_section_text, 'zwischen\s+[0-9]+(?:[,.][0-9]+)?\s*km\s+hinter\s+(.+?)\s+und\s+'))[1],
            (regexp_match(route_section_text, 'zwischen\s+(.+?)\s+und\s+'))[1]
        ) as section_start_reference,

        coalesce(
            (regexp_match(route_section_text, 'und\s+[0-9]+(?:[,.][0-9]+)?\s*km\s+vor\s+(.+)$'))[1],
            (regexp_match(route_section_text, 'und\s+(.+)$'))[1]
        ) as section_end_reference,

        replace(
            (regexp_match(route_section_text, '^[A-Z][0-9]+:\s*km\s*([0-9]+(?:[,.][0-9]+)?)\s*-->\s*km\s*([0-9]+(?:[,.][0-9]+)?)'))[1],
            ',',
            '.'
        )::numeric as route_km_start,

        replace(
            (regexp_match(route_section_text, '^[A-Z][0-9]+:\s*km\s*([0-9]+(?:[,.][0-9]+)?)\s*-->\s*km\s*([0-9]+(?:[,.][0-9]+)?)'))[2],
            ',',
            '.'
        )::numeric as route_km_end,

        -- Access/ramp intelligence fields
        (regexp_match(route_section_text, '(?:Auffahrt auf die|Abfahrt von der)\s+([A-Z][0-9]+|B[0-9]+)'))[1]
            as access_road_id,

        coalesce(
            (regexp_match(route_section_text, '(?:Auffahrt auf die|Abfahrt von der)\s+(?:[A-Z][0-9]+|B[0-9]+)[^:]*:\s*(.+)$'))[1],
            (regexp_match(route_section_text, '(?:Auffahrt auf die|Abfahrt von der)\s+(.+)$'))[1]
        ) as access_point_text,

        case
            when impact_symbols is not null and jsonb_typeof(impact_symbols) = 'array'
                then jsonb_array_length(impact_symbols)
            else null
        end as impact_symbol_count,

        case
            when impact_symbols is not null and jsonb_typeof(impact_symbols) = 'array'
                then (
                    select count(*)
                    from jsonb_array_elements_text(impact_symbols) as s(symbol)
                    where symbol = 'CLOSED'
                )
            else 0
        end as closed_symbol_count,

        case
            when impact_symbols is not null and jsonb_typeof(impact_symbols) = 'array'
                then (
                    select count(*)
                    from jsonb_array_elements_text(impact_symbols) as s(symbol)
                    where symbol ilike 'ARROW%'
                )
            else 0
        end as arrow_symbol_count,

        case
            when geometry_coordinates is not null and jsonb_typeof(geometry_coordinates) = 'array'
                then jsonb_array_length(geometry_coordinates)
            else null
        end as geometry_point_count

    from cleaned

),

validated as (

    select
        *,

        case
            when description_begin_date_text is not null
             and description_begin_time_text is not null
                then to_timestamp(
                    description_begin_date_text || ' ' || description_begin_time_text,
                    'DD.MM.YY HH24:MI'
                )::timestamp
            else null
        end as description_begin_at,

        case
            when description_end_date_text is not null
             and description_end_time_text is not null
                then to_timestamp(
                    description_end_date_text || ' ' || description_end_time_text,
                    'DD.MM.YY HH24:MI'
                )::timestamp
            else null
        end as description_end_at,

        case
            when overall_measure_end_text is not null
                then to_date(overall_measure_end_text, 'DD.MM.YY')
            else null
        end as overall_measure_end_date,

        case
            when schedule_start_date_text is not null
                then to_date(schedule_start_date_text, 'DD.MM.YY')
            else null
        end as schedule_start_date,

        case
            when schedule_end_date_text is not null
                then to_date(schedule_end_date_text, 'DD.MM.YY')
            else null
        end as schedule_end_date,

        case
            when schedule_start_time_text = '24:00' then time '00:00'
            when schedule_start_time_text is not null then schedule_start_time_text::time
            else null
        end as schedule_start_time,

        case
            when schedule_end_time_text = '24:00' then time '00:00'
            when schedule_end_time_text is not null then schedule_end_time_text::time
            else null
        end as schedule_end_time

    from extracted

),

classified as (

    select
        *,

        case
            when display_type = 'ROADWORKS' then 'standard_roadwork'
            when display_type = 'SHORT_TERM_ROADWORKS' then 'short_term_roadwork'
            else 'unknown'
        end as roadwork_type,

        case
            when route_section_text ~ '^[A-Z][0-9]+:\s*km\s*[0-9]+'
                then 'km_marker_section'

            when route_section_text ~ '^[A-Z][0-9]+:\s*.+\s*->\s*.+,\s*zwischen\s+'
                then 'directional_section'

            when route_section_text ilike 'Auffahrt auf die%'
                then 'entry_ramp_section'

            when route_section_text ilike 'Abfahrt von der%'
                then 'exit_ramp_section'

            when route_section_text ilike 'Von Auffahrt%'
                then 'entry_to_main_connection_section'

            when route_section_text ilike 'Von Abfahrt%'
                then 'exit_to_main_connection_section'

            else 'unknown_or_unparsed_section'
        end as route_section_type,

        coalesce(route_direction_from, subtitle_direction_from) as route_direction_from_final,
        coalesce(route_direction_to, subtitle_direction_to) as route_direction_to_final,

        case
            when route_direction_from is not null and route_direction_to is not null
                then 'route_section_text'
            when subtitle_direction_from is not null and subtitle_direction_to is not null
                then 'subtitle'
            else 'missing'
        end as route_direction_source,

        case
            when section_title_from is not null and section_title_to is not null
                then true
            else false
        end as has_title_section_pair,

        case
            when max_width_m is not null and max_width_m > 20 then null
            when max_width_m is not null and max_width_m <= 0 then null
            else max_width_m
        end as max_width_m_clean,

        case
            when max_width_m is not null and (max_width_m > 20 or max_width_m <= 0)
                then true
            else false
        end as is_suspicious_width_value,

        case
            when route_recommendation is not null
             and route_recommendation::text not in ('null', '[]', '{}')
                then true
            else false
        end as has_non_empty_route_recommendation,

        case
            when description_begin_at is not null and description_end_at is not null
                then 'construction_phase'

            when schedule_start_date is not null
             and schedule_end_date is not null
             and schedule_start_time is not null
             and schedule_end_time is not null
                then 'recurring_schedule_window'

            when has_schedule_exception = true
                then 'schedule_exception_unparsed'

            else 'unknown'
        end as event_time_pattern

    from validated

),

final_base as (

    select
        *,

        case
            when schedule_start_date is not null and schedule_start_time is not null
                then (schedule_start_date + schedule_start_time)::timestamp
            else null
        end as schedule_start_at,

        case
            when schedule_end_date is not null
             and schedule_end_time is not null
             and schedule_end_time_text = '24:00'
                then (schedule_end_date + interval '1 day')::timestamp

            when schedule_end_date is not null
             and schedule_end_time is not null
                then (schedule_end_date + schedule_end_time)::timestamp

            else null
        end as schedule_end_at,

        coalesce(
            description_begin_at,
            case
                when schedule_start_date is not null and schedule_start_time is not null
                    then (schedule_start_date + schedule_start_time)::timestamp
                else null
            end,
            start_timestamp::timestamp
        ) as event_start_at,

        coalesce(
            description_end_at,
            case
                when schedule_end_date is not null
                 and schedule_end_time is not null
                 and schedule_end_time_text = '24:00'
                    then (schedule_end_date + interval '1 day')::timestamp

                when schedule_end_date is not null
                 and schedule_end_time is not null
                    then (schedule_end_date + schedule_end_time)::timestamp

                else null
            end,
            overall_measure_end_date::timestamp
        ) as event_end_at

    from classified

),

final as (

    select
        id,
        snapshot_id,
        snapshot_time,
        snapshot_date,

        road_id,
        endpoint,
        identifier,
        display_type,
        roadwork_type,

        title,
        subtitle,

        latitude,
        longitude,
        point,

        is_blocked,
        is_future,

        start_timestamp,
        start_timestamp_raw,

        event_time_pattern,
        event_start_at,
        event_end_at,

        description_text,
        route_section_text,
        roadwork_description_text,

        route_section_type,

        route_direction_from,
        route_direction_to,
        subtitle_direction_from,
        subtitle_direction_to,
        route_direction_from_final,
        route_direction_to_final,
        route_direction_source,

        section_title_from,
        section_title_to,
        has_title_section_pair,

        section_start_offset_km,
        section_start_reference,
        section_end_offset_km,
        section_end_reference,
        route_km_start,
        route_km_end,

        access_road_id,
        access_point_text,

        length_km,
        max_speed_kmh,
        max_width_m,
        max_width_m_clean,
        is_suspicious_width_value,

        description_begin_at,
        description_end_at,

        schedule_start_date,
        schedule_end_date,
        schedule_start_time,
        schedule_end_time,
        schedule_start_at,
        schedule_end_at,

        overall_measure_end_date,

        description_begin_date_text,
        description_begin_time_text,
        description_end_date_text,
        description_end_time_text,
        overall_measure_end_text,

        schedule_start_date_text,
        schedule_end_date_text,
        schedule_start_time_text,
        schedule_end_time_text,

        schedule_window_count,
        first_schedule_line,
        last_schedule_line,

        has_schedule_exception,
        schedule_exception_line,
        schedule_exception_dates_text,

        impact_lower,
        impact_upper,
        impact_symbol_count,
        closed_symbol_count,
        arrow_symbol_count,

        icon_code,
        start_lc_position,
        route_recommendation,
        has_non_empty_route_recommendation,
        lorry_parking_feature_icons,

        geometry_type,
        geometry_point_count,

        case
            when display_type = 'ROADWORKS' then true
            else false
        end as is_standard_roadwork,

        case
            when display_type = 'SHORT_TERM_ROADWORKS' then true
            else false
        end as is_short_term_roadwork,

        case
            when start_timestamp is not null then true
            else false
        end as has_start_timestamp,

        case
            when event_start_at is not null then true
            else false
        end as has_event_start_at,

        case
            when event_end_at is not null then true
            else false
        end as has_event_end_at,

        case
            when description_begin_at is not null then true
            else false
        end as has_description_begin_at,

        case
            when description_end_at is not null then true
            else false
        end as has_description_end_at,

        case
            when schedule_start_at is not null then true
            else false
        end as has_schedule_start_at,

        case
            when schedule_end_at is not null then true
            else false
        end as has_schedule_end_at,

        case
            when overall_measure_end_date is not null then true
            else false
        end as has_overall_measure_end_date,

        case
            when length_km is not null then true
            else false
        end as has_length_km,

        case
            when max_speed_kmh is not null then true
            else false
        end as has_max_speed_kmh,

        case
            when max_width_m_clean is not null then true
            else false
        end as has_max_width_m_clean,

        case
            when max_width_m is not null then true
            else false
        end as has_max_width_m_raw,

        case
            when description_text ilike '%Länge: konnte nicht ermittelt werden%' then true
            else false
        end as has_unknown_length_text,

        case
            when schedule_window_count > 0 then true
            else false
        end as has_schedule_window,

        case
            when schedule_window_count > 1 then true
            else false
        end as has_multiple_schedule_windows,

        case
            when description_text is not null and trim(description_text) <> '' then true
            else false
        end as has_description_text,

        case
            when impact_symbols is not null then true
            else false
        end as has_impact_symbols,

        case
            when geometry is not null then true
            else false
        end as has_geometry,

        case
            when impact is not null then true
            else false
        end as has_impact,

        case
            when route_section_text is not null and trim(route_section_text) <> ''
              or route_direction_source <> 'missing'
              or has_title_section_pair = true
                then true
            else false
        end as has_usable_route_context,

        case
            when access_road_id is not null or access_point_text is not null
                then true
            else false
        end as has_access_point_context,

        case
            when description_text ilike '%Zeitraum dieser Bauphase:%' then 'construction_phase_begin_end'
            when description_text ilike '%Die Baustelle ist zu folgenden Zeiträumen gültig:%' then 'schedule_windows'
            else 'other_or_unknown'
        end as description_pattern_type,

        case
            when start_timestamp is not null then 'api_field'
            when description_begin_at is not null then 'description_begin_pattern'
            when schedule_start_at is not null then 'description_schedule_pattern'
            when has_schedule_exception = true then 'schedule_exception_unparsed'
            when description_text ilike '%gültig:%' then 'description_schedule_pattern_unparsed'
            else 'missing_or_unknown'
        end as timestamp_source_hint,

        description,
        impact,
        impact_symbols,

        -- Preserve exact geometry for later map-line visuals
        geometry,
        geometry_coordinates,

        raw_json,
        inserted_at

    from final_base

)

select *
from final