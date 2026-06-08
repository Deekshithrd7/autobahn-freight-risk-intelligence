{{ config(materialized='table') }}

with event_surface as (

    select *
    from {{ ref('mart_event_surface_latest') }}

),

base as (

    select
        mart_event_surface_id as map_object_id,
        source_row_id,
        snapshot_id,
        snapshot_date,
        snapshot_time,
        operational_snapshot_date,

        road_id,
        identifier,
        object_group,
        object_type,
        source_model,

        display_name,
        display_subtitle,
        primary_category,
        secondary_category,
        status_bucket,
        severity_bucket,

        freight_relevance_score,
        enhanced_freight_relevance_score,
        support_value_score,
        operational_priority_score,
        decision_score_bucket,
        enhanced_decision_score_bucket,
        dispatcher_action_bucket,

        is_future,
        is_blocked,
        is_critical_closure,
        is_mainline_full_closure,
        is_entry_exit_access_closure,
        is_connection_closure,
        is_heavy_goods_restriction,

        affected_length_km,
        speed_limit_kmh,
        width_limit_m,
        delay_minutes,
        lorry_parking_spaces,
        charging_point_count,
        max_power_kw,

        latitude,
        longitude,
        point,

        has_geometry,
        geometry_type,
        geometry_point_count,
        geometry_coordinates,

        streamlit_path_lnglat,
        streamlit_point_lnglat,

        has_warning_route_geometry,
        warning_streamlit_path_lnglat,
        is_valid_germany_point,

        dashboard_tooltip_text,
        tooltip_text,

        case
            when object_type = 'closure'
                then 'closure_path'
            when object_type = 'roadwork'
                then 'roadwork_path'
            when object_type = 'warning' and has_warning_route_geometry = true
                then 'warning_path'
            when object_type = 'warning'
                then 'warning_point'
            when object_type = 'lorry_parking'
                then 'lorry_parking_point'
            when object_type = 'charging_station'
                then 'charging_station_point'
            else 'other_layer'
        end as dashboard_layer_type,

        case
            when object_type in ('closure', 'roadwork')
                then 'path'
            when object_type = 'warning' and has_warning_route_geometry = true
                then 'path'
            else 'point'
        end as map_geometry_mode,

        case
            when object_type = 'warning' and has_warning_route_geometry = true
                then warning_streamlit_path_lnglat
            when object_type in ('closure', 'roadwork')
                then streamlit_path_lnglat
            else streamlit_point_lnglat
        end as map_payload_lnglat,

        case
            when object_type = 'warning' and has_warning_route_geometry = true
                then geometry_point_count
            when object_type in ('closure', 'roadwork')
                then geometry_point_count
            else 1
        end as map_payload_point_count,

        case
            when object_type = 'closure' and enhanced_freight_relevance_score >= 90
                then 'darkred'
            when object_type = 'closure'
                then 'red'
            when object_type = 'warning' and enhanced_freight_relevance_score >= 75
                then 'red'
            when object_type = 'warning'
                then 'yellow'
            when object_type = 'roadwork' and affected_length_km >= 25
                then 'orange'
            when object_type = 'roadwork' and enhanced_freight_relevance_score >= 60
                then 'orange'
            when object_type = 'roadwork'
                then 'blue'
            when object_type = 'lorry_parking' and support_value_score >= 90
                then 'green'
            when object_type = 'lorry_parking'
                then 'lightgreen'
            when object_type = 'charging_station' and support_value_score >= 90
                then 'cyan'
            when object_type = 'charging_station'
                then 'lightblue'
            else 'gray'
        end as dashboard_map_color,

        case
            when object_type = 'closure' and enhanced_freight_relevance_score >= 90
                then 100
            when object_type = 'closure'
                then 90
            when object_type = 'warning' and enhanced_freight_relevance_score >= 75
                then 85
            when object_type = 'roadwork' and affected_length_km >= 50
                then 85
            when object_type = 'roadwork' and affected_length_km >= 25
                then 82
            when object_type = 'roadwork' and enhanced_freight_relevance_score >= 60
                then 80
            when object_type = 'warning'
                then 70
            when object_type = 'roadwork'
                then 60
            when object_type = 'lorry_parking'
                then 40
            when object_type = 'charging_station'
                then 35
            else 10
        end as dashboard_map_priority,

        case
            when object_type = 'closure'
                then true
            when object_type = 'warning' and enhanced_freight_relevance_score >= 55
                then true
            when object_type = 'roadwork' and enhanced_freight_relevance_score >= 60
                then true
            when object_type = 'roadwork' and affected_length_km >= 25
                then true
            else false
        end as is_default_visible,

        case
            when object_type in ('closure', 'roadwork', 'warning')
                then true
            else false
        end as is_risk_layer,

        case
            when object_type in ('lorry_parking', 'charging_station')
                then true
            else false
        end as is_support_layer,

        case
            when object_type = 'closure'
                then 'Closures'
            when object_type = 'roadwork'
                then 'Roadworks'
            when object_type = 'warning'
                then 'Warnings'
            when object_type = 'lorry_parking'
                then 'Lorry parking'
            when object_type = 'charging_station'
                then 'Charging stations'
            else 'Other'
        end as dashboard_layer_label

    from event_surface

),

final as (

    select
        *,

        case
            when map_payload_lnglat is not null
             and is_valid_germany_point = true
                then true
            else false
        end as is_map_ready,

        concat_ws(
            ' | ',
            dashboard_layer_label,
            road_id,
            display_name,
            primary_category,
            severity_bucket,
            case
                when object_group = 'risk_event'
                    then 'Risk score: ' || enhanced_freight_relevance_score::text
                else null
            end,
            case
                when object_type = 'roadwork' and affected_length_km is not null
                    then 'Length: ' || affected_length_km::text || ' km'
                else null
            end,
            case
                when object_type = 'roadwork' and speed_limit_kmh is not null
                    then 'Speed: ' || speed_limit_kmh::text || ' km/h'
                else null
            end,
            case
                when object_type = 'roadwork' and width_limit_m is not null
                    then 'Width: ' || width_limit_m::text || ' m'
                else null
            end,
            case
                when object_group = 'support_infrastructure'
                    then 'Support score: ' || support_value_score::text
                else null
            end,
            case
                when map_geometry_mode = 'path'
                    then 'Path points: ' || map_payload_point_count::text
                else 'Point layer'
            end
        ) as map_layer_summary,

        current_timestamp as mart_loaded_at

    from base
    where map_payload_lnglat is not null
      and is_valid_germany_point = true

)

select *
from final
