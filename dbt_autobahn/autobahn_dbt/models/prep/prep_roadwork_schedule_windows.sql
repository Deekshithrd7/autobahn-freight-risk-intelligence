{{ config(materialized='table') }}

with source as (

    select *
    from {{ ref('prep_roadworks') }}
    where event_time_pattern = 'recurring_schedule_window'

),

description_lines as (

    select
        s.id as roadwork_row_id,
        s.snapshot_id,
        s.snapshot_time,
        s.snapshot_date,

        s.road_id,
        s.endpoint,
        s.identifier,
        s.display_type,
        s.roadwork_type,

        s.title,
        s.subtitle,

        s.route_section_text,
        s.route_section_type,
        s.route_direction_from_final,
        s.route_direction_to_final,
        s.route_direction_source,
        s.section_title_from,
        s.section_title_to,
        s.access_road_id,
        s.access_point_text,

        s.latitude,
        s.longitude,
        s.point,

        s.length_km,
        s.max_speed_kmh,
        s.max_width_m_clean,
        s.is_suspicious_width_value,

        s.has_schedule_exception,
        s.schedule_exception_line,
        s.schedule_exception_dates_text,

        s.geometry_type,
        s.geometry_point_count,

        t.ordinality as source_line_number,
        t.description_line as schedule_line,

        s.inserted_at

    from source s
    cross join lateral jsonb_array_elements_text(
        case
            when jsonb_typeof(s.description) = 'array' then s.description
            else '[]'::jsonb
        end
    ) with ordinality as t(description_line, ordinality)

),

active_schedule_lines as (

    select
        *,

        case
            when schedule_line ~* '^Jeden Tag zwischen dem'
                then 'daily_between_dates'

            when schedule_line ~* '^Jeden .* zwischen dem'
                then 'specific_weekdays_between_dates'

            when schedule_line ~* '^[0-9]{2}\.[0-9]{2}\.[0-9]{2}\s+von\s+'
                then 'single_date_from_to'

            when schedule_line ~* '^[0-9]{2}\.[0-9]{2}\.[0-9]{2}\s+[0-9]{2}:[0-9]{2}\s+Uhr\s+bis zum'
                then 'explicit_start_until_end_with_uhr'

            when schedule_line ~* '^[0-9]{2}\.[0-9]{2}\.[0-9]{2}\s+[0-9]{2}:[0-9]{2}\s+bis zum'
                then 'explicit_start_until_end'

            else 'other_unclassified'
        end as schedule_line_pattern

    from description_lines

    where schedule_line !~* 'Die Baustelle gilt nicht an folgenden Tagen'
      and schedule_line ~* '([0-9]{2}\.[0-9]{2}\.[0-9]{2}|Jeden).*(von|bis|zwischen|zum|Uhr)'

),

filtered as (

    select *
    from active_schedule_lines
    where schedule_line_pattern <> 'other_unclassified'

),

numbered as (

    select
        *,
        row_number() over (
            partition by roadwork_row_id
            order by source_line_number
        ) as window_number
    from filtered

),

extracted as (

    select
        *,

        case
            when schedule_line_pattern = 'daily_between_dates'
                then 'daily'

            when schedule_line_pattern = 'specific_weekdays_between_dates'
                then 'specific_weekdays'

            when schedule_line_pattern in (
                'single_date_from_to',
                'explicit_start_until_end',
                'explicit_start_until_end_with_uhr'
            )
                then 'single_or_explicit_date'

            else 'unknown'
        end as frequency_type,

        case
            when schedule_line_pattern in ('daily_between_dates', 'specific_weekdays_between_dates')
                then 'recurring_window_boundary'

            when schedule_line_pattern in (
                'single_date_from_to',
                'explicit_start_until_end',
                'explicit_start_until_end_with_uhr'
            )
                then 'continuous_window'

            else 'unknown'
        end as window_datetime_interpretation,

        case
            when schedule_line_pattern in ('daily_between_dates', 'specific_weekdays_between_dates')
                then true
            else false
        end as is_recurring_window,

        case
            when schedule_line_pattern in (
                'single_date_from_to',
                'explicit_start_until_end',
                'explicit_start_until_end_with_uhr'
            )
                then true
            else false
        end as is_continuous_window,

        case
            when schedule_line_pattern = 'daily_between_dates'
                then 'Jeden Tag'

            when schedule_line_pattern = 'specific_weekdays_between_dates'
                then (regexp_match(schedule_line, '^Jeden\s+(.+?)\s+zwischen dem'))[1]

            else null
        end as weekday_pattern_text,

        coalesce(
            (regexp_match(schedule_line, 'zwischen dem\s+([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+und dem\s+([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+von\s+([0-9]{2}:[0-9]{2}|24:00)\s+bis\s+([0-9]{2}:[0-9]{2}|24:00)'))[1],
            (regexp_match(schedule_line, '^([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+von\s+([0-9]{2}:[0-9]{2}|24:00)\s+bis\s+([0-9]{2}:[0-9]{2}|24:00)'))[1],
            (regexp_match(schedule_line, '^([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+([0-9]{2}:[0-9]{2}|24:00)\s+bis zum\s+([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+([0-9]{2}:[0-9]{2}|24:00)'))[1],
            (regexp_match(schedule_line, '^([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+([0-9]{2}:[0-9]{2}|24:00)\s+Uhr\s+bis zum\s+([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+([0-9]{2}:[0-9]{2}|24:00)\s+Uhr'))[1]
        ) as window_start_date_text,

        coalesce(
            (regexp_match(schedule_line, 'zwischen dem\s+([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+und dem\s+([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+von\s+([0-9]{2}:[0-9]{2}|24:00)\s+bis\s+([0-9]{2}:[0-9]{2}|24:00)'))[3],
            (regexp_match(schedule_line, '^([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+von\s+([0-9]{2}:[0-9]{2}|24:00)\s+bis\s+([0-9]{2}:[0-9]{2}|24:00)'))[2],
            (regexp_match(schedule_line, '^([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+([0-9]{2}:[0-9]{2}|24:00)\s+bis zum\s+([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+([0-9]{2}:[0-9]{2}|24:00)'))[2],
            (regexp_match(schedule_line, '^([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+([0-9]{2}:[0-9]{2}|24:00)\s+Uhr\s+bis zum\s+([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+([0-9]{2}:[0-9]{2}|24:00)\s+Uhr'))[2]
        ) as window_start_time_text,

        coalesce(
            (regexp_match(schedule_line, 'zwischen dem\s+([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+und dem\s+([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+von\s+([0-9]{2}:[0-9]{2}|24:00)\s+bis\s+([0-9]{2}:[0-9]{2}|24:00)'))[2],
            (regexp_match(schedule_line, '^([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+von\s+([0-9]{2}:[0-9]{2}|24:00)\s+bis\s+([0-9]{2}:[0-9]{2}|24:00)'))[1],
            (regexp_match(schedule_line, '^([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+([0-9]{2}:[0-9]{2}|24:00)\s+bis zum\s+([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+([0-9]{2}:[0-9]{2}|24:00)'))[3],
            (regexp_match(schedule_line, '^([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+([0-9]{2}:[0-9]{2}|24:00)\s+Uhr\s+bis zum\s+([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+([0-9]{2}:[0-9]{2}|24:00)\s+Uhr'))[3]
        ) as window_end_date_text,

        coalesce(
            (regexp_match(schedule_line, 'zwischen dem\s+([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+und dem\s+([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+von\s+([0-9]{2}:[0-9]{2}|24:00)\s+bis\s+([0-9]{2}:[0-9]{2}|24:00)'))[4],
            (regexp_match(schedule_line, '^([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+von\s+([0-9]{2}:[0-9]{2}|24:00)\s+bis\s+([0-9]{2}:[0-9]{2}|24:00)'))[3],
            (regexp_match(schedule_line, '^([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+([0-9]{2}:[0-9]{2}|24:00)\s+bis zum\s+([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+([0-9]{2}:[0-9]{2}|24:00)'))[4],
            (regexp_match(schedule_line, '^([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+([0-9]{2}:[0-9]{2}|24:00)\s+Uhr\s+bis zum\s+([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+([0-9]{2}:[0-9]{2}|24:00)\s+Uhr'))[4]
        ) as window_end_time_text

    from numbered

),

validated as (

    select
        *,

        case
            when window_start_date_text is not null
                then to_date(window_start_date_text, 'DD.MM.YY')
            else null
        end as window_start_date,

        case
            when window_end_date_text is not null
                then to_date(window_end_date_text, 'DD.MM.YY')
            else null
        end as window_end_date,

        case
            when window_start_time_text = '24:00' then time '00:00'
            when window_start_time_text is not null then window_start_time_text::time
            else null
        end as window_start_time,

        case
            when window_end_time_text = '24:00' then time '00:00'
            when window_end_time_text is not null then window_end_time_text::time
            else null
        end as window_end_time

    from extracted

),

final_base as (

    select
        *,

        case
            when window_start_date is not null and window_start_time is not null
                then (window_start_date + window_start_time)::timestamp
            else null
        end as window_start_at,

        case
            when window_end_date is not null
             and window_end_time is not null
             and window_end_time_text = '24:00'
                then (window_end_date + interval '1 day')::timestamp

            when window_end_date is not null
             and window_end_time is not null
             and window_start_date = window_end_date
             and window_end_time <= window_start_time
                then (window_end_date + interval '1 day' + window_end_time)::timestamp

            when window_end_date is not null and window_end_time is not null
                then (window_end_date + window_end_time)::timestamp

            else null
        end as window_end_at,

        case
            when window_start_time is not null
             and window_end_time is not null
             and (
                    window_end_time_text = '24:00'
                 or window_end_time <= window_start_time
             )
                then true
            else false
        end as crosses_midnight,

        case
            when window_start_time is not null
             and window_end_time is not null
             and (
                    window_end_time_text = '24:00'
                 or window_end_time <= window_start_time
                 or window_start_time >= time '20:00'
                 or window_start_time < time '06:00'
                 or window_end_time <= time '06:00'
             )
                then true
            else false
        end as is_night_window,

        case
            when frequency_type = 'daily' then true
            when weekday_pattern_text ilike '%Montag%' then true
            else false
        end as applies_monday,

        case
            when frequency_type = 'daily' then true
            when weekday_pattern_text ilike '%Dienstag%' then true
            else false
        end as applies_tuesday,

        case
            when frequency_type = 'daily' then true
            when weekday_pattern_text ilike '%Mittwoch%' then true
            else false
        end as applies_wednesday,

        case
            when frequency_type = 'daily' then true
            when weekday_pattern_text ilike '%Donnerstag%' then true
            else false
        end as applies_thursday,

        case
            when frequency_type = 'daily' then true
            when weekday_pattern_text ilike '%Freitag%' then true
            else false
        end as applies_friday,

        case
            when frequency_type = 'daily' then true
            when weekday_pattern_text ilike '%Samstag%' then true
            else false
        end as applies_saturday,

        case
            when frequency_type = 'daily' then true
            when weekday_pattern_text ilike '%Sonntag%' then true
            else false
        end as applies_sunday

    from validated

),

final as (

    select
        roadwork_row_id,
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

        window_number,
        source_line_number,
        schedule_line,
        schedule_line_pattern,
        frequency_type,

        window_datetime_interpretation,
        is_recurring_window,
        is_continuous_window,

        weekday_pattern_text,

        window_start_date,
        window_end_date,
        window_start_time,
        window_end_time,
        window_start_at,
        window_end_at,

        case
            when window_start_time is not null
             and window_end_time is not null
             and (
                    window_end_time_text = '24:00'
                 or window_end_time <= window_start_time
             )
                then (
                    extract(
                        epoch from (
                            (interval '24 hours' - (window_start_time - time '00:00'))
                            + (window_end_time - time '00:00')
                        )
                    ) / 3600.0
                )::numeric(12,2)

            when window_start_time is not null and window_end_time is not null
                then (
                    extract(epoch from (window_end_time - window_start_time)) / 3600.0
                )::numeric(12,2)

            else null
        end as daily_window_duration_hours,

        case
            when is_continuous_window = true
             and window_start_at is not null
             and window_end_at is not null
                then (
                    extract(epoch from (window_end_at - window_start_at)) / 3600.0
                )::numeric(12,2)
            else null
        end as continuous_window_duration_hours,

        case
            when window_start_date is not null and window_end_date is not null
                then window_end_date - window_start_date
            else null
        end as window_date_span_days,

        crosses_midnight,
        is_night_window,

        applies_monday,
        applies_tuesday,
        applies_wednesday,
        applies_thursday,
        applies_friday,
        applies_saturday,
        applies_sunday,

        has_schedule_exception,
        schedule_exception_line,
        schedule_exception_dates_text,

        route_section_text,
        route_section_type,
        route_direction_from_final,
        route_direction_to_final,
        route_direction_source,
        section_title_from,
        section_title_to,
        access_road_id,
        access_point_text,

        latitude,
        longitude,
        point,

        length_km,
        max_speed_kmh,
        max_width_m_clean,
        is_suspicious_width_value,

        geometry_type,
        geometry_point_count,

        case
            when window_start_at is not null then true
            else false
        end as has_window_start_at,

        case
            when window_end_at is not null then true
            else false
        end as has_window_end_at,

        case
            when window_end_at is not null
             and window_start_at is not null
             and window_end_at < window_start_at
                then true
            else false
        end as has_invalid_window_order,

        case
            when schedule_line is not null and trim(schedule_line) <> '' then true
            else false
        end as has_schedule_line,


        inserted_at

    from final_base

)

select *
from final
