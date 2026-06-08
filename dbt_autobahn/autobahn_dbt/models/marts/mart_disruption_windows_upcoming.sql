
{{ config(materialized='table') }}

with latest_roadwork_snapshot as (

    select max(snapshot_id) as snapshot_id
    from {{ ref('prep_roadwork_schedule_windows') }}

),

latest_closure_snapshot as (

    select max(snapshot_id) as snapshot_id
    from {{ ref('prep_closure_schedule_windows') }}

),

roadwork_windows as (

    select
        md5(
            'roadwork_window|'
            || coalesce(roadwork_row_id::text, '')
            || '|'
            || coalesce(snapshot_id::text, '')
            || '|'
            || coalesce(window_number::text, '')
            || '|'
            || coalesce(source_line_number::text, '')
            || '|'
            || coalesce(schedule_line, '')
        ) as mart_disruption_window_id,

        'roadwork'::text as disruption_type,
        'roadwork_schedule_window'::text as source_model,

        roadwork_row_id::text as parent_event_id,
        roadwork_row_id::text as source_event_id,

        snapshot_id,
        snapshot_time::timestamptz as snapshot_time,
        snapshot_date as source_snapshot_date,

        road_id,
        identifier,
        display_type,

        roadwork_type::text as disruption_category,
        roadwork_type::text as roadwork_type,

        null::text as closure_scope,
        null::text as closure_type,
        null::text as closure_record_type,
        null::text as closure_severity_level,
        null::integer as closure_severity_score,
        null::text as closure_temporal_status,

        title,
        subtitle,

        window_number,
        source_line_number,
        schedule_line,
        schedule_line_pattern,
        frequency_type,
        window_datetime_interpretation,

        window_start_date,
        window_end_date,
        window_start_time,
        window_end_time,
        window_start_at,
        window_end_at,

        daily_window_duration_hours,
        continuous_window_duration_hours,
        window_date_span_days,

        is_recurring_window,
        is_continuous_window,
        weekday_pattern_text,

        case

            when window_start_at::date < window_end_at::date

             and is_night_window = true

                then true

            when window_start_time is not null

             and window_end_time is not null

             and window_start_time > window_end_time

                then true

            else false

        end as crosses_midnight,
        is_night_window,

        applies_monday,
        applies_tuesday,
        applies_wednesday,
        applies_thursday,
        applies_friday,
        applies_saturday,
        applies_sunday,

        has_window_start_at,
        has_window_end_at,
        has_invalid_window_order,
        has_schedule_line,

        route_section_text,
        null::text as route_section_group,
        null::text as route_direction_from,
        null::text as route_direction_to,

        latitude::numeric as latitude,
        longitude::numeric as longitude,
        point,

        geometry_type,
        geometry_point_count,

        length_km::numeric as affected_length_km,
        max_speed_kmh::numeric as speed_limit_kmh,
        max_width_m_clean::numeric as width_limit_m,

        null::boolean as source_is_future

    from {{ ref('prep_roadwork_schedule_windows') }}
    where snapshot_id = (select snapshot_id from latest_roadwork_snapshot)

),

closure_windows as (

    select
        md5(
            'closure_window|'
            || coalesce(closure_row_id::text, '')
            || '|'
            || coalesce(snapshot_id::text, '')
            || '|'
            || coalesce(window_number::text, '')
            || '|'
            || coalesce(source_line_number::text, '')
            || '|'
            || coalesce(schedule_line, '')
        ) as mart_disruption_window_id,

        'closure'::text as disruption_type,
        'closure_schedule_window'::text as source_model,

        closure_row_id::text as parent_event_id,
        closure_row_id::text as source_event_id,

        snapshot_id,
        snapshot_at::timestamptz as snapshot_time,
        snapshot_date as source_snapshot_date,

        road_id,
        identifier,
        display_type,

        closure_scope::text as disruption_category,
        null::text as roadwork_type,

        closure_scope::text as closure_scope,
        closure_type::text as closure_type,
        closure_record_type::text as closure_record_type,
        closure_severity_level::text as closure_severity_level,
        closure_severity_score::integer as closure_severity_score,
        closure_temporal_status::text as closure_temporal_status,

        title,
        subtitle,

        window_number,
        source_line_number,
        schedule_line,
        schedule_line_pattern,
        frequency_type,
        window_datetime_interpretation,

        window_start_date,
        window_end_date,
        window_start_time,
        window_end_time,
        window_start_at,
        window_end_at,

        daily_window_duration_hours,
        continuous_window_duration_hours,
        window_date_span_days,

        is_recurring_window,
        is_continuous_window,
        weekday_pattern_text,

        case

            when window_start_at::date < window_end_at::date

             and is_night_window = true

                then true

            when window_start_time is not null

             and window_end_time is not null

             and window_start_time > window_end_time

                then true

            else false

        end as crosses_midnight,
        is_night_window,

        applies_monday,
        applies_tuesday,
        applies_wednesday,
        applies_thursday,
        applies_friday,
        applies_saturday,
        applies_sunday,

        has_window_start_at,
        has_window_end_at,
        has_invalid_window_order,
        has_schedule_line,

        route_section_text,
        route_section_group,
        route_direction_from,
        route_direction_to,

        latitude::numeric as latitude,
        longitude::numeric as longitude,
        point,

        geometry_type,
        geometry_point_count,

        null::numeric as affected_length_km,
        null::numeric as speed_limit_kmh,
        null::numeric as width_limit_m,

        is_future as source_is_future

    from {{ ref('prep_closure_schedule_windows') }}
    where snapshot_id = (select snapshot_id from latest_closure_snapshot)

),

unioned as (

    select * from roadwork_windows
    union all
    select * from closure_windows

),

run_context as (

    select
        max(snapshot_time) as mart_as_of_timestamp,
        timezone('Europe/Berlin', max(snapshot_time))::date as mart_as_of_date
    from unioned

),

enriched as (

    select
        u.*,

        rc.mart_as_of_timestamp,
        rc.mart_as_of_date,

        timezone('Europe/Berlin', u.snapshot_time)::date as operational_snapshot_date,

        case
            when u.source_snapshot_date is not null
             and timezone('Europe/Berlin', u.snapshot_time)::date <> u.source_snapshot_date
                then true
            else false
        end as has_snapshot_date_mismatch,

        case
            when u.window_start_date is not null
                then u.window_start_date - rc.mart_as_of_date
            else null
        end as days_until_window_start,

        case
            when u.window_end_date is not null
                then u.window_end_date - rc.mart_as_of_date
            else null
        end as days_until_window_end,

        case
            when u.window_start_date is null then 'unknown_start_date'
            when u.window_end_date is not null
             and u.window_end_date < rc.mart_as_of_date then 'already_ended'
            when u.window_start_date <= rc.mart_as_of_date
             and coalesce(u.window_end_date, u.window_start_date) >= rc.mart_as_of_date then 'active_or_in_window'
            when u.window_start_date = rc.mart_as_of_date then 'starts_today'
            when u.window_start_date <= rc.mart_as_of_date + 1 then 'next_24h'
            when u.window_start_date <= rc.mart_as_of_date + 3 then 'next_72h'
            when u.window_start_date <= rc.mart_as_of_date + 7 then 'next_7_days'
            when u.window_start_date <= rc.mart_as_of_date + 14 then 'next_14_days'
            when u.window_start_date <= rc.mart_as_of_date + 30 then 'next_30_days'
            else 'future_beyond_30_days'
        end as planning_horizon_bucket,

        case
            when u.window_start_date is null then false
            when u.window_start_date <= rc.mart_as_of_date + 1
             and coalesce(u.window_end_date, u.window_start_date) >= rc.mart_as_of_date
                then true
            else false
        end as is_relevant_next_24h,

        case
            when u.window_start_date is null then false
            when u.window_start_date <= rc.mart_as_of_date + 3
             and coalesce(u.window_end_date, u.window_start_date) >= rc.mart_as_of_date
                then true
            else false
        end as is_relevant_next_72h,

        case
            when u.window_start_date is null then false
            when u.window_start_date <= rc.mart_as_of_date + 7
             and coalesce(u.window_end_date, u.window_start_date) >= rc.mart_as_of_date
                then true
            else false
        end as is_relevant_next_7_days,

        case
            when u.window_start_date is null then false
            when u.window_start_date <= rc.mart_as_of_date + 14
             and coalesce(u.window_end_date, u.window_start_date) >= rc.mart_as_of_date
                then true
            else false
        end as is_relevant_next_14_days,

        case
            when u.window_start_date is null then false
            when u.window_start_date <= rc.mart_as_of_date + 30
             and coalesce(u.window_end_date, u.window_start_date) >= rc.mart_as_of_date
                then true
            else false
        end as is_relevant_next_30_days,

        case
            when u.window_start_date is not null
             and u.window_start_date < rc.mart_as_of_date
             and coalesce(u.window_end_date, u.window_start_date) >= rc.mart_as_of_date
                then true
            else false
        end as started_before_as_of_but_still_relevant,

        case
            when u.source_is_future is not null then u.source_is_future
            when u.window_start_date is null then null
            when u.window_start_date > rc.mart_as_of_date then true
            else false
        end as is_future_window,

        case
            when u.window_end_date is not null
             and u.window_end_date < rc.mart_as_of_date
                then 'past_window'
            when u.window_start_date is not null
             and u.window_start_date > rc.mart_as_of_date
                then 'future_window'
            when u.window_start_date is not null
             and coalesce(u.window_end_date, u.window_start_date) >= rc.mart_as_of_date
                then 'current_or_active_window'
            else 'unknown_window_status'
        end as window_temporal_status

    from unioned u
    cross join run_context rc

),

scored as (

    select
        *,

        least(
            100::numeric,
            (
                case
                    when disruption_type = 'closure' and closure_scope = 'mainline_full_closure' then 85
                    when disruption_type = 'closure' and closure_scope = 'both_directions_full_closure' then 95
                    when disruption_type = 'closure' and closure_severity_level = 'critical' then 85
                    when disruption_type = 'closure' and closure_scope = 'mainline_closure' then 75
                    when disruption_type = 'closure' and closure_scope = 'connection_closure' then 65
                    when disruption_type = 'closure' and closure_scope = 'entry_exit_or_access_closure' then 60
                    when disruption_type = 'closure' then 45
                    when disruption_type = 'roadwork' and width_limit_m is not null and width_limit_m < 3.75 then 60
                    when disruption_type = 'roadwork' and speed_limit_kmh is not null and speed_limit_kmh <= 60 then 50
                    when disruption_type = 'roadwork' and affected_length_km is not null and affected_length_km >= 5 then 45
                    when disruption_type = 'roadwork' then 35
                    else 30
                end::numeric

                + case
                    when planning_horizon_bucket in ('active_or_in_window', 'starts_today', 'next_24h') then 20
                    when planning_horizon_bucket = 'next_72h' then 16
                    when planning_horizon_bucket = 'next_7_days' then 12
                    when planning_horizon_bucket = 'next_14_days' then 8
                    when planning_horizon_bucket = 'next_30_days' then 4
                    else 0
                  end::numeric

                + case when is_night_window = true then 10 else 0 end
                + case when crosses_midnight = true then 8 else 0 end
                + case when is_recurring_window = true then 6 else 0 end
            )
        ) as freight_window_pressure_score,

        case
            when is_night_window = true and crosses_midnight = true then 'overnight_cross_midnight'
            when is_night_window = true then 'night_window'
            when crosses_midnight = true then 'cross_midnight_window'
            else 'day_or_unspecified_window'
        end as freight_time_risk_type,

        case
            when is_recurring_window = true and weekday_pattern_text is not null then 'recurring_weekday_pattern'
            when is_recurring_window = true then 'recurring_pattern'
            when is_continuous_window = true then 'continuous_window'
            else 'single_or_explicit_window'
        end as schedule_behavior_type,

        (
            case when applies_monday = true then 1 else 0 end
          + case when applies_tuesday = true then 1 else 0 end
          + case when applies_wednesday = true then 1 else 0 end
          + case when applies_thursday = true then 1 else 0 end
          + case when applies_friday = true then 1 else 0 end
          + case when applies_saturday = true then 1 else 0 end
          + case when applies_sunday = true then 1 else 0 end
        ) as active_weekday_count,

        concat_ws(
            ', ',
            case when applies_monday = true then 'Mon' else null end,
            case when applies_tuesday = true then 'Tue' else null end,
            case when applies_wednesday = true then 'Wed' else null end,
            case when applies_thursday = true then 'Thu' else null end,
            case when applies_friday = true then 'Fri' else null end,
            case when applies_saturday = true then 'Sat' else null end,
            case when applies_sunday = true then 'Sun' else null end
        ) as active_weekday_short_list

    from enriched

),

final as (

    select
        *,

        case
            when freight_window_pressure_score >= 90 then 'critical_window_pressure'
            when freight_window_pressure_score >= 70 then 'high_window_pressure'
            when freight_window_pressure_score >= 50 then 'medium_window_pressure'
            else 'low_window_pressure'
        end as window_pressure_bucket,

        case
            when window_date_span_days is null then 'unknown_duration_class'
            when window_date_span_days <= 1 then 'short_operational_window'
            when window_date_span_days between 2 and 7 then 'multi_day_operational_window'
            when window_date_span_days between 8 and 30 then 'extended_operational_window'
            when window_date_span_days between 31 and 180 then 'long_planned_window'
            when window_date_span_days > 180 then 'long_term_project_phase'
            else 'unknown_duration_class'
        end as window_duration_class,

        case
            when window_date_span_days > 180 then true
            else false
        end as is_long_term_project_window,

        case
            when window_date_span_days is null then true
            when window_date_span_days <= 180 then true
            else false
        end as is_operational_window,

        case
            when window_date_span_days > 180
             and freight_window_pressure_score >= 90
                then 'Long-term corridor constraint review'

            when window_date_span_days > 180
             and freight_window_pressure_score >= 70
                then 'Long-term constraint monitoring'

            when freight_window_pressure_score >= 90
                then 'Immediate route planning review'

            when freight_window_pressure_score >= 70
                then 'Plan detour or buffer time'

            when freight_window_pressure_score >= 50
                then 'Monitor schedule impact'

            else 'Low priority planning item'
        end as dispatcher_planning_action,

        case
            when latitude is not null and longitude is not null
                then jsonb_build_array(longitude::numeric, latitude::numeric)
            else null::jsonb
        end as streamlit_point_lnglat,

        case
            when latitude between 47 and 56
             and longitude between 5 and 16
                then true
            else false
        end as is_valid_germany_point,

        concat_ws(
            ' | ',
            case when disruption_type = 'closure' then 'Closure window' else 'Roadwork window' end,
            road_id,
            nullif(title, ''),
            schedule_line_pattern,
            frequency_type,
            planning_horizon_bucket,
            freight_time_risk_type,
            case when window_start_at is not null then 'Start: ' || window_start_at::text else null end,
            case when window_end_at is not null then 'End: ' || window_end_at::text else null end,
            case when active_weekday_short_list <> '' then 'Days: ' || active_weekday_short_list else null end
        ) as window_tooltip_text,

        current_timestamp as mart_loaded_at

    from scored
    where has_schedule_line = true
      and has_invalid_window_order = false
      and planning_horizon_bucket <> 'already_ended'
      and window_temporal_status <> 'past_window'

)

select
    final.*,

    case
        when window_start_at::date < window_end_at::date then true
        else false
    end as spans_multiple_calendar_dates,

    case
        when window_start_at::date < window_end_at::date
         and is_night_window = true
            then true

        when window_start_time is not null
         and window_end_time is not null
         and window_start_time > window_end_time
            then true

        else false
    end as crosses_midnight_corrected,

    case
        when is_night_window = true
         and (
                (
                    window_start_at::date < window_end_at::date
                )
             or (
                    window_start_time is not null
                and window_end_time is not null
                and window_start_time > window_end_time
                )
             )
            then 'overnight_cross_midnight'

        when is_night_window = true
            then 'night_window'

        when (
                window_start_time is not null
            and window_end_time is not null
            and window_start_time > window_end_time
             )
            then 'cross_midnight_window'

        else 'day_or_unspecified_window'
    end as freight_time_risk_type_corrected

from final
