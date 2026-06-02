{{ config(materialized='table') }}

with parent as (

    select
        closure_row_id,
        snapshot_id,
        snapshot_at,
        snapshot_date,

        road_id,
        display_type,
        closure_record_type,
        closure_type,
        closure_scope,
        closure_severity_level,
        closure_severity_score,

        identifier,
        title,
        subtitle,

        closure_timing_family,

        phase_begin_line,
        phase_end_line,
        phase_start_at,
        phase_end_at,

        route_section_group,
        route_section_text,
        route_direction_from,
        route_direction_to,
        title_section_from,
        title_section_to,

        is_future,
        closure_temporal_status,

        latitude,
        longitude,
        point,
        geometry_type,
        geometry_point_count,

        description

    from {{ ref('prep_closures') }}

),

description_lines as (

    select
        p.closure_row_id,
        p.snapshot_id,
        p.snapshot_at,
        p.snapshot_date,

        p.road_id,
        p.display_type,
        p.closure_record_type,
        p.closure_type,
        p.closure_scope,
        p.closure_severity_level,
        p.closure_severity_score,

        p.identifier,
        p.title,
        p.subtitle,

        p.closure_timing_family,

        p.phase_begin_line,
        p.phase_end_line,
        p.phase_start_at,
        p.phase_end_at,

        p.route_section_group,
        p.route_section_text,
        p.route_direction_from,
        p.route_direction_to,
        p.title_section_from,
        p.title_section_to,

        p.is_future,
        p.closure_temporal_status,

        p.latitude,
        p.longitude,
        p.point,
        p.geometry_type,
        p.geometry_point_count,

        t.ordinality as source_line_number,
        trim(t.description_line) as schedule_line

    from parent p
    cross join lateral jsonb_array_elements_text(
        case
            when jsonb_typeof(p.description) = 'array' then p.description
            else '[]'::jsonb
        end
    ) with ordinality as t(description_line, ordinality)

),

active_schedule_lines as (

    select
        *,

        case
            when schedule_line ~* '^Beginn:\s+[0-9]{2}\.[0-9]{2}\.[0-9]{2}\s+um\s+[0-9]{2}:[0-9]{2}\s+Uhr'
                then 'construction_phase_begin_end'

            when schedule_line ~* '^Jeden Tag zwischen dem\s+[0-9]{2}\.[0-9]{2}\.[0-9]{2}\s+und dem\s+[0-9]{2}\.[0-9]{2}\.[0-9]{2}\s+von\s+([0-9]{2}:[0-9]{2}|24:00)\s+bis\s+([0-9]{2}:[0-9]{2}|24:00)\s+Uhr\.?$'
                then 'daily_between_dates'

            when schedule_line ~* '^Täglich\s+zwischen\s+dem\s+[0-9]{2}\.[0-9]{2}\.[0-9]{2}\s+und\s+dem\s+[0-9]{2}\.[0-9]{2}\.[0-9]{2}\s+von\s+([0-9]{2}:[0-9]{2}|24:00)\s+bis\s+([0-9]{2}:[0-9]{2}|24:00)\s+Uhr\.?$'
                then 'daily_between_dates'

            when schedule_line ~* '^Jeden\s+.+\s+zwischen\s+dem\s+[0-9]{2}\.[0-9]{2}\.[0-9]{2}\s+und\s+dem\s+[0-9]{2}\.[0-9]{2}\.[0-9]{2}\s+von\s+([0-9]{2}:[0-9]{2}|24:00)\s+bis\s+([0-9]{2}:[0-9]{2}|24:00)\s+Uhr\.?$'
                then 'specific_weekdays_between_dates'

            when schedule_line ~* '^[0-9]{2}\.[0-9]{2}\.[0-9]{2}\s+von\s+([0-9]{2}:[0-9]{2}|24:00)\s+bis\s+([0-9]{2}:[0-9]{2}|24:00)\s+Uhr\.?$'
                then 'single_date_from_to'

            when schedule_line ~* '^[0-9]{2}\.[0-9]{2}\.[0-9]{2}\s+([0-9]{2}:[0-9]{2}|24:00)\s+Uhr\s+bis\s+zum\s+[0-9]{2}\.[0-9]{2}\.[0-9]{2}\s+([0-9]{2}:[0-9]{2}|24:00)\s+Uhr\.?$'
                then 'explicit_start_until_end_with_uhr'

            when schedule_line ~* '^[0-9]{2}\.[0-9]{2}\.[0-9]{2}\s+([0-9]{2}:[0-9]{2}|24:00)\s+bis\s+zum\s+[0-9]{2}\.[0-9]{2}\.[0-9]{2}\s+([0-9]{2}:[0-9]{2}|24:00)\s+Uhr\.?$'
                then 'explicit_start_until_end'

            else 'other_unclassified'
        end as schedule_line_pattern

    from description_lines

    where schedule_line ~* '^Beginn:\s+[0-9]{2}\.[0-9]{2}\.[0-9]{2}\s+um\s+[0-9]{2}:[0-9]{2}\s+Uhr'
       or schedule_line ~* '^Jeden Tag zwischen dem'
       or schedule_line ~* '^Täglich\s+zwischen\s+dem'
       or schedule_line ~* '^Jeden\s+.+\s+zwischen\s+dem'
       or schedule_line ~* '^[0-9]{2}\.[0-9]{2}\.[0-9]{2}\s+von\s+'
       or schedule_line ~* '^[0-9]{2}\.[0-9]{2}\.[0-9]{2}\s+([0-9]{2}:[0-9]{2}|24:00)\s+Uhr\s+bis\s+zum'
       or schedule_line ~* '^[0-9]{2}\.[0-9]{2}\.[0-9]{2}\s+([0-9]{2}:[0-9]{2}|24:00)\s+bis\s+zum'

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
            partition by closure_row_id
            order by source_line_number
        ) as window_number
    from filtered

),

extracted as (

    select
        *,

        case
            when schedule_line_pattern = 'construction_phase_begin_end'
                then 'construction_phase'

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
            when schedule_line_pattern in (
                'construction_phase_begin_end',
                'single_date_from_to',
                'explicit_start_until_end',
                'explicit_start_until_end_with_uhr'
            )
                then 'continuous_window'

            when schedule_line_pattern in (
                'daily_between_dates',
                'specific_weekdays_between_dates'
            )
                then 'recurring_window_boundary'

            else 'unknown'
        end as window_datetime_interpretation,

        case
            when schedule_line_pattern in (
                'daily_between_dates',
                'specific_weekdays_between_dates'
            )
                then true
            else false
        end as is_recurring_window,

        case
            when schedule_line_pattern in (
                'construction_phase_begin_end',
                'single_date_from_to',
                'explicit_start_until_end',
                'explicit_start_until_end_with_uhr'
            )
                then true
            else false
        end as is_continuous_window,

        case
            when schedule_line_pattern = 'daily_between_dates'
                then 'Täglich'

            when schedule_line_pattern = 'specific_weekdays_between_dates'
                then trim((regexp_match(schedule_line, '^Jeden\s+(.+?)\s+zwischen\s+dem'))[1])

            else null
        end as weekday_pattern_text,

        coalesce(
            case
                when schedule_line_pattern = 'construction_phase_begin_end'
                    then to_char(phase_start_at::date, 'DD.MM.YY')
            end,

            (regexp_match(schedule_line, 'zwischen\s+dem\s+([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+und\s+dem\s+([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+von\s+([0-9]{2}:[0-9]{2}|24:00)\s+bis\s+([0-9]{2}:[0-9]{2}|24:00)\s+Uhr'))[1],

            (regexp_match(schedule_line, '^([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+von\s+([0-9]{2}:[0-9]{2}|24:00)\s+bis\s+([0-9]{2}:[0-9]{2}|24:00)\s+Uhr'))[1],

            (regexp_match(schedule_line, '^([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+([0-9]{2}:[0-9]{2}|24:00)\s+bis\s+zum\s+([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+([0-9]{2}:[0-9]{2}|24:00)\s+Uhr'))[1],

            (regexp_match(schedule_line, '^([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+([0-9]{2}:[0-9]{2}|24:00)\s+Uhr\s+bis\s+zum\s+([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+([0-9]{2}:[0-9]{2}|24:00)\s+Uhr'))[1]
        ) as window_start_date_text,

        coalesce(
            case
                when schedule_line_pattern = 'construction_phase_begin_end'
                    then to_char(phase_start_at, 'HH24:MI')
            end,

            (regexp_match(schedule_line, 'zwischen\s+dem\s+([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+und\s+dem\s+([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+von\s+([0-9]{2}:[0-9]{2}|24:00)\s+bis\s+([0-9]{2}:[0-9]{2}|24:00)\s+Uhr'))[3],

            (regexp_match(schedule_line, '^([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+von\s+([0-9]{2}:[0-9]{2}|24:00)\s+bis\s+([0-9]{2}:[0-9]{2}|24:00)\s+Uhr'))[2],

            (regexp_match(schedule_line, '^([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+([0-9]{2}:[0-9]{2}|24:00)\s+bis\s+zum\s+([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+([0-9]{2}:[0-9]{2}|24:00)\s+Uhr'))[2],

            (regexp_match(schedule_line, '^([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+([0-9]{2}:[0-9]{2}|24:00)\s+Uhr\s+bis\s+zum\s+([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+([0-9]{2}:[0-9]{2}|24:00)\s+Uhr'))[2]
        ) as window_start_time_text,

        coalesce(
            case
                when schedule_line_pattern = 'construction_phase_begin_end'
                    then to_char(phase_end_at::date, 'DD.MM.YY')
            end,

            (regexp_match(schedule_line, 'zwischen\s+dem\s+([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+und\s+dem\s+([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+von\s+([0-9]{2}:[0-9]{2}|24:00)\s+bis\s+([0-9]{2}:[0-9]{2}|24:00)\s+Uhr'))[2],

            (regexp_match(schedule_line, '^([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+von\s+([0-9]{2}:[0-9]{2}|24:00)\s+bis\s+([0-9]{2}:[0-9]{2}|24:00)\s+Uhr'))[1],

            (regexp_match(schedule_line, '^([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+([0-9]{2}:[0-9]{2}|24:00)\s+bis\s+zum\s+([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+([0-9]{2}:[0-9]{2}|24:00)\s+Uhr'))[3],

            (regexp_match(schedule_line, '^([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+([0-9]{2}:[0-9]{2}|24:00)\s+Uhr\s+bis\s+zum\s+([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+([0-9]{2}:[0-9]{2}|24:00)\s+Uhr'))[3]
        ) as window_end_date_text,

        coalesce(
            case
                when schedule_line_pattern = 'construction_phase_begin_end'
                    then to_char(phase_end_at, 'HH24:MI')
            end,

            (regexp_match(schedule_line, 'zwischen\s+dem\s+([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+und\s+dem\s+([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+von\s+([0-9]{2}:[0-9]{2}|24:00)\s+bis\s+([0-9]{2}:[0-9]{2}|24:00)\s+Uhr'))[4],

            (regexp_match(schedule_line, '^([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+von\s+([0-9]{2}:[0-9]{2}|24:00)\s+bis\s+([0-9]{2}:[0-9]{2}|24:00)\s+Uhr'))[3],

            (regexp_match(schedule_line, '^([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+([0-9]{2}:[0-9]{2}|24:00)\s+bis\s+zum\s+([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+([0-9]{2}:[0-9]{2}|24:00)\s+Uhr'))[4],

            (regexp_match(schedule_line, '^([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+([0-9]{2}:[0-9]{2}|24:00)\s+Uhr\s+bis\s+zum\s+([0-9]{2}\.[0-9]{2}\.[0-9]{2})\s+([0-9]{2}:[0-9]{2}|24:00)\s+Uhr'))[4]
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
        end as raw_window_start_date,

        case
            when window_end_date_text is not null
                then to_date(window_end_date_text, 'DD.MM.YY')
            else null
        end as raw_window_end_date,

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

normalised as (

    select
        *,

        raw_window_start_date as window_start_date,

        case
            when window_end_time_text = '24:00'
                then raw_window_end_date + 1

            when schedule_line_pattern = 'single_date_from_to'
             and window_start_time is not null
             and window_end_time is not null
             and window_end_time <= window_start_time
                then raw_window_end_date + 1

            else raw_window_end_date
        end as window_end_date,

        case
            when window_end_time_text = '24:00' then true

            when schedule_line_pattern = 'single_date_from_to'
             and window_start_time is not null
             and window_end_time is not null
             and window_end_time <= window_start_time
                then true

            else false
        end as crosses_midnight,

        case
            when window_start_time is not null
             and window_end_time is not null
             and (
                    window_end_time_text = '24:00'
                 or window_start_time >= time '20:00'
                 or window_start_time < time '06:00'
                 or window_end_time <= time '06:00'
                 or (
                        schedule_line_pattern = 'single_date_from_to'
                    and window_end_time <= window_start_time
                    )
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

datetime_build as (

    select
        *,

        case
            when window_start_date is not null and window_start_time is not null
                then window_start_date::timestamp + window_start_time
            else null
        end as window_start_at,

        case
            when window_end_date is not null and window_end_time is not null
                then window_end_date::timestamp + window_end_time
            else null
        end as window_end_at,

        case
            when window_start_date is not null and window_end_date is not null
                then window_end_date - window_start_date
            else null
        end as window_date_span_days

    from normalised

),

durations as (

    select
        *,

        case
            when window_start_time is not null
             and window_end_time is not null
                then
                    case
                        when window_end_time_text = '24:00'
                            then round(
                                (
                                    extract(epoch from (
                                        (raw_window_start_date + 1)::timestamp
                                        -
                                        (raw_window_start_date::timestamp + window_start_time)
                                    )) / 3600.0
                                )::numeric,
                                2
                            )

                        when window_end_time <= window_start_time
                            then round(
                                (
                                    extract(epoch from (
                                        (raw_window_start_date + 1)::timestamp + window_end_time
                                        -
                                        (raw_window_start_date::timestamp + window_start_time)
                                    )) / 3600.0
                                )::numeric,
                                2
                            )

                        else round(
                            (
                                extract(epoch from (
                                    raw_window_start_date::timestamp + window_end_time
                                    -
                                    (raw_window_start_date::timestamp + window_start_time)
                                )) / 3600.0
                            )::numeric,
                            2
                        )
                    end
            else null
        end as daily_window_duration_hours,

        case
            when is_continuous_window = true
             and window_start_at is not null
             and window_end_at is not null
                then round(
                    (extract(epoch from (window_end_at - window_start_at)) / 3600.0)::numeric,
                    2
                )
            else null
        end as continuous_window_duration_hours

    from datetime_build

),

final as (

    select
        md5(
            coalesce(closure_row_id::text, '') || '|' ||
            coalesce(source_line_number::text, '') || '|' ||
            coalesce(schedule_line_pattern::text, '')
        ) as closure_schedule_window_id,

        closure_row_id,

        snapshot_id,
        snapshot_at,
        snapshot_date,

        road_id,
        display_type,
        closure_record_type,
        closure_type,
        closure_scope,
        closure_severity_level,
        closure_severity_score,

        identifier,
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

        daily_window_duration_hours,
        continuous_window_duration_hours,
        window_date_span_days,

        case
            when continuous_window_duration_hours is not null and continuous_window_duration_hours < 24 then '< 1 day'
            when continuous_window_duration_hours is not null and continuous_window_duration_hours < 168 then '1-7 days'
            when continuous_window_duration_hours is not null and continuous_window_duration_hours < 720 then '7-30 days'
            when continuous_window_duration_hours is not null and continuous_window_duration_hours < 4320 then '1-6 months'
            when continuous_window_duration_hours is not null and continuous_window_duration_hours < 8760 then '6-12 months'
            when continuous_window_duration_hours is not null and continuous_window_duration_hours < 17520 then '1-2 years'
            when continuous_window_duration_hours is not null then '2 years+'

            when is_recurring_window = true and window_date_span_days < 1 then '< 1 day'
            when is_recurring_window = true and window_date_span_days < 7 then '1-7 days'
            when is_recurring_window = true and window_date_span_days < 30 then '7-30 days'
            when is_recurring_window = true and window_date_span_days < 180 then '1-6 months'
            when is_recurring_window = true and window_date_span_days < 365 then '6-12 months'
            when is_recurring_window = true and window_date_span_days < 730 then '1-2 years'
            when is_recurring_window = true then '2 years+'

            else null
        end as window_duration_bucket,

        crosses_midnight,
        is_night_window,

        applies_monday,
        applies_tuesday,
        applies_wednesday,
        applies_thursday,
        applies_friday,
        applies_saturday,
        applies_sunday,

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

        route_section_group,
        route_section_text,
        route_direction_from,
        route_direction_to,
        title_section_from,
        title_section_to,

        is_future,
        closure_temporal_status,

        latitude,
        longitude,
        point,
        geometry_type,
        geometry_point_count,

        current_timestamp as transformed_at

    from durations

)

select *
from final
