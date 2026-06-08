{{ config(materialized='table') }}

with latest_roadworks_snapshot as (

    select max(snapshot_id) as snapshot_id
    from {{ ref('prep_roadworks') }}

),

latest_warnings_snapshot as (

    select max(snapshot_id) as snapshot_id
    from {{ ref('prep_warnings') }}

),

latest_closures_snapshot as (

    select max(snapshot_id) as snapshot_id
    from {{ ref('prep_closures') }}

),

latest_parking_snapshot as (

    select max(snapshot_id) as snapshot_id
    from {{ ref('prep_parking_lorry') }}

),

latest_charging_snapshot as (

    select max(snapshot_id) as snapshot_id
    from {{ ref('prep_charging_stations') }}

),

roadworks as (

    select
        md5('roadwork|' || coalesce(id::text, '') || '|' || coalesce(snapshot_id, '')) as mart_event_surface_id,

        id::text as source_row_id,
        snapshot_id,
        snapshot_date,
        snapshot_time,

        road_id,
        identifier,
        'roadwork'::text as object_type,
        'risk_event'::text as object_group,
        'roadworks'::text as source_model,

        title as display_name,
        subtitle as display_subtitle,

        roadwork_type as primary_category,
        event_time_pattern as secondary_category,

        case
            when is_future = true then 'future'
            when is_future = false then 'current_or_active'
            else 'unknown_status'
        end as status_bucket,

        case
            when is_blocked = true then 'high'
            when max_width_m_clean is not null and max_width_m_clean < 3.75 then 'high'
            when max_speed_kmh is not null and max_speed_kmh <= 60 then 'medium'
            when length_km is not null and length_km >= 5 then 'medium'
            else 'low'
        end as severity_bucket,

        case
            when is_blocked = true then 70
            when max_width_m_clean is not null and max_width_m_clean < 3.75 then 65
            when max_speed_kmh is not null and max_speed_kmh <= 60 then 50
            when length_km is not null and length_km >= 5 then 45
            when is_future = true then 25
            else 30
        end::numeric as freight_relevance_score,

        0::numeric as support_value_score,

        is_future,
        is_blocked,

        false::boolean as is_critical_closure,
        false::boolean as is_mainline_full_closure,
        false::boolean as is_entry_exit_access_closure,
        false::boolean as is_connection_closure,
        false::boolean as is_heavy_goods_restriction,

        has_schedule_window,
        has_multiple_schedule_windows,

        length_km::numeric as affected_length_km,
        max_speed_kmh::numeric as speed_limit_kmh,
        max_width_m_clean::numeric as width_limit_m,

        null::numeric as delay_minutes,
        null::numeric as lorry_parking_spaces,
        null::numeric as charging_point_count,
        null::numeric as max_power_kw,

        latitude::numeric as latitude,
        longitude::numeric as longitude,
        point,

        case
            when geometry_coordinates is not null then true
            else false
        end as has_geometry,

        geometry_type,
        geometry_point_count,
        geometry_coordinates,

        case
            when geometry_coordinates is not null and geometry_type = 'LineString'
                then geometry_coordinates
            else null::jsonb
        end as streamlit_path_lnglat,

        case
            when latitude is not null and longitude is not null
                then jsonb_build_array(longitude::numeric, latitude::numeric)
            else null::jsonb
        end as streamlit_point_lnglat,

        case
            when geometry_coordinates is not null and geometry_type = 'LineString' then 'path'
            when latitude is not null and longitude is not null then 'point'
            else 'unknown'
        end as map_layer_type,

        'Roadworks'::text as map_layer_label,

        case
            when is_blocked = true then 'red'
            when is_future = true then 'blue'
            else 'orange'
        end as map_color_hint,

        case
            when is_blocked = true then 3
            when max_width_m_clean is not null and max_width_m_clean < 3.75 then 2
            else 1
        end as map_priority,

        concat_ws(
            ' | ',
            'Roadwork',
            road_id,
            nullif(title, ''),
            case when is_future = true then 'Future' else 'Current/active' end,
            case when is_blocked = true then 'Blocked' else null end,
            case when length_km is not null then 'Length: ' || length_km::text || ' km' else null end,
            case when max_speed_kmh is not null then 'Speed: ' || max_speed_kmh::text || ' km/h' else null end,
            case when max_width_m_clean is not null then 'Width: ' || max_width_m_clean::text || ' m' else null end
        ) as tooltip_text,

        current_timestamp as mart_loaded_at

    from {{ ref('prep_roadworks') }}
    where snapshot_id = (select snapshot_id from latest_roadworks_snapshot)

),

warnings as (

    select
        md5('warning|' || coalesce(warning_row_id::text, '') || '|' || coalesce(snapshot_id, '')) as mart_event_surface_id,

        warning_row_id::text as source_row_id,
        snapshot_id,
        snapshot_date,
        snapshot_at as snapshot_time,

        road_id,
        identifier,
        'warning'::text as object_type,
        'risk_event'::text as object_group,
        'warnings'::text as source_model,

        title as display_name,
        subtitle as display_subtitle,

        warning_category as primary_category,
        warning_source as secondary_category,

        'current_or_active'::text as status_bucket,

        coalesce(severity_level, 'unknown') as severity_bucket,

        case
            when is_heavy_goods_restriction = true then 95
            when warning_category = 'full_closure' then 90
            when severity_level = 'critical' then 90
            when severity_level = 'high' then 75
            when severity_level = 'medium' then 55
            when warning_category = 'accident' then 70
            when warning_category like '%congestion%' then 60
            when delay_minutes is not null and delay_minutes >= 30 then 65
            when delay_minutes is not null and delay_minutes >= 10 then 50
            when warning_category in ('road_damage', 'traffic_management', 'lane_closure') then 45
            else 30
        end::numeric as freight_relevance_score,

        0::numeric as support_value_score,

        false::boolean as is_future,
        false::boolean as is_blocked,

        false::boolean as is_critical_closure,
        false::boolean as is_mainline_full_closure,
        false::boolean as is_entry_exit_access_closure,
        false::boolean as is_connection_closure,
        coalesce(is_heavy_goods_restriction, false) as has_heavy_goods_restriction,

        false::boolean as has_schedule_window,
        false::boolean as has_multiple_schedule_windows,

        null::numeric as affected_length_km,
        null::numeric as speed_limit_kmh,
        null::numeric as width_limit_m,

        delay_minutes::numeric as delay_minutes,
        null::numeric as lorry_parking_spaces,
        null::numeric as charging_point_count,
        null::numeric as max_power_kw,

        latitude::numeric as latitude,
        longitude::numeric as longitude,
        point,

        case
            when geometry_coordinates is not null then true
            else false
        end as has_geometry,

        geometry_type,
        geometry_point_count,
        geometry_coordinates,

        null::jsonb as streamlit_path_lnglat,

        case
            when latitude is not null and longitude is not null
                then jsonb_build_array(longitude::numeric, latitude::numeric)
            else null::jsonb
        end as streamlit_point_lnglat,

        case
            when latitude is not null and longitude is not null then 'point'
            else 'unknown'
        end as map_layer_type,

        'Warnings'::text as map_layer_label,

        case
            when is_heavy_goods_restriction = true then 'purple'
            when severity_level in ('critical', 'high') then 'red'
            when warning_category like '%congestion%' then 'orange'
            else 'yellow'
        end as map_color_hint,

        case
            when is_heavy_goods_restriction = true then 4
            when severity_level = 'critical' then 4
            when severity_level = 'high' then 3
            else 2
        end as map_priority,

        concat_ws(
            ' | ',
            'Warning',
            road_id,
            nullif(title, ''),
            warning_category,
            severity_level,
            case when delay_minutes is not null then 'Delay: ' || delay_minutes::text || ' min' else null end,
            case when is_heavy_goods_restriction = true then 'Truck restriction' else null end
        ) as tooltip_text,

        current_timestamp as mart_loaded_at

    from {{ ref('prep_warnings') }}
    where snapshot_id = (select snapshot_id from latest_warnings_snapshot)

),

closures as (

    select
        md5('closure|' || coalesce(closure_row_id::text, '') || '|' || coalesce(snapshot_id, '')) as mart_event_surface_id,

        closure_row_id::text as source_row_id,
        snapshot_id,
        snapshot_date,
        snapshot_at as snapshot_time,

        road_id,
        identifier,
        'closure'::text as object_type,
        'risk_event'::text as object_group,
        'closures'::text as source_model,

        title as display_name,
        subtitle as display_subtitle,

        closure_scope as primary_category,
        closure_type as secondary_category,

        coalesce(closure_temporal_status, case when is_future then 'future' else 'current_or_active' end) as status_bucket,

        coalesce(closure_severity_level, 'unknown') as severity_bucket,

        case
            when closure_scope = 'both_directions_full_closure' then 100
            when closure_scope = 'mainline_full_closure' then 95
            when closure_severity_level = 'critical' then 90
            when closure_scope = 'mainline_closure' then 80
            when closure_scope = 'connection_closure' then 70
            when closure_scope = 'entry_exit_or_access_closure' then 65
            when closure_severity_level = 'high' then 70
            when closure_severity_level = 'medium' then 45
            else 35
        end::numeric as freight_relevance_score,

        0::numeric as support_value_score,

        is_future,
        is_blocked,

        case when closure_severity_level = 'critical' then true else false end as is_critical_closure,
        case when closure_scope = 'mainline_full_closure' then true else false end as is_mainline_full_closure,
        case when closure_scope = 'entry_exit_or_access_closure' then true else false end as is_entry_exit_access_closure,
        case when closure_scope = 'connection_closure' then true else false end as is_connection_closure,
        false::boolean as is_heavy_goods_restriction,

        false::boolean as has_schedule_window,
        false::boolean as has_multiple_schedule_windows,

        null::numeric as affected_length_km,
        null::numeric as speed_limit_kmh,
        null::numeric as width_limit_m,

        null::numeric as delay_minutes,
        null::numeric as lorry_parking_spaces,
        null::numeric as charging_point_count,
        null::numeric as max_power_kw,

        latitude::numeric as latitude,
        longitude::numeric as longitude,
        point,

        case
            when geometry_coordinates is not null then true
            else false
        end as has_geometry,

        geometry_type,
        geometry_point_count,
        geometry_coordinates,

        case
            when geometry_coordinates is not null and geometry_type = 'LineString'
                then geometry_coordinates
            else null::jsonb
        end as streamlit_path_lnglat,

        case
            when latitude is not null and longitude is not null
                then jsonb_build_array(longitude::numeric, latitude::numeric)
            else null::jsonb
        end as streamlit_point_lnglat,

        case
            when geometry_coordinates is not null and geometry_type = 'LineString' then 'path'
            when latitude is not null and longitude is not null then 'point'
            else 'unknown'
        end as map_layer_type,

        'Closures'::text as map_layer_label,

        case
            when closure_severity_level = 'critical' then 'darkred'
            when closure_severity_level = 'high' then 'red'
            when is_future = true then 'blue'
            else 'orange'
        end as map_color_hint,

        case
            when closure_severity_level = 'critical' then 5
            when closure_scope in ('mainline_full_closure', 'both_directions_full_closure') then 5
            when closure_scope in ('entry_exit_or_access_closure', 'connection_closure') then 4
            else 3
        end as map_priority,

        concat_ws(
            ' | ',
            'Closure',
            road_id,
            nullif(title, ''),
            closure_scope,
            closure_severity_level,
            closure_temporal_status,
            case when is_both_directions_full_closure = true then 'Both directions full closure' else null end,
            case when is_roadwork_related = true then 'Roadwork related' else null end,
            case when is_accident_related = true then 'Accident related' else null end
        ) as tooltip_text,

        current_timestamp as mart_loaded_at

    from {{ ref('prep_closures') }}
    where snapshot_id = (select snapshot_id from latest_closures_snapshot)

),

parking as (

    select
        md5('lorry_parking|' || coalesce(parking_lorry_row_id::text, '') || '|' || coalesce(snapshot_id, '')) as mart_event_surface_id,

        parking_lorry_row_id::text as source_row_id,
        snapshot_id,
        snapshot_date,
        snapshot_time,

        road_id,
        identifier,
        'lorry_parking'::text as object_type,
        'support_infrastructure'::text as object_group,
        'parking_lorry'::text as source_model,

        parking_display_name as display_name,
        parking_name as display_subtitle,

        lorry_capacity_bucket as primary_category,
        'truck_parking'::text as secondary_category,

        'available_support'::text as status_bucket,

        case
            when lorry_parking_spaces >= 50 then 'strong_support'
            when lorry_parking_spaces >= 20 then 'medium_support'
            when lorry_parking_spaces > 0 then 'basic_support'
            else 'weak_or_unknown_support'
        end as severity_bucket,

        0::numeric as freight_relevance_score,

        least(
            100::numeric,
            (
                case
                    when lorry_parking_spaces >= 50 then 90
                    when lorry_parking_spaces >= 30 then 75
                    when lorry_parking_spaces >= 15 then 55
                    when lorry_parking_spaces > 0 then 35
                    else 10
                end::numeric
                + case when has_toilet = true then 5 else 0 end
                + case when has_shower = true then 8 else 0 end
                + case when has_fuel_station = true then 8 else 0 end
                + case when has_restaurant = true then 6 else 0 end
                + case when has_docstop = true then 8 else 0 end
            )
        ) as support_value_score,

        false::boolean as is_future,
        false::boolean as is_blocked,

        false::boolean as is_critical_closure,
        false::boolean as is_mainline_full_closure,
        false::boolean as is_entry_exit_access_closure,
        false::boolean as is_connection_closure,
        false::boolean as is_heavy_goods_restriction,

        false::boolean as has_schedule_window,
        false::boolean as has_multiple_schedule_windows,

        null::numeric as affected_length_km,
        null::numeric as speed_limit_kmh,
        null::numeric as width_limit_m,

        null::numeric as delay_minutes,
        lorry_parking_spaces::numeric as lorry_parking_spaces,
        null::numeric as charging_point_count,
        null::numeric as max_power_kw,

        latitude::numeric as latitude,
        longitude::numeric as longitude,
        null::text as point,

        case
            when geometry is not null then true
            else false
        end as has_geometry,

        'Point'::text as geometry_type,
        null::integer as geometry_point_count,
        geometry as geometry_coordinates,

        null::jsonb as streamlit_path_lnglat,

        case
            when latitude is not null and longitude is not null
                then jsonb_build_array(longitude::numeric, latitude::numeric)
            else null::jsonb
        end as streamlit_point_lnglat,

        'point'::text as map_layer_type,

        'Lorry Parking'::text as map_layer_label,

        case
            when lorry_parking_spaces >= 50 then 'green'
            when lorry_parking_spaces >= 20 then 'lightgreen'
            else 'gray'
        end as map_color_hint,

        case
            when lorry_parking_spaces >= 50 then 2
            else 1
        end as map_priority,

        concat_ws(
            ' | ',
            'Lorry parking',
            road_id,
            nullif(parking_display_name, ''),
            'LKW spaces: ' || coalesce(lorry_parking_spaces::text, 'unknown'),
            case when has_toilet = true then 'Toilet' else null end,
            case when has_shower = true then 'Shower' else null end,
            case when has_fuel_station = true then 'Fuel' else null end,
            case when has_restaurant = true then 'Restaurant' else null end,
            case when has_docstop = true then 'DocStop' else null end
        ) as tooltip_text,

        current_timestamp as mart_loaded_at

    from {{ ref('prep_parking_lorry') }}
    where snapshot_id = (select snapshot_id from latest_parking_snapshot)

),

charging as (

    select
        md5('charging_station|' || coalesce(charging_station_row_id::text, '') || '|' || coalesce(snapshot_id, '')) as mart_event_surface_id,

        charging_station_row_id::text as source_row_id,
        snapshot_id,
        snapshot_date,
        snapshot_time,

        road_id,
        identifier,
        'charging_station'::text as object_type,
        'support_infrastructure'::text as object_group,
        'charging_stations'::text as source_model,

        charging_display_name as display_name,
        charging_station_type as display_subtitle,

        max_power_bucket as primary_category,
        charging_type_group as secondary_category,

        'available_support'::text as status_bucket,

        case
            when max_power_kw >= 300 then 'strong_support'
            when max_power_kw >= 150 then 'medium_support'
            when max_power_kw >= 50 then 'basic_support'
            else 'weak_or_unknown_support'
        end as severity_bucket,

        0::numeric as freight_relevance_score,

        least(
            100::numeric,
            (
                case
                    when max_power_kw >= 300 then 85
                    when max_power_kw >= 150 then 70
                    when max_power_kw >= 50 then 50
                    when max_power_kw >= 22 then 30
                    else 10
                end::numeric
                + least(coalesce(charging_point_count, 0)::numeric * 3, 30)
                + case when has_dc_connector = true then 8 else 0 end
                + case when has_ad_hoc_charging = true then 5 else 0 end
                + case when has_barrier_free_access = true then 3 else 0 end
            )
        ) as support_value_score,

        is_future,
        is_blocked,

        false::boolean as is_critical_closure,
        false::boolean as is_mainline_full_closure,
        false::boolean as is_entry_exit_access_closure,
        false::boolean as is_connection_closure,
        false::boolean as is_heavy_goods_restriction,

        false::boolean as has_schedule_window,
        false::boolean as has_multiple_schedule_windows,

        null::numeric as affected_length_km,
        null::numeric as speed_limit_kmh,
        null::numeric as width_limit_m,

        null::numeric as delay_minutes,
        null::numeric as lorry_parking_spaces,
        charging_point_count::numeric as charging_point_count,
        max_power_kw::numeric as max_power_kw,

        latitude::numeric as latitude,
        longitude::numeric as longitude,
        point,

        case
            when geometry is not null then true
            else false
        end as has_geometry,

        'Point'::text as geometry_type,
        null::integer as geometry_point_count,
        geometry as geometry_coordinates,

        null::jsonb as streamlit_path_lnglat,

        case
            when latitude is not null and longitude is not null
                then jsonb_build_array(longitude::numeric, latitude::numeric)
            else null::jsonb
        end as streamlit_point_lnglat,

        'point'::text as map_layer_type,

        'Charging Stations'::text as map_layer_label,

        case
            when max_power_kw >= 300 then 'cyan'
            when max_power_kw >= 150 then 'blue'
            else 'lightblue'
        end as map_color_hint,

        case
            when max_power_kw >= 300 then 2
            else 1
        end as map_priority,

        concat_ws(
            ' | ',
            'Charging station',
            road_id,
            nullif(charging_display_name, ''),
            'Points: ' || coalesce(charging_point_count::text, 'unknown'),
            'Max power: ' || coalesce(max_power_kw::text, 'unknown') || ' kW',
            case when has_dc_connector = true then 'DC' else null end,
            case when has_ac_connector = true then 'AC' else null end,
            case when is_deutschlandnetz_site = true then 'Deutschlandnetz' else null end
        ) as tooltip_text,

        current_timestamp as mart_loaded_at

    from {{ ref('prep_charging_stations') }}
    where snapshot_id = (select snapshot_id from latest_charging_snapshot)

),

unioned as (

    select * from roadworks
    union all
    select * from warnings
    union all
    select * from closures
    union all
    select * from parking
    union all
    select * from charging

),

final as (

    select
        *,

        case
            when object_group = 'risk_event' and freight_relevance_score >= 90 then 'immediate_attention'
            when object_group = 'risk_event' and freight_relevance_score >= 70 then 'high_attention'
            when object_group = 'risk_event' and freight_relevance_score >= 45 then 'monitor_closely'
            when object_group = 'risk_event' then 'standard_monitoring'
            when object_group = 'support_infrastructure' and support_value_score >= 90 then 'strong_support_asset'
            when object_group = 'support_infrastructure' and support_value_score >= 60 then 'useful_support_asset'
            else 'basic_support_asset'
        end as dispatcher_action_bucket,

        case
            when object_group = 'risk_event'
                then 1000::numeric + coalesce(freight_relevance_score, 0)
            when object_group = 'support_infrastructure'
                then 100::numeric + coalesce(support_value_score, 0)
            else 0::numeric
        end as operational_priority_score,

        case
            when object_group = 'risk_event' and freight_relevance_score >= 90 then 'critical_decision_pressure'
            when object_group = 'risk_event' and freight_relevance_score >= 70 then 'high_decision_pressure'
            when object_group = 'risk_event' and freight_relevance_score >= 45 then 'medium_decision_pressure'
            when object_group = 'risk_event' then 'low_decision_pressure'
            when object_group = 'support_infrastructure' and support_value_score >= 90 then 'strong_support_shield'
            when object_group = 'support_infrastructure' and support_value_score >= 60 then 'useful_support_shield'
            else 'basic_support_shield'
        end as decision_score_bucket,

        timezone('Europe/Berlin', snapshot_time)::date as operational_snapshot_date,

        case
            when snapshot_date is not null
             and timezone('Europe/Berlin', snapshot_time)::date <> snapshot_date
                then true
            else false
        end as has_snapshot_date_mismatch,

        case
            when latitude between 47 and 56
             and longitude between 5 and 16
                then true
            else false
        end as is_valid_germany_point,

        case
            when object_type in ('roadwork', 'closure') and map_layer_type = 'path'
                then true
            else false
        end as is_route_segment_layer,

        case
            when object_type in ('warning', 'lorry_parking', 'charging_station')
             and latitude is not null
             and longitude is not null
                then true
            else false
        end as is_point_layer

    from unioned

)

select
    sql.*,

    case
        when object_type = 'warning'
         and geometry_type = 'LineString'
         and geometry_coordinates is not null
         and jsonb_typeof(geometry_coordinates) = 'array'
            then geometry_coordinates
        else null::jsonb
    end as warning_streamlit_path_lnglat,

    case
        when object_type = 'warning'
         and geometry_type = 'LineString'
         and geometry_coordinates is not null
         and jsonb_typeof(geometry_coordinates) = 'array'
            then true
        else false
    end as has_warning_route_geometry,

    case
        when object_type = 'lorry_parking'
            then concat_ws(
                ' | ',
                'Lorry parking support',
                road_id,
                nullif(display_name, ''),
                case when lorry_parking_spaces is not null then 'Spaces: ' || lorry_parking_spaces::text else null end,
                case when support_value_score is not null then 'Support score: ' || support_value_score::text else null end,
                nullif(decision_score_bucket, ''),
                nullif(dispatcher_action_bucket, '')
            )

        when object_type = 'charging_station'
            then concat_ws(
                ' | ',
                'Charging support',
                road_id,
                nullif(display_name, ''),
                case when charging_point_count is not null then 'Charging points: ' || charging_point_count::text else null end,
                case when max_power_kw is not null then 'Max power kW: ' || max_power_kw::text else null end,
                case when support_value_score is not null then 'Support score: ' || support_value_score::text else null end,
                nullif(decision_score_bucket, ''),
                nullif(dispatcher_action_bucket, '')
            )

        when object_group = 'risk_event'
            then concat_ws(
                ' | ',
                case
                    when object_type = 'roadwork' then 'Roadwork risk'
                    when object_type = 'closure' then 'Closure risk'
                    when object_type = 'warning' then 'Warning risk'
                    else 'Risk event'
                end,
                road_id,
                nullif(display_name, ''),
                nullif(primary_category, ''),
                nullif(severity_bucket, ''),
                case when freight_relevance_score is not null then 'Risk score: ' || freight_relevance_score::text else null end,
                nullif(decision_score_bucket, ''),
                nullif(dispatcher_action_bucket, ''),
                case when delay_minutes is not null then 'Delay: ' || delay_minutes::text || ' min' else null end,
                case when affected_length_km is not null then 'Length km: ' || affected_length_km::text else null end
            )

        else tooltip_text
    end as dashboard_tooltip_text,

    case
        when object_type = 'roadwork' and affected_length_km >= 50 then 60
        when object_type = 'roadwork' and affected_length_km >= 25 then 55
        when object_type = 'roadwork' and affected_length_km >= 10 then 50
        when object_type = 'roadwork' and width_limit_m < 3.75 then 65
        when object_type = 'roadwork' and speed_limit_kmh <= 60 then 50
        else freight_relevance_score
    end as freight_exposure_score,

    greatest(
        freight_relevance_score,
        case
            when object_type = 'roadwork' and affected_length_km >= 50 then 60
            when object_type = 'roadwork' and affected_length_km >= 25 then 55
            when object_type = 'roadwork' and affected_length_km >= 10 then 50
            when object_type = 'roadwork' and width_limit_m < 3.75 then 65
            when object_type = 'roadwork' and speed_limit_kmh <= 60 then 50
            else freight_relevance_score
        end
    ) as enhanced_freight_relevance_score,

    case
        when object_group = 'support_infrastructure'
            then decision_score_bucket

        when greatest(
            freight_relevance_score,
            case
                when object_type = 'roadwork' and affected_length_km >= 50 then 60
                when object_type = 'roadwork' and affected_length_km >= 25 then 55
                when object_type = 'roadwork' and affected_length_km >= 10 then 50
                when object_type = 'roadwork' and width_limit_m < 3.75 then 65
                when object_type = 'roadwork' and speed_limit_kmh <= 60 then 50
                else freight_relevance_score
            end
        ) >= 90 then 'critical_decision_pressure'

        when greatest(
            freight_relevance_score,
            case
                when object_type = 'roadwork' and affected_length_km >= 50 then 60
                when object_type = 'roadwork' and affected_length_km >= 25 then 55
                when object_type = 'roadwork' and affected_length_km >= 10 then 50
                when object_type = 'roadwork' and width_limit_m < 3.75 then 65
                when object_type = 'roadwork' and speed_limit_kmh <= 60 then 50
                else freight_relevance_score
            end
        ) >= 70 then 'high_decision_pressure'

        when greatest(
            freight_relevance_score,
            case
                when object_type = 'roadwork' and affected_length_km >= 50 then 60
                when object_type = 'roadwork' and affected_length_km >= 25 then 55
                when object_type = 'roadwork' and affected_length_km >= 10 then 50
                when object_type = 'roadwork' and width_limit_m < 3.75 then 65
                when object_type = 'roadwork' and speed_limit_kmh <= 60 then 50
                else freight_relevance_score
            end
        ) >= 45 then 'medium_decision_pressure'

        else 'low_decision_pressure'
    end as enhanced_decision_score_bucket

from final
SQL