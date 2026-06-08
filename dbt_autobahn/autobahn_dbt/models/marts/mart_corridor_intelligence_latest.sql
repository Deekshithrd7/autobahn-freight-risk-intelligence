
{{ config(materialized='table') }}

with event_surface as (

    select *
    from {{ ref('mart_event_surface_latest') }}

),

window_surface as (

    select *
    from {{ ref('mart_disruption_windows_upcoming') }}

),

all_roads as (

    select distinct road_id
    from event_surface

    union

    select distinct road_id
    from window_surface

),

event_agg as (

    select
        road_id,

        max(snapshot_time) as latest_event_snapshot_time,
        max(operational_snapshot_date) as latest_event_operational_date,

        count(*) as total_latest_objects,

        count(*) filter (where object_group = 'risk_event') as total_risk_events,
        count(*) filter (where object_group = 'support_infrastructure') as total_support_assets,

        count(*) filter (where object_type = 'roadwork') as roadwork_events,
        count(*) filter (where object_type = 'warning') as warning_events,
        count(*) filter (where object_type = 'closure') as closure_events,

        count(*) filter (where object_type = 'lorry_parking') as lorry_parking_locations,
        count(*) filter (where object_type = 'charging_station') as charging_station_locations,

        count(*) filter (where object_type = 'closure' and severity_bucket = 'critical') as critical_closure_events,
        count(*) filter (where object_type = 'closure' and severity_bucket = 'high') as high_closure_events,
        count(*) filter (where object_type = 'closure' and primary_category = 'mainline_full_closure') as mainline_full_closures,
        count(*) filter (where object_type = 'closure' and primary_category = 'both_directions_full_closure') as both_direction_full_closures,
        count(*) filter (where object_type = 'closure' and primary_category = 'mainline_closure') as mainline_closures,
        count(*) filter (where object_type = 'closure' and primary_category = 'entry_exit_or_access_closure') as entry_exit_access_closures,
        count(*) filter (where object_type = 'closure' and primary_category = 'connection_closure') as connection_closures,

        count(*) filter (where object_type = 'warning' and severity_bucket = 'critical') as critical_warning_events,
        count(*) filter (where object_type = 'warning' and severity_bucket = 'high') as high_warning_events,
        count(*) filter (where object_type = 'warning' and is_heavy_goods_restriction = true) as heavy_goods_restriction_warnings,
        count(*) filter (where object_type = 'warning' and delay_minutes is not null) as warnings_with_delay,

        max(delay_minutes) filter (where object_type = 'warning') as max_warning_delay_minutes,
        avg(delay_minutes) filter (where object_type = 'warning' and delay_minutes is not null) as avg_warning_delay_minutes,

        count(*) filter (where object_type = 'roadwork' and severity_bucket = 'high') as high_roadwork_events,
        count(*) filter (where object_type = 'roadwork' and severity_bucket = 'medium') as medium_roadwork_events,
        count(*) filter (where object_type = 'roadwork' and width_limit_m is not null and width_limit_m < 3.75) as width_restricted_roadworks,
        count(*) filter (where object_type = 'roadwork' and speed_limit_kmh is not null and speed_limit_kmh <= 60) as speed_restricted_roadworks,
        count(*) filter (where object_type = 'roadwork' and affected_length_km is not null and affected_length_km >= 5) as long_roadworks,

        sum(coalesce(affected_length_km, 0)) filter (where object_type = 'roadwork') as total_roadwork_affected_km,
        max(affected_length_km) filter (where object_type = 'roadwork') as max_roadwork_affected_km,

        count(*) filter (where dispatcher_action_bucket = 'immediate_attention') as immediate_attention_events,
        count(*) filter (where dispatcher_action_bucket = 'high_attention') as high_attention_events,
        count(*) filter (where dispatcher_action_bucket = 'monitor_closely') as monitor_closely_events,

        max(coalesce(enhanced_freight_relevance_score, freight_relevance_score)) filter (where object_group = 'risk_event') as max_event_risk_score,
        avg(coalesce(enhanced_freight_relevance_score, freight_relevance_score)) filter (where object_group = 'risk_event') as avg_event_risk_score,

        max(operational_priority_score) as max_operational_priority_score,
        avg(operational_priority_score) as avg_operational_priority_score,

        sum(coalesce(lorry_parking_spaces, 0)) as total_lorry_parking_spaces,
        max(lorry_parking_spaces) as max_lorry_parking_spaces_at_location,

        sum(coalesce(charging_point_count, 0)) as total_charging_points,
        max(max_power_kw) as max_charging_power_kw,
        avg(max_power_kw) filter (where object_type = 'charging_station' and max_power_kw is not null) as avg_charging_power_kw,

        max(support_value_score) filter (where object_group = 'support_infrastructure') as max_support_asset_score,
        avg(support_value_score) filter (where object_group = 'support_infrastructure') as avg_support_asset_score,

        count(*) filter (
            where object_type = 'lorry_parking'
              and support_value_score >= 90
        ) as strong_lorry_parking_assets,

        count(*) filter (
            where object_type = 'charging_station'
              and support_value_score >= 90
        ) as strong_charging_assets,

        count(*) filter (
            where object_type = 'charging_station'
              and max_power_kw >= 300
        ) as ultra_fast_charging_locations,

        string_agg(distinct object_type, ', ' order by object_type) as available_object_types

    from event_surface
    group by road_id

),

window_agg as (

    select
        road_id,

        max(snapshot_time) as latest_window_snapshot_time,
        max(operational_snapshot_date) as latest_window_operational_date,

        count(*) as total_upcoming_windows,
        count(distinct parent_event_id) as parent_events_with_windows,

        count(*) filter (where disruption_type = 'closure') as closure_windows,
        count(*) filter (where disruption_type = 'roadwork') as roadwork_windows,

        count(*) filter (where is_night_window = true) as night_windows,
        count(*) filter (where crosses_midnight = true) as cross_midnight_windows,
        count(*) filter (where is_recurring_window = true) as recurring_windows,

        count(*) filter (where is_relevant_next_24h = true) as next_24h_windows,
        count(*) filter (where is_relevant_next_72h = true) as next_72h_windows,
        count(*) filter (where is_relevant_next_7_days = true) as next_7_day_windows,
        count(*) filter (where is_relevant_next_14_days = true) as next_14_day_windows,
        count(*) filter (where is_relevant_next_30_days = true) as next_30_day_windows,

        count(*) filter (where planning_horizon_bucket = 'active_or_in_window') as active_or_in_window_count,
        count(*) filter (where planning_horizon_bucket = 'future_beyond_30_days') as future_beyond_30_day_windows,

        count(*) filter (where window_pressure_bucket = 'critical_window_pressure') as critical_pressure_windows,
        count(*) filter (
            where window_pressure_bucket = 'critical_window_pressure'
              and disruption_type = 'closure'
        ) as closure_critical_pressure_windows,
        count(*) filter (
            where window_pressure_bucket = 'critical_window_pressure'
              and disruption_type = 'roadwork'
        ) as roadwork_critical_pressure_windows,

        count(*) filter (where window_pressure_bucket = 'high_window_pressure') as high_pressure_windows,
        count(*) filter (
            where window_pressure_bucket = 'high_window_pressure'
              and disruption_type = 'closure'
        ) as closure_high_pressure_windows,
        count(*) filter (
            where window_pressure_bucket = 'high_window_pressure'
              and disruption_type = 'roadwork'
        ) as roadwork_high_pressure_windows,

        count(*) filter (where window_pressure_bucket = 'medium_window_pressure') as medium_pressure_windows,
        count(*) filter (where window_pressure_bucket = 'low_window_pressure') as low_pressure_windows,

        count(*) filter (where is_operational_window = true) as operational_windows,
        count(*) filter (where is_long_term_project_window = true) as long_term_project_windows,

        count(*) filter (
            where is_operational_window = true
              and is_night_window = true
        ) as operational_night_windows,

        count(*) filter (
            where is_operational_window = true
              and is_relevant_next_14_days = true
        ) as operational_next_14_day_windows,

        max(freight_window_pressure_score) as max_window_pressure_score,
        avg(freight_window_pressure_score) as avg_window_pressure_score,

        max(freight_window_pressure_score) filter (where is_operational_window = true) as max_operational_window_pressure_score,
        avg(freight_window_pressure_score) filter (where is_operational_window = true) as avg_operational_window_pressure_score,

        min(window_start_at) as earliest_window_start_at,
        max(window_end_at) as latest_window_end_at,

        min(window_start_at) filter (where is_relevant_next_14_days = true) as earliest_next_14_day_window_start_at,
        max(window_end_at) filter (where is_relevant_next_14_days = true) as latest_next_14_day_window_end_at,

        string_agg(distinct planning_horizon_bucket, ', ' order by planning_horizon_bucket) as planning_horizon_mix,
        string_agg(distinct window_duration_class, ', ' order by window_duration_class) as duration_class_mix

    from window_surface
    group by road_id

),

combined as (

    select
        r.road_id,

        e.latest_event_snapshot_time,
        w.latest_window_snapshot_time,

        greatest(
            coalesce(e.latest_event_snapshot_time, timestamp '1900-01-01'),
            coalesce(w.latest_window_snapshot_time, timestamp '1900-01-01')
        ) as corridor_as_of_timestamp,

        greatest(
            coalesce(e.latest_event_operational_date, date '1900-01-01'),
            coalesce(w.latest_window_operational_date, date '1900-01-01')
        ) as corridor_operational_date,

        coalesce(e.total_latest_objects, 0) as total_latest_objects,
        coalesce(e.total_risk_events, 0) as total_risk_events,
        coalesce(e.total_support_assets, 0) as total_support_assets,

        coalesce(e.roadwork_events, 0) as roadwork_events,
        coalesce(e.warning_events, 0) as warning_events,
        coalesce(e.closure_events, 0) as closure_events,

        coalesce(e.lorry_parking_locations, 0) as lorry_parking_locations,
        coalesce(e.charging_station_locations, 0) as charging_station_locations,

        coalesce(e.critical_closure_events, 0) as critical_closure_events,
        coalesce(e.high_closure_events, 0) as high_closure_events,
        coalesce(e.mainline_full_closures, 0) as mainline_full_closures,
        coalesce(e.both_direction_full_closures, 0) as both_direction_full_closures,
        coalesce(e.mainline_closures, 0) as mainline_closures,
        coalesce(e.entry_exit_access_closures, 0) as entry_exit_access_closures,
        coalesce(e.connection_closures, 0) as connection_closures,

        coalesce(e.critical_warning_events, 0) as critical_warning_events,
        coalesce(e.high_warning_events, 0) as high_warning_events,
        coalesce(e.heavy_goods_restriction_warnings, 0) as heavy_goods_restriction_warnings,
        coalesce(e.warnings_with_delay, 0) as warnings_with_delay,

        e.max_warning_delay_minutes,
        e.avg_warning_delay_minutes,

        coalesce(e.high_roadwork_events, 0) as high_roadwork_events,
        coalesce(e.medium_roadwork_events, 0) as medium_roadwork_events,
        coalesce(e.width_restricted_roadworks, 0) as width_restricted_roadworks,
        coalesce(e.speed_restricted_roadworks, 0) as speed_restricted_roadworks,
        coalesce(e.long_roadworks, 0) as long_roadworks,

        coalesce(e.total_roadwork_affected_km, 0) as total_roadwork_affected_km,
        e.max_roadwork_affected_km,

        coalesce(e.immediate_attention_events, 0) as immediate_attention_events,
        coalesce(e.high_attention_events, 0) as high_attention_events,
        coalesce(e.monitor_closely_events, 0) as monitor_closely_events,

        e.max_event_risk_score,
        e.avg_event_risk_score,

        e.max_operational_priority_score,
        e.avg_operational_priority_score,

        coalesce(e.total_lorry_parking_spaces, 0) as total_lorry_parking_spaces,
        e.max_lorry_parking_spaces_at_location,

        coalesce(e.total_charging_points, 0) as total_charging_points,
        e.max_charging_power_kw,
        e.avg_charging_power_kw,

        e.max_support_asset_score,
        e.avg_support_asset_score,

        coalesce(e.strong_lorry_parking_assets, 0) as strong_lorry_parking_assets,
        coalesce(e.strong_charging_assets, 0) as strong_charging_assets,
        coalesce(e.ultra_fast_charging_locations, 0) as ultra_fast_charging_locations,

        e.available_object_types,

        coalesce(w.total_upcoming_windows, 0) as total_upcoming_windows,
        coalesce(w.parent_events_with_windows, 0) as parent_events_with_windows,

        coalesce(w.closure_windows, 0) as closure_windows,
        coalesce(w.roadwork_windows, 0) as roadwork_windows,

        coalesce(w.night_windows, 0) as night_windows,
        coalesce(w.cross_midnight_windows, 0) as cross_midnight_windows,
        coalesce(w.recurring_windows, 0) as recurring_windows,

        coalesce(w.next_24h_windows, 0) as next_24h_windows,
        coalesce(w.next_72h_windows, 0) as next_72h_windows,
        coalesce(w.next_7_day_windows, 0) as next_7_day_windows,
        coalesce(w.next_14_day_windows, 0) as next_14_day_windows,
        coalesce(w.next_30_day_windows, 0) as next_30_day_windows,

        coalesce(w.active_or_in_window_count, 0) as active_or_in_window_count,
        coalesce(w.future_beyond_30_day_windows, 0) as future_beyond_30_day_windows,

        coalesce(w.critical_pressure_windows, 0) as critical_pressure_windows,
        coalesce(w.closure_critical_pressure_windows, 0) as closure_critical_pressure_windows,
        coalesce(w.roadwork_critical_pressure_windows, 0) as roadwork_critical_pressure_windows,

        coalesce(w.high_pressure_windows, 0) as high_pressure_windows,
        coalesce(w.closure_high_pressure_windows, 0) as closure_high_pressure_windows,
        coalesce(w.roadwork_high_pressure_windows, 0) as roadwork_high_pressure_windows,

        coalesce(w.medium_pressure_windows, 0) as medium_pressure_windows,
        coalesce(w.low_pressure_windows, 0) as low_pressure_windows,

        coalesce(w.operational_windows, 0) as operational_windows,
        coalesce(w.long_term_project_windows, 0) as long_term_project_windows,
        coalesce(w.operational_night_windows, 0) as operational_night_windows,
        coalesce(w.operational_next_14_day_windows, 0) as operational_next_14_day_windows,

        w.max_window_pressure_score,
        w.avg_window_pressure_score,
        w.max_operational_window_pressure_score,
        w.avg_operational_window_pressure_score,

        w.earliest_window_start_at,
        w.latest_window_end_at,
        w.earliest_next_14_day_window_start_at,
        w.latest_next_14_day_window_end_at,

        w.planning_horizon_mix,
        w.duration_class_mix

    from all_roads r
    left join event_agg e
        on r.road_id = e.road_id
    left join window_agg w
        on r.road_id = w.road_id

),

scored as (

    select
        *,

        least(
            100::numeric,
            (
                least(total_risk_events::numeric * 1.2, 20)
              + least(closure_events::numeric * 2.0, 18)
              + least(critical_closure_events::numeric * 8.0, 20)
              + least(mainline_full_closures::numeric * 7.0, 18)
              + least(immediate_attention_events::numeric * 8.0, 18)
              + least(high_attention_events::numeric * 3.0, 15)
              + least(coalesce(max_event_risk_score, 0)::numeric * 0.20, 20)
            )
        ) as latest_event_risk_score,

        least(
            100::numeric,
            (
                least(total_upcoming_windows::numeric * 0.35, 20)
              + least(operational_next_14_day_windows::numeric * 0.50, 22)
              + least(night_windows::numeric * 0.45, 18)
              + least(cross_midnight_windows::numeric * 0.75, 15)
              + least(critical_pressure_windows::numeric * 3.5, 18)
              + least(coalesce(max_operational_window_pressure_score, max_window_pressure_score, 0)::numeric * 0.20, 20)
            )
        ) as schedule_pressure_score,

        least(
            100::numeric,
            (
                least(total_lorry_parking_spaces::numeric / 8.0, 35)
              + least(lorry_parking_locations::numeric * 1.0, 18)
              + least(strong_lorry_parking_assets::numeric * 4.0, 20)
              + least(total_charging_points::numeric * 0.80, 15)
              + least(ultra_fast_charging_locations::numeric * 3.0, 12)
              + least(coalesce(max_support_asset_score, 0)::numeric * 0.20, 20)
            )
        ) as support_shield_score,

        least(
            100::numeric,
            (
                least(total_lorry_parking_spaces::numeric / 7.0, 45)
              + least(strong_lorry_parking_assets::numeric * 5.0, 25)
              + least(lorry_parking_locations::numeric * 0.8, 15)
              + least(coalesce(max_lorry_parking_spaces_at_location, 0)::numeric * 0.12, 15)
            )
        ) as lorry_parking_shield_score,

        least(
            100::numeric,
            (
                least(total_charging_points::numeric * 1.2, 35)
              + least(charging_station_locations::numeric * 2.0, 20)
              + least(ultra_fast_charging_locations::numeric * 6.0, 25)
              + least(coalesce(max_charging_power_kw, 0)::numeric / 10.0, 20)
            )
        ) as charging_readiness_score

    from combined

),

final as (

    select
        *,

        least(
            100::numeric,
            (
                latest_event_risk_score * 0.55
              + schedule_pressure_score * 0.45
            )
        ) as corridor_freight_risk_score,

        greatest(
            0::numeric,
            (
                (latest_event_risk_score * 0.55 + schedule_pressure_score * 0.45)
                - support_shield_score
            )
        ) as risk_support_gap_score,

        least(
            100::numeric,
            greatest(
                0::numeric,
                support_shield_score
                - ((latest_event_risk_score * 0.55 + schedule_pressure_score * 0.45) * 0.65)
            )
        ) as support_surplus_score,

        case
            when (latest_event_risk_score * 0.55 + schedule_pressure_score * 0.45) >= 80
             and support_shield_score < 50
                then 'critical_risk_low_support'
            when (latest_event_risk_score * 0.55 + schedule_pressure_score * 0.45) >= 80
                then 'critical_risk_supported'
            when (latest_event_risk_score * 0.55 + schedule_pressure_score * 0.45) >= 65
             and support_shield_score < 45
                then 'high_risk_low_support'
            when (latest_event_risk_score * 0.55 + schedule_pressure_score * 0.45) >= 65
                then 'high_risk_supported'
            when (latest_event_risk_score * 0.55 + schedule_pressure_score * 0.45) >= 45
             and support_shield_score < 35
                then 'medium_risk_low_support'
            when (latest_event_risk_score * 0.55 + schedule_pressure_score * 0.45) >= 45
                then 'medium_risk_supported'
            when support_shield_score >= 70
                then 'low_risk_strong_support'
            else 'low_risk_basic_support'
        end as corridor_risk_support_profile,

        case
            when critical_closure_events > 0
              or mainline_full_closures > 0
              or both_direction_full_closures > 0
              or closure_critical_pressure_windows > 0
                then 'closure_criticality'

            when roadwork_critical_pressure_windows > 0
              or high_roadwork_events > 0
              or width_restricted_roadworks > 0
                then 'roadwork_pressure'

            when immediate_attention_events > 0
              or high_attention_events > 0
                then 'active_event_pressure'

            when night_windows > 0
              or cross_midnight_windows > 0
                then 'night_schedule_pressure'

            when total_support_assets = 0
              and total_risk_events > 0
                then 'same_corridor_support_gap'

            when roadwork_events >= closure_events
              and roadwork_events > 0
                then 'roadwork_density'

            else 'mixed_or_low_pressure'
        end as dominant_risk_driver,

        case
            when total_support_assets = 0 then 'no_support_assets_detected'
            when total_lorry_parking_spaces = 0 and total_charging_points = 0 then 'support_locations_without_capacity_signal'
            when total_lorry_parking_spaces >= 300 and total_charging_points >= 40 then 'strong_parking_and_charging_support'
            when total_lorry_parking_spaces >= 200 then 'strong_lorry_parking_support'
            when total_charging_points >= 30 then 'strong_charging_support'
            when total_lorry_parking_spaces >= 80 or total_charging_points >= 12 then 'moderate_support'
            else 'limited_support'
        end as support_profile,

        case
            when (latest_event_risk_score * 0.55 + schedule_pressure_score * 0.45) >= 80
              or critical_closure_events > 0
              or mainline_full_closures > 0
              or both_direction_full_closures > 0
              or (
                    (latest_event_risk_score * 0.55 + schedule_pressure_score * 0.45) >= 65
                and greatest(
                        0::numeric,
                        (
                            (latest_event_risk_score * 0.55 + schedule_pressure_score * 0.45)
                            - support_shield_score
                        )
                    ) >= 45
                 )
                then 'Tier 1 - immediate dispatcher review'

            when (latest_event_risk_score * 0.55 + schedule_pressure_score * 0.45) >= 65
              or (
                    (latest_event_risk_score * 0.55 + schedule_pressure_score * 0.45) >= 45
                and greatest(
                        0::numeric,
                        (
                            (latest_event_risk_score * 0.55 + schedule_pressure_score * 0.45)
                            - support_shield_score
                        )
                    ) >= 35
                 )
              or immediate_attention_events > 0
              or high_attention_events >= 5
              or closure_critical_pressure_windows >= 5
              or roadwork_critical_pressure_windows >= 10
                then 'Tier 2 - route buffer or detour planning'

            when (latest_event_risk_score * 0.55 + schedule_pressure_score * 0.45) >= 45
              or night_windows >= 10
              or total_upcoming_windows >= 25
                then 'Tier 3 - monitor corridor'

            else 'Tier 4 - normal monitoring'
        end as dispatcher_corridor_action,

        case
            when (latest_event_risk_score * 0.55 + schedule_pressure_score * 0.45) >= 80
                then 'risk_score_80_plus'

            when critical_closure_events > 0
                then 'active_critical_closure_event'

            when mainline_full_closures > 0
                then 'mainline_full_closure'

            when both_direction_full_closures > 0
                then 'both_direction_full_closure'

            when (latest_event_risk_score * 0.55 + schedule_pressure_score * 0.45) >= 65
             and greatest(
                    0::numeric,
                    (
                        (latest_event_risk_score * 0.55 + schedule_pressure_score * 0.45)
                        - support_shield_score
                    )
                 ) >= 45
                then 'high_risk_with_major_support_gap'

            when (latest_event_risk_score * 0.55 + schedule_pressure_score * 0.45) >= 65
                then 'risk_score_65_plus'

            when (latest_event_risk_score * 0.55 + schedule_pressure_score * 0.45) >= 45
             and greatest(
                    0::numeric,
                    (
                        (latest_event_risk_score * 0.55 + schedule_pressure_score * 0.45)
                        - support_shield_score
                    )
                 ) >= 35
                then 'medium_risk_with_support_gap'

            when immediate_attention_events > 0
                then 'immediate_attention_event_present'

            when high_attention_events >= 5
                then 'many_high_attention_events'

            when closure_critical_pressure_windows >= 5
                then 'many_critical_closure_windows'

            when roadwork_critical_pressure_windows >= 10
                then 'many_critical_roadwork_windows'

            when (latest_event_risk_score * 0.55 + schedule_pressure_score * 0.45) >= 45
                then 'risk_score_45_plus'

            when night_windows >= 10
                then 'many_night_windows'

            when total_upcoming_windows >= 25
                then 'many_upcoming_windows'

            else 'normal_monitoring'
        end as dispatcher_action_reason,

        dense_rank() over (
            order by
                least(
                    100::numeric,
                    (
                        latest_event_risk_score * 0.55
                      + schedule_pressure_score * 0.45
                    )
                ) desc,
                greatest(
                    0::numeric,
                    (
                        (latest_event_risk_score * 0.55 + schedule_pressure_score * 0.45)
                        - support_shield_score
                    )
                ) desc,
                total_risk_events desc
        ) as corridor_risk_rank,

        dense_rank() over (
            order by
                greatest(
                    0::numeric,
                    (
                        (latest_event_risk_score * 0.55 + schedule_pressure_score * 0.45)
                        - support_shield_score
                    )
                ) desc,
                least(
                    100::numeric,
                    (
                        latest_event_risk_score * 0.55
                      + schedule_pressure_score * 0.45
                    )
                ) desc
        ) as risk_support_gap_rank,

        concat_ws(
            ' | ',
            road_id,
            'Risk score: ' || round(
                least(
                    100::numeric,
                    (
                        latest_event_risk_score * 0.55
                      + schedule_pressure_score * 0.45
                    )
                ), 1
            )::text,
            'Support shield: ' || round(support_shield_score, 1)::text,
            'Risk events: ' || total_risk_events::text,
            'Upcoming windows: ' || total_upcoming_windows::text,
            'Night windows: ' || night_windows::text,
            'LKW spaces: ' || total_lorry_parking_spaces::text,
            'Charging points: ' || total_charging_points::text
        ) as corridor_summary_tooltip,

        current_timestamp as mart_loaded_at

    from scored

)

select *
from final
