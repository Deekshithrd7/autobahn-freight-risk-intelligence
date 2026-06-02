{{ config(materialized='table') }}

with latest_daily_snapshot as (

    select
        snapshot_date,
        max(snapshot_id) as snapshot_id
    from {{ ref('stg_parking_lorry') }}
    group by snapshot_date

),

source as (

    select
        p.*
    from {{ ref('stg_parking_lorry') }} p
    inner join latest_daily_snapshot l
        on p.snapshot_date = l.snapshot_date
       and p.snapshot_id = l.snapshot_id

),

base as (

    select
        id,
        snapshot_id,
        snapshot_time,
        snapshot_date,

        road_id,
        endpoint,
        identifier,
        display_type,

        title,
        subtitle,

        description,

        latitude,
        longitude,
        point,

        is_blocked,
        future,
        start_timestamp_raw,

        impact,
        geometry,
        raw_json,
        inserted_at,

        case
            when latitude is not null and trim(latitude) <> ''
                then latitude::numeric
            else null
        end as latitude_num,

        case
            when longitude is not null and trim(longitude) <> ''
                then longitude::numeric
            else null
        end as longitude_num,

        nullif(
            trim(
                regexp_replace(
                    coalesce(title, ''),
                    '\s*\|\s*undefined\s*$',
                    '',
                    'i'
                )
            ),
            ''
        ) as parking_title_clean,

        nullif(trim(subtitle), '') as parking_name,

        case
            when lower(coalesce(is_blocked, 'false')) = 'true' then true
            else false
        end as is_blocked_bool,

        case
            when lower(coalesce(future, 'false')) = 'true' then true
            else false
        end as is_future_bool

    from source

),

description_lines as (

    select
        b.snapshot_id,
        b.snapshot_date,
        b.road_id,
        b.identifier,
        t.ordinality as description_line_number,
        trim(t.description_line) as description_line
    from base b
    cross join lateral jsonb_array_elements_text(
        case
            when jsonb_typeof(b.description) = 'array' then b.description
            else '[]'::jsonb
        end
    ) with ordinality as t(description_line, ordinality)

),

capacity as (

    select
        snapshot_id,
        snapshot_date,
        road_id,
        identifier,

        max(
            case
                when description_line ~* '^PKW Stellplätze:\s*[0-9]+'
                    then (regexp_match(description_line, '^PKW Stellplätze:\s*([0-9]+)'))[1]::int
                else null
            end
        ) as car_parking_spaces,

        max(
            case
                when description_line ~* '^LKW Stellplätze:\s*[0-9]+'
                    then (regexp_match(description_line, '^LKW Stellplätze:\s*([0-9]+)'))[1]::int
                else null
            end
        ) as lorry_parking_spaces

    from description_lines
    group by
        snapshot_id,
        snapshot_date,
        road_id,
        identifier

),

feature_rows as (

    select
        b.snapshot_id,
        b.snapshot_date,
        b.road_id,
        b.identifier,

        icon_obj as feature_json,
        lower(coalesce(icon_obj ->> 'description', '')) as feature_description,
        coalesce(icon_obj ->> 'style', '') as feature_style,

        case
            when lower(coalesce(icon_obj ->> 'style', '')) = 'not-available' then false
            else true
        end as is_feature_available

    from base b
    cross join lateral jsonb_array_elements(
        case
            when b.raw_json ? 'lorryParkingFeatureIcons'
             and jsonb_typeof(b.raw_json -> 'lorryParkingFeatureIcons') = 'array'
                then b.raw_json -> 'lorryParkingFeatureIcons'
            else '[]'::jsonb
        end
    ) as icon_obj

),

feature_flags as (

    select
        snapshot_id,
        snapshot_date,
        road_id,
        identifier,

        count(*) as feature_count_raw,
        count(*) filter (where is_feature_available = true) as feature_count_available,
        count(*) filter (where is_feature_available = false) as feature_count_not_available,

        bool_or(is_feature_available and feature_description like '%toilette%') as has_toilet,
        bool_or(is_feature_available and feature_description like '%dusche%') as has_shower,
        bool_or(is_feature_available and feature_description like '%wlan%') as has_wifi,
        bool_or(is_feature_available and feature_description like '%tankstelle%') as has_fuel_station,
        bool_or(is_feature_available and (feature_description like '%raststätte%' or feature_description like '%restaurant%')) as has_restaurant,
        bool_or(is_feature_available and (feature_description like '%kiosk%' or feature_description like '%geschäft%')) as has_kiosk_or_shop,
        bool_or(is_feature_available and feature_description like '%mautterminal%') as has_toll_terminal,
        bool_or(is_feature_available and feature_description like '%docstop%') as has_docstop,
        bool_or(is_feature_available and feature_description like '%ladestation%') as has_charging_station,
        bool_or(is_feature_available and feature_description like '%defibrillator%') as has_defibrillator,
        bool_or(is_feature_available and feature_description like '%picknick%') as has_picnic_facility,
        bool_or(is_feature_available and feature_description like '%mülleimer%') as has_trash_bin,
        bool_or(is_feature_available and feature_description like '%spielplatz%') as has_playground,
        bool_or(is_feature_available and feature_description like '%warenautomat%') as has_vending_machine,
        bool_or(is_feature_available and (feature_description like '%hotel%' or feature_description like '%motel%')) as has_hotel_or_motel,

        string_agg(
            distinct case when is_feature_available then feature_description end,
            ', '
            order by case when is_feature_available then feature_description end
        ) as available_feature_descriptions,

        string_agg(
            distinct case when not is_feature_available then feature_description end,
            ', '
            order by case when not is_feature_available then feature_description end
        ) as unavailable_feature_descriptions

    from feature_rows
    group by
        snapshot_id,
        snapshot_date,
        road_id,
        identifier

),

final as (

    select
        md5(
            coalesce(b.snapshot_id, '') || '|' ||
            coalesce(b.road_id, '') || '|' ||
            coalesce(b.identifier, '')
        ) as parking_lorry_row_id,

        b.id as raw_item_id,

        b.snapshot_id,
        b.snapshot_time,
        b.snapshot_date,

        b.road_id,
        b.endpoint,
        b.identifier,
        b.display_type,

        b.title,
        b.parking_title_clean,
        b.parking_name,

        coalesce(
            b.parking_name,
            b.parking_title_clean,
            b.identifier
        ) as parking_display_name,

        b.subtitle,

        b.latitude_num as latitude,
        b.longitude_num as longitude,
        b.point,

        case
            when b.latitude_num is not null and b.longitude_num is not null then true
            else false
        end as has_coordinates,

        case
            when b.latitude_num is null or b.longitude_num is null then true
            when b.latitude_num not between 47 and 56 then true
            when b.longitude_num not between 5 and 16 then true
            else false
        end as is_suspicious_germany_coordinate,

        b.is_blocked_bool as is_blocked,
        b.is_future_bool as is_future,
        b.start_timestamp_raw,

        c.car_parking_spaces,
        c.lorry_parking_spaces,

        coalesce(c.car_parking_spaces, 0)
        + coalesce(c.lorry_parking_spaces, 0) as total_parking_spaces,

        case
            when c.lorry_parking_spaces is not null and c.lorry_parking_spaces >= 100 then 'very_high_lorry_capacity'
            when c.lorry_parking_spaces is not null and c.lorry_parking_spaces >= 50 then 'high_lorry_capacity'
            when c.lorry_parking_spaces is not null and c.lorry_parking_spaces >= 20 then 'medium_lorry_capacity'
            when c.lorry_parking_spaces is not null and c.lorry_parking_spaces >= 1 then 'low_lorry_capacity'
            else 'unknown_lorry_capacity'
        end as lorry_capacity_bucket,

        coalesce(f.feature_count_raw, 0) as feature_count_raw,
        coalesce(f.feature_count_available, 0) as feature_count_available,
        coalesce(f.feature_count_not_available, 0) as feature_count_not_available,

        coalesce(f.has_toilet, false) as has_toilet,
        coalesce(f.has_shower, false) as has_shower,
        coalesce(f.has_wifi, false) as has_wifi,
        coalesce(f.has_fuel_station, false) as has_fuel_station,
        coalesce(f.has_restaurant, false) as has_restaurant,
        coalesce(f.has_kiosk_or_shop, false) as has_kiosk_or_shop,
        coalesce(f.has_toll_terminal, false) as has_toll_terminal,
        coalesce(f.has_docstop, false) as has_docstop,
        coalesce(f.has_charging_station, false) as has_charging_station,
        coalesce(f.has_defibrillator, false) as has_defibrillator,
        coalesce(f.has_picnic_facility, false) as has_picnic_facility,
        coalesce(f.has_trash_bin, false) as has_trash_bin,
        coalesce(f.has_playground, false) as has_playground,
        coalesce(f.has_vending_machine, false) as has_vending_machine,
        coalesce(f.has_hotel_or_motel, false) as has_hotel_or_motel,

        f.available_feature_descriptions,
        f.unavailable_feature_descriptions,

        b.raw_json -> 'lorryParkingFeatureIcons' as lorry_parking_feature_icons,

        b.description,
        b.impact,
        b.geometry,
        b.raw_json,
        b.inserted_at,

        current_timestamp as transformed_at

    from base b
    left join capacity c
        on b.snapshot_id = c.snapshot_id
       and b.road_id = c.road_id
       and b.identifier = c.identifier

    left join feature_flags f
        on b.snapshot_id = f.snapshot_id
       and b.road_id = f.road_id
       and b.identifier = f.identifier

)

select *
from final
