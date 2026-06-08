{{ config(materialized='table') }}

with corridor as (

    select *
    from {{ ref('mart_corridor_intelligence_latest') }}

),

event_surface as (

    select *
    from {{ ref('mart_event_surface_latest') }}

),

windows as (

    select *
    from {{ ref('mart_disruption_windows_upcoming') }}

),

corridor_agg as (

    select
        count(*) as total_corridors,

        max(corridor_as_of_timestamp) as overview_as_of_timestamp,
        max(corridor_operational_date) as overview_operational_date,

        sum(total_latest_objects) as total_latest_objects,
        sum(total_risk_events) as total_risk_events,
        sum(total_support_assets) as total_support_assets,

        sum(roadwork_events) as total_roadwork_events,
        sum(warning_events) as total_warning_events,
        sum(closure_events) as total_closure_events,

        sum(lorry_parking_locations) as total_lorry_parking_locations,
        sum(charging_station_locations) as total_charging_station_locations,

        sum(total_lorry_parking_spaces) as total_lorry_parking_spaces,
        sum(total_charging_points) as total_charging_points,

        sum(critical_closure_events) as total_critical_closure_events,
        sum(high_closure_events) as total_high_closure_events,
        sum(mainline_full_closures) as total_mainline_full_closures,
        sum(both_direction_full_closures) as total_both_direction_full_closures,
        sum(entry_exit_access_closures) as total_entry_exit_access_closures,
        sum(connection_closures) as total_connection_closures,

        sum(critical_warning_events) as total_critical_warning_events,
        sum(high_warning_events) as total_high_warning_events,
        sum(warnings_with_delay) as total_warnings_with_delay,
        max(max_warning_delay_minutes) as max_warning_delay_minutes,

        sum(width_restricted_roadworks) as total_width_restricted_roadworks,
        sum(speed_restricted_roadworks) as total_speed_restricted_roadworks,
        sum(long_roadworks) as total_long_roadworks,
        sum(total_roadwork_affected_km) as total_roadwork_affected_km,
        max(max_roadwork_affected_km) as max_roadwork_affected_km,

        sum(total_upcoming_windows) as total_upcoming_windows,
        sum(parent_events_with_windows) as parent_events_with_windows,
        sum(closure_windows) as total_closure_windows,
        sum(roadwork_windows) as total_roadwork_windows,

        sum(night_windows) as total_night_windows,
        sum(cross_midnight_windows) as total_cross_midnight_windows,
        sum(recurring_windows) as total_recurring_windows,

        sum(next_24h_windows) as total_next_24h_windows,
        sum(next_72h_windows) as total_next_72h_windows,
        sum(next_7_day_windows) as total_next_7_day_windows,
        sum(next_14_day_windows) as total_next_14_day_windows,
        sum(next_30_day_windows) as total_next_30_day_windows,

        sum(active_or_in_window_count) as total_active_or_in_window_count,
        sum(future_beyond_30_day_windows) as total_future_beyond_30_day_windows,

        sum(critical_pressure_windows) as total_critical_pressure_windows,
        sum(high_pressure_windows) as total_high_pressure_windows,
        sum(medium_pressure_windows) as total_medium_pressure_windows,
        sum(low_pressure_windows) as total_low_pressure_windows,

        sum(operational_windows) as total_operational_windows,
        sum(long_term_project_windows) as total_long_term_project_windows,
        sum(operational_night_windows) as total_operational_night_windows,
        sum(operational_next_14_day_windows) as total_operational_next_14_day_windows,

        count(*) filter (
            where dispatcher_corridor_action = 'Tier 1 - immediate dispatcher review'
        ) as tier_1_corridors,

        count(*) filter (
            where dispatcher_corridor_action = 'Tier 2 - route buffer or detour planning'
        ) as tier_2_corridors,

        count(*) filter (
            where dispatcher_corridor_action = 'Tier 3 - monitor corridor'
        ) as tier_3_corridors,

        count(*) filter (
            where dispatcher_corridor_action = 'Tier 4 - normal monitoring'
        ) as tier_4_corridors,

        count(*) filter (
            where corridor_risk_support_profile = 'critical_risk_supported'
        ) as critical_risk_supported_corridors,

        count(*) filter (
            where corridor_risk_support_profile = 'high_risk_supported'
        ) as high_risk_supported_corridors,

        count(*) filter (
            where corridor_risk_support_profile = 'medium_risk_low_support'
        ) as medium_risk_low_support_corridors,

        count(*) filter (
            where support_profile = 'no_support_assets_detected'
        ) as no_support_corridors,

        count(*) filter (
            where support_profile = 'limited_support'
        ) as limited_support_corridors,

        count(*) filter (
            where risk_support_gap_score >= 40
        ) as high_gap_corridors,

        count(*) filter (
            where risk_support_gap_score > 0
        ) as any_gap_corridors,

        max(corridor_freight_risk_score) as max_corridor_freight_risk_score,
        round(avg(corridor_freight_risk_score), 2) as avg_corridor_freight_risk_score,

        max(risk_support_gap_score) as max_risk_support_gap_score,
        round(avg(risk_support_gap_score), 2) as avg_risk_support_gap_score,

        max(support_shield_score) as max_support_shield_score,
        round(avg(support_shield_score), 2) as avg_support_shield_score,

        max(schedule_pressure_score) as max_schedule_pressure_score,
        round(avg(schedule_pressure_score), 2) as avg_schedule_pressure_score,

        max(latest_event_risk_score) as max_latest_event_risk_score,
        round(avg(latest_event_risk_score), 2) as avg_latest_event_risk_score

    from corridor

),

event_agg as (

    select
        count(*) filter (
            where object_type = 'warning'
              and has_warning_route_geometry = true
        ) as warnings_with_route_geometry,

        count(*) filter (
            where object_type = 'warning'
              and warning_streamlit_path_lnglat is not null
        ) as warnings_with_streamlit_path,

        count(*) filter (
            where object_type = 'roadwork'
              and enhanced_freight_relevance_score > freight_relevance_score
        ) as roadworks_with_enhanced_freight_uplift,

        count(*) filter (
            where object_type = 'roadwork'
              and affected_length_km >= 50
        ) as roadworks_50km_plus,

        count(*) filter (
            where object_type = 'roadwork'
              and affected_length_km >= 25
        ) as roadworks_25km_plus,

        count(*) filter (
            where object_type = 'roadwork'
              and affected_length_km >= 10
        ) as roadworks_10km_plus

    from event_surface

),

window_agg as (

    select
        min(window_start_at) filter (
            where is_operational_window = true
              and days_until_window_start >= 0
              and days_until_window_start <= 30
              and window_temporal_status <> 'past_window'
        ) as earliest_window_start_at,

        max(window_end_at) filter (
            where is_operational_window = true
              and days_until_window_start >= 0
              and days_until_window_start <= 30
              and days_until_window_end <= 30
              and window_temporal_status <> 'past_window'
        ) as latest_window_end_at,

        min(window_start_at) filter (
            where is_operational_window = true
              and days_until_window_start >= 0
              and days_until_window_start <= 14
              and window_temporal_status <> 'past_window'
        ) as earliest_next_14_day_window_start_at,

        max(window_end_at) filter (
            where is_operational_window = true
              and days_until_window_start >= 0
              and days_until_window_start <= 14
              and days_until_window_end <= 14
              and window_temporal_status <> 'past_window'
        ) as latest_next_14_day_window_end_at,

        count(*) filter (
            where dispatcher_planning_action = 'Immediate route planning review'
        ) as immediate_route_planning_windows,

        count(*) filter (
            where dispatcher_planning_action = 'Plan detour or buffer time'
        ) as detour_or_buffer_windows,

        count(*) filter (
            where dispatcher_planning_action = 'Long-term corridor constraint review'
        ) as long_term_constraint_review_windows,

        count(*) filter (
            where dispatcher_planning_action = 'Long-term constraint monitoring'
        ) as long_term_constraint_monitoring_windows

    from windows

),

top_corridors as (

    select
        (array_agg(road_id order by corridor_freight_risk_score desc, road_id))[1] as top_risk_corridor,
        (array_agg(corridor_freight_risk_score order by corridor_freight_risk_score desc, road_id))[1] as top_risk_corridor_score,

        (array_agg(road_id order by risk_support_gap_score desc, corridor_freight_risk_score desc, road_id))[1] as top_gap_corridor,
        (array_agg(risk_support_gap_score order by risk_support_gap_score desc, corridor_freight_risk_score desc, road_id))[1] as top_gap_corridor_score,

        (array_agg(road_id order by total_risk_events desc, corridor_freight_risk_score desc, road_id))[1] as busiest_risk_corridor,
        (array_agg(total_risk_events order by total_risk_events desc, corridor_freight_risk_score desc, road_id))[1] as busiest_risk_corridor_events,

        (array_agg(road_id order by roadwork_events desc, corridor_freight_risk_score desc, road_id))[1] as top_roadwork_corridor,
        (array_agg(roadwork_events order by roadwork_events desc, corridor_freight_risk_score desc, road_id))[1] as top_roadwork_corridor_events,

        (array_agg(road_id order by closure_events desc, corridor_freight_risk_score desc, road_id))[1] as top_closure_corridor,
        (array_agg(closure_events order by closure_events desc, corridor_freight_risk_score desc, road_id))[1] as top_closure_corridor_events,

        (array_agg(road_id order by total_upcoming_windows desc, schedule_pressure_score desc, road_id))[1] as top_schedule_window_corridor,
        (array_agg(total_upcoming_windows order by total_upcoming_windows desc, schedule_pressure_score desc, road_id))[1] as top_schedule_window_corridor_windows,

        (array_agg(road_id order by night_windows desc, schedule_pressure_score desc, road_id))[1] as top_night_window_corridor,
        (array_agg(night_windows order by night_windows desc, schedule_pressure_score desc, road_id))[1] as top_night_window_corridor_windows

    from corridor

),

final as (

    select
        ca.overview_as_of_timestamp,
        ca.overview_operational_date,

        ca.total_corridors,
        ca.total_latest_objects,
        ca.total_risk_events,
        ca.total_support_assets,

        ca.total_roadwork_events,
        ca.total_warning_events,
        ca.total_closure_events,

        ca.total_lorry_parking_locations,
        ca.total_charging_station_locations,
        ca.total_lorry_parking_spaces,
        ca.total_charging_points,

        ca.total_critical_closure_events,
        ca.total_high_closure_events,
        ca.total_mainline_full_closures,
        ca.total_both_direction_full_closures,
        ca.total_entry_exit_access_closures,
        ca.total_connection_closures,

        ca.total_critical_warning_events,
        ca.total_high_warning_events,
        ca.total_warnings_with_delay,
        ca.max_warning_delay_minutes,

        ca.total_width_restricted_roadworks,
        ca.total_speed_restricted_roadworks,
        ca.total_long_roadworks,
        ca.total_roadwork_affected_km,
        ca.max_roadwork_affected_km,

        ca.total_upcoming_windows,
        ca.parent_events_with_windows,
        ca.total_closure_windows,
        ca.total_roadwork_windows,

        ca.total_night_windows,
        ca.total_cross_midnight_windows,
        ca.total_recurring_windows,

        ca.total_next_24h_windows,
        ca.total_next_72h_windows,
        ca.total_next_7_day_windows,
        ca.total_next_14_day_windows,
        ca.total_next_30_day_windows,
        ca.total_active_or_in_window_count,
        ca.total_future_beyond_30_day_windows,

        ca.total_critical_pressure_windows,
        ca.total_high_pressure_windows,
        ca.total_medium_pressure_windows,
        ca.total_low_pressure_windows,

        ca.total_operational_windows,
        ca.total_long_term_project_windows,
        ca.total_operational_night_windows,
        ca.total_operational_next_14_day_windows,

        ca.tier_1_corridors,
        ca.tier_2_corridors,
        ca.tier_3_corridors,
        ca.tier_4_corridors,

        ca.critical_risk_supported_corridors,
        ca.high_risk_supported_corridors,
        ca.medium_risk_low_support_corridors,
        ca.no_support_corridors,
        ca.limited_support_corridors,
        ca.high_gap_corridors,
        ca.any_gap_corridors,

        ca.max_corridor_freight_risk_score,
        ca.avg_corridor_freight_risk_score,
        ca.max_risk_support_gap_score,
        ca.avg_risk_support_gap_score,
        ca.max_support_shield_score,
        ca.avg_support_shield_score,
        ca.max_schedule_pressure_score,
        ca.avg_schedule_pressure_score,
        ca.max_latest_event_risk_score,
        ca.avg_latest_event_risk_score,

        ea.warnings_with_route_geometry,
        ea.warnings_with_streamlit_path,
        ea.roadworks_with_enhanced_freight_uplift,
        ea.roadworks_50km_plus,
        ea.roadworks_25km_plus,
        ea.roadworks_10km_plus,

        wa.earliest_window_start_at,
        wa.latest_window_end_at,
        wa.earliest_next_14_day_window_start_at,
        wa.latest_next_14_day_window_end_at,

        wa.immediate_route_planning_windows,
        wa.detour_or_buffer_windows,
        wa.long_term_constraint_review_windows,
        wa.long_term_constraint_monitoring_windows,

        tc.top_risk_corridor,
        tc.top_risk_corridor_score,
        tc.top_gap_corridor,
        tc.top_gap_corridor_score,
        tc.busiest_risk_corridor,
        tc.busiest_risk_corridor_events,
        tc.top_roadwork_corridor,
        tc.top_roadwork_corridor_events,
        tc.top_closure_corridor,
        tc.top_closure_corridor_events,
        tc.top_schedule_window_corridor,
        tc.top_schedule_window_corridor_windows,
        tc.top_night_window_corridor,
        tc.top_night_window_corridor_windows,

        concat_ws(
            ' | ',
            'Autobahn Freight Risk Overview',
            'Corridors: ' || ca.total_corridors::text,
            'Risk events: ' || ca.total_risk_events::text,
            'Roadworks: ' || ca.total_roadwork_events::text,
            'Closures: ' || ca.total_closure_events::text,
            'Warnings: ' || ca.total_warning_events::text,
            'Tier 1 corridors: ' || ca.tier_1_corridors::text,
            'Critical/high windows: ' || (ca.total_critical_pressure_windows + ca.total_high_pressure_windows)::text,
            'Night windows: ' || ca.total_night_windows::text,
            'Top risk corridor: ' || tc.top_risk_corridor,
            'Top gap corridor: ' || tc.top_gap_corridor
        ) as dashboard_overview_tooltip,

        current_timestamp as mart_loaded_at

    from corridor_agg ca
    cross join event_agg ea
    cross join window_agg wa
    cross join top_corridors tc

)

select *
from final
