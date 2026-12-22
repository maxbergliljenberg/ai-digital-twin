CREATE SCHEMA IF NOT EXISTS staging;

CREATE OR REPLACE VIEW staging.simulation_runs AS

SELECT
    run_id,
    scenario_id,
    schema_version,
    exported_at_utc,
    event_count,
    config_hash,

    CAST(
        json_extract_string(
            config_json, '$.simulation.operating_days'
        ) AS INTEGER
    ) AS simulation_days,

    CAST(
        json_extract_string(
            config_json, '$.simulation.minutes_per_day'
        ) AS DOUBLE
    ) AS minutes_per_day,

    COALESCE(
        CAST(
            json_extract_string(
                config_json, '$.calendar.saturday_hours'
            ) AS DOUBLE
        ), 0
    ) AS saturday_overtime_hours,

    COALESCE(
        CAST(
            json_extract_string(
                config_json, '$.calendar.sunday_hours'
            ) AS DOUBLE
        ), 0
    ) AS sunday_overtime_hours

FROM raw.simulation_runs;


CREATE OR REPLACE VIEW staging.events AS

SELECT
    e.event_id,
    e.run_id,
    r.scenario_id,
    e.event_sequence,
    e.time_minutes,

    GREATEST(
        1,
        CAST(
            CEIL(e.time_minutes / r.minutes_per_day)
            AS INTEGER
        )
    ) AS simulation_day,

    e.event_type,
    e.quantity,

    json_extract_string(
        e.event_payload, '$.line_id'
    ) AS line_id,

    CAST(
        json_extract_string(
            e.event_payload, '$.is_final_line'
        ) AS BOOLEAN
    ) AS is_final_line,

    json_extract_string(
        e.event_payload, '$.forklift_id'
    ) AS forklift_id,

    json_extract_string(
        e.event_payload, '$.from_location'
    ) AS from_location,

    json_extract_string(
        e.event_payload, '$.to_location'
    ) AS to_location,

    CAST(
        json_extract_string(
            e.event_payload, '$.delivery_id'
        ) AS INTEGER
    ) AS delivery_id,

    CAST(
        json_extract_string(
            e.event_payload, '$.scheduled_quantity'
        ) AS DOUBLE
    ) AS scheduled_quantity,

    json_extract_string(
        e.event_payload, '$.order_id'
    ) AS order_id,

    CAST(
        json_extract_string(
            e.event_payload, '$.delivered_quantity'
        ) AS DOUBLE
    ) AS delivered_quantity,

    CAST(
        json_extract_string(
            e.event_payload, '$.unfulfilled_quantity'
        ) AS DOUBLE
    ) AS unfulfilled_quantity,

    CAST(
        json_extract_string(
            e.event_payload, '$.raw_material_remaining'
        ) AS DOUBLE
    ) AS raw_material_remaining,

    CAST(
        json_extract_string(
            e.event_payload, '$.input_inventory_level'
        ) AS DOUBLE
    ) AS input_inventory_level,

    CAST(
        json_extract_string(
            e.event_payload, '$.output_inventory_level'
        ) AS DOUBLE
    ) AS output_inventory_level,

    CAST(
        json_extract_string(
            e.event_payload, '$.finished_goods_level'
        ) AS DOUBLE
    ) AS finished_goods_level

FROM raw.events AS e

JOIN staging.simulation_runs AS r
    ON e.run_id = r.run_id;