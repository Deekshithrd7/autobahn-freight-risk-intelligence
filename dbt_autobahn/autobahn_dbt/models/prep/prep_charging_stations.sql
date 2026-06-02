{{ config(materialized='table') }}

with latest_daily_snapshot as (

    select
        snapshot_date,
        max(snapshot_id) as snapshot_id
    from {{ ref('stg_charging_stations') }}
    group by snapshot_date

),

source as (

    select
        c.*
    from {{ ref('stg_charging_stations') }} c
    inner join latest_daily_snapshot l
        on c.snapshot_date = l.snapshot_date
       and c.snapshot_id = l.snapshot_id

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
                    regexp_replace(
                        regexp_replace(coalesce(title, ''), '\s*\|\s*undefined\s*\|', ' | ', 'i'),
                        '\s*\|\s*undefined\s*$',
                        '',
                        'i'
                    ),
                    '\s{2,}',
                    ' ',
                    'g'
                )
            ),
            ''
        ) as charging_title_clean,

        nullif(trim(subtitle), '') as charging_station_type,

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

description_agg as (

    select
        snapshot_id,
        snapshot_date,
        road_id,
        identifier,

        max(
            case
                when description_line_number = 1 and description_line <> ''
                    then nullif(
                        trim(
                            regexp_replace(
                                regexp_replace(
                                    regexp_replace(description_line, '\s*\|\s*undefined\s*\|', ' | ', 'i'),
                                    '\s*\|\s*undefined\s*$',
                                    '',
                                    'i'
                                ),
                                '\s{2,}',
                                ' ',
                                'g'
                            )
                        ),
                        ''
                    )
            end
        ) as description_title_line_clean,

        max(
            case
                when description_line_number = 2 and description_line <> ''
                    then description_line
            end
        ) as address_or_location_text,

        max(
            case
                when description_line ~* '^[0-9]+\s+Ladepunkte'
                    then (regexp_match(description_line, '^([0-9]+)\s+Ladepunkte'))[1]::int
            end
        ) as explicit_charging_point_count,

        count(*) filter (
            where description_line ~* '^Ladepunkt\s+[0-9]+:'
        ) as numbered_charging_point_count,

        max(
            case
                when description_line ~* '^Ladesäulenbetreiber:'
                    then trim(regexp_replace(description_line, '^Ladesäulenbetreiber:\s*', '', 'i'))
            end
        ) as charging_operator,

        bool_or(description_line ~* 'Deutschlandnetz') as is_deutschlandnetz_site,

        bool_or(description_line ~* 'Überdachung') as has_roof_coverage,
        bool_or(description_line ~* 'Beleuchtung') as has_lighting,
        bool_or(description_line ~* 'Ad-Hoc-Laden') as has_ad_hoc_charging,
        bool_or(description_line ~* 'Barrierefrei') as has_barrier_free_access,

        bool_or(description_line ~* 'DC Kupplung Combo|CCS') as has_dc_combo_ccs,
        bool_or(description_line ~* 'DC CHAdeMO') as has_chademo,
        bool_or(description_line ~* 'AC Kupplung Typ 2') as has_ac_type2_coupler,
        bool_or(description_line ~* 'AC Steckdose Typ 2') as has_ac_type2_socket,
        bool_or(description_line ~* 'AC Schuko') as has_ac_schuko,

        bool_or(description_line ~* 'DC') as has_dc_connector,
        bool_or(description_line ~* 'AC') as has_ac_connector,

        string_agg(
            distinct case
                when description_line ~* 'DC Kupplung|DC CHAdeMO|AC Kupplung|AC Steckdose|AC Schuko|CCS'
                    then description_line
            end,
            ', '
            order by case
                when description_line ~* 'DC Kupplung|DC CHAdeMO|AC Kupplung|AC Steckdose|AC Schuko|CCS'
                    then description_line
            end
        ) as connector_descriptions,

        string_agg(
            distinct case
                when description_line ~* '[0-9]+\+?\s*kW'
                    then description_line
            end,
            ', '
            order by case
                when description_line ~* '[0-9]+\+?\s*kW'
                    then description_line
            end
        ) as power_descriptions,

        string_agg(
            distinct case
                when description_line ~* '^-\s*'
                    then regexp_replace(description_line, '^-\s*', '')
            end,
            ', '
            order by case
                when description_line ~* '^-\s*'
                    then regexp_replace(description_line, '^-\s*', '')
            end
        ) as equipment_feature_descriptions

    from description_lines
    group by
        snapshot_id,
        snapshot_date,
        road_id,
        identifier

),

power_values as (

    select
        snapshot_id,
        snapshot_date,
        road_id,
        identifier,

        (regexp_match(description_line, '([0-9]+)\+?\s*kW', 'i'))[1]::int as power_kw,

        case
            when description_line ~* '[0-9]+\+\s*kW|[0-9]+\+kW'
                then true
            else false
        end as is_plus_power_value

    from description_lines
    where description_line ~* '[0-9]+\+?\s*kW'

),

power_agg as (

    select
        snapshot_id,
        snapshot_date,
        road_id,
        identifier,

        count(*) as power_value_count,
        min(power_kw) as min_power_kw,
        max(power_kw) as max_power_kw,
        round(avg(power_kw), 2) as avg_power_kw,

        bool_or(is_plus_power_value) as has_plus_power_value,

        string_agg(
            distinct power_kw::text,
            ', '
            order by power_kw::text
        ) as distinct_power_kw_values

    from power_values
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
        ) as charging_station_row_id,

        b.id as raw_item_id,

        b.snapshot_id,
        b.snapshot_time,
        b.snapshot_date,

        b.road_id,
        b.endpoint,
        b.identifier,
        b.display_type,

        b.title,
        b.charging_title_clean,

        coalesce(
            nullif(d.description_title_line_clean, ''),
            b.charging_title_clean,
            b.identifier
        ) as charging_display_name,

        b.charging_station_type,

        case
            when lower(coalesce(b.charging_station_type, '')) like '%schnell%'
              or b.display_type = 'STRONG_ELECTRIC_CHARGING_STATION'
                then 'fast_charging'
            when lower(coalesce(b.charging_station_type, '')) like '%normal%'
                then 'normal_charging'
            else 'unknown_charging_type'
        end as charging_type_group,

        d.address_or_location_text,
        d.charging_operator,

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

        coalesce(
            d.explicit_charging_point_count,
            nullif(d.numbered_charging_point_count, 0),
            0
        ) as charging_point_count,

        d.explicit_charging_point_count,
        d.numbered_charging_point_count,

        coalesce(p.power_value_count, 0) as power_value_count,
        p.min_power_kw,
        p.max_power_kw,
        p.avg_power_kw,
        coalesce(p.has_plus_power_value, false) as has_plus_power_value,
        p.distinct_power_kw_values,

        case
            when p.max_power_kw is null then 'unknown_power'
            when p.max_power_kw >= 300 then 'ultra_fast_300kw_plus'
            when p.max_power_kw >= 150 then 'high_power_150kw_plus'
            when p.max_power_kw >= 50 then 'fast_50kw_plus'
            when p.max_power_kw >= 22 then 'medium_22kw_plus'
            when p.max_power_kw > 0 then 'low_power_under_22kw'
            else 'unknown_power'
        end as max_power_bucket,

        coalesce(d.has_dc_combo_ccs, false) as has_dc_combo_ccs,
        coalesce(d.has_chademo, false) as has_chademo,
        coalesce(d.has_ac_type2_coupler, false) as has_ac_type2_coupler,
        coalesce(d.has_ac_type2_socket, false) as has_ac_type2_socket,
        coalesce(d.has_ac_schuko, false) as has_ac_schuko,
        coalesce(d.has_dc_connector, false) as has_dc_connector,
        coalesce(d.has_ac_connector, false) as has_ac_connector,

        d.connector_descriptions,
        d.power_descriptions,

        coalesce(d.is_deutschlandnetz_site, false) as is_deutschlandnetz_site,
        coalesce(d.has_roof_coverage, false) as has_roof_coverage,
        coalesce(d.has_lighting, false) as has_lighting,
        coalesce(d.has_ad_hoc_charging, false) as has_ad_hoc_charging,
        coalesce(d.has_barrier_free_access, false) as has_barrier_free_access,
        d.equipment_feature_descriptions,

        b.raw_json -> 'lorryParkingFeatureIcons' as charging_feature_icons,

        b.description,
        b.impact,
        b.geometry,
        b.raw_json,
        b.inserted_at,

        current_timestamp as transformed_at

    from base b

    left join description_agg d
        on b.snapshot_id = d.snapshot_id
       and b.road_id = d.road_id
       and b.identifier = d.identifier

    left join power_agg p
        on b.snapshot_id = p.snapshot_id
       and b.road_id = p.road_id
       and b.identifier = p.identifier

)

select *
from final
