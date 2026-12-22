CREATE SCHEMA IF NOT EXISTS factory_staging;


CREATE OR REPLACE VIEW factory_staging.runs AS

SELECT
    run_id,
    scenario_id,
    created_at_utc,
    duration_minutes,
    event_count,
    config_hash,

    CAST(
        json_extract_string(
            config_json,
            '$.simulation.operating_days'
        ) AS INTEGER
    ) AS operating_days,

    CAST(
        json_extract_string(
            config_json,
            '$.simulation.minutes_per_day'
        ) AS INTEGER
    ) AS minutes_per_day

FROM factory_raw.runs;



CREATE OR REPLACE VIEW factory_staging.events AS

SELECT
    e.run_id,
    e.event_index,
    e.event_type,
    e.time_minutes,

    CASE
        WHEN r.minutes_per_day > 0

        THEN GREATEST(
            1,
            CAST(
                CEIL(
                    e.time_minutes / r.minutes_per_day
                ) AS INTEGER
            )
        )

        ELSE NULL

    END AS simulation_day,

    CASE

        WHEN e.event_type IN (
            'production_completed',
            'material_shortage',
            'output_blocked',
            'production_resumed'
        ) THEN 'production'

        WHEN e.event_type IN (
            'transport_job_created',
            'transport_started',
            'transport_pickup',
            'transport_completed',
            'truck_available'
        ) THEN 'transport'

        WHEN e.event_type = 'supplier_delivery'
            THEN 'supplier'

        WHEN e.event_type = 'customer_order'
            THEN 'customer'

        WHEN e.event_type IN (
            'disruption_started',
            'disruption_ended'
        ) THEN 'disruption'

        ELSE 'other'

    END AS event_category,

    e.event_json

FROM factory_raw.events AS e

JOIN factory_staging.runs AS r

    ON e.run_id = r.run_id;



CREATE OR REPLACE VIEW factory_staging.production_events AS

SELECT
    run_id,
    event_index,
    simulation_day,
    time_minutes,
    event_type,

    json_extract_string(event_json, '$.line_id')
        AS line_id,

    json_extract_string(event_json, '$.location_id')
        AS location_id,

    json_extract_string(event_json, '$.material_id')
        AS material_id,

    CAST(
        json_extract_string(event_json, '$.quantity')
        AS BIGINT
    ) AS quantity,

    CAST(
        json_extract_string(
            event_json,
            '$.output_inventory_level'
        ) AS BIGINT
    ) AS output_inventory_level,

    CAST(
        json_extract_string(event_json, '$.is_final_line')
        AS BOOLEAN
    ) AS is_final_line,

    json_extract_string(
        event_json,
        '$.previous_wait_reason'
    ) AS previous_wait_reason

FROM factory_staging.events

WHERE event_category = 'production';



CREATE OR REPLACE VIEW factory_staging.transport_events AS

SELECT
    run_id,
    event_index,
    simulation_day,
    time_minutes,
    event_type,

    json_extract_string(event_json, '$.job_id')
        AS job_id,

    json_extract_string(event_json, '$.truck_id')
        AS truck_id,

    json_extract_string(event_json, '$.route_id')
        AS route_id,

    json_extract_string(event_json, '$.route_type')
        AS route_type,

    json_extract_string(event_json, '$.service_zone')
        AS service_zone,

    json_extract_string(event_json, '$.source_id')
        AS source_id,

    json_extract_string(event_json, '$.destination_id')
        AS destination_id,

    json_extract_string(event_json, '$.material_id')
        AS material_id,

    CAST(
        json_extract_string(event_json, '$.quantity')
        AS BIGINT
    ) AS quantity,

    CAST(
        json_extract_string(event_json, '$.racks')
        AS INTEGER
    ) AS racks,

    CAST(
        json_extract_string(
            event_json,
            '$.cross_area_support'
        ) AS BOOLEAN
    ) AS cross_area_support,

    CAST(
        json_extract_string(
            event_json,
            '$.empty_travel_minutes'
        ) AS DOUBLE
    ) AS empty_travel_minutes,

    CAST(
        json_extract_string(
            event_json,
            '$.loaded_travel_minutes'
        ) AS DOUBLE
    ) AS loaded_travel_minutes,

    CAST(
        json_extract_string(
            event_json,
            '$.waiting_minutes'
        ) AS DOUBLE
    ) AS waiting_minutes,

    CAST(
        json_extract_string(
            event_json,
            '$.delivery_duration_minutes'
        ) AS DOUBLE
    ) AS delivery_duration_minutes,

    CAST(
        json_extract_string(
            event_json,
            '$.total_job_duration_minutes'
        ) AS DOUBLE
    ) AS total_job_duration_minutes

FROM factory_staging.events

WHERE event_category = 'transport';



CREATE OR REPLACE VIEW factory_staging.supplier_deliveries AS

SELECT
    run_id,
    event_index,
    simulation_day,
    time_minutes,

    json_extract_string(event_json, '$.supplier_id')
        AS supplier_id,

    json_extract_string(event_json, '$.delivery_id')
        AS delivery_id,

    json_extract_string(event_json, '$.location_id')
        AS location_id,

    json_extract_string(event_json, '$.material_id')
        AS material_id,

    json_extract_string(event_json, '$.status')
        AS status,

    CAST(
        json_extract_string(
            event_json,
            '$.scheduled_quantity'
        ) AS BIGINT
    ) AS scheduled_quantity,

    CAST(
        json_extract_string(
            event_json,
            '$.received_quantity'
        ) AS BIGINT
    ) AS received_quantity,

    CAST(
        json_extract_string(event_json, '$.inventory_level')
        AS BIGINT
    ) AS inventory_level

FROM factory_staging.events

WHERE event_category = 'supplier';



CREATE OR REPLACE VIEW factory_staging.customer_orders AS

SELECT
    run_id,
    event_index,
    simulation_day,
    time_minutes,

    json_extract_string(event_json, '$.customer_id')
        AS customer_id,

    json_extract_string(event_json, '$.order_id')
        AS order_id,

    json_extract_string(event_json, '$.location_id')
        AS location_id,

    json_extract_string(event_json, '$.material_id')
        AS material_id,

    CAST(
        json_extract_string(event_json, '$.quantity')
        AS BIGINT
    ) AS ordered_units,

    CAST(
        json_extract_string(
            event_json,
            '$.delivered_quantity'
        ) AS BIGINT
    ) AS delivered_units,

    CAST(
        json_extract_string(
            event_json,
            '$.unfulfilled_quantity'
        ) AS BIGINT
    ) AS unfulfilled_units,

    CAST(
        json_extract_string(event_json, '$.inventory_level')
        AS BIGINT
    ) AS inventory_level

FROM factory_staging.events

WHERE event_category = 'customer';



CREATE OR REPLACE VIEW factory_staging.disruption_events AS

SELECT
    run_id,
    event_index,
    simulation_day,
    time_minutes,
    event_type,

    json_extract_string(event_json, '$.disruption_id')
        AS disruption_id,

    json_extract_string(event_json, '$.resource_type')
        AS resource_type,

    json_extract_string(event_json, '$.resource_id')
        AS resource_id,

    CAST(
        json_extract_string(
            event_json,
            '$.configured_duration_minutes'
        ) AS DOUBLE
    ) AS configured_duration_minutes

FROM factory_staging.events

WHERE event_category = 'disruption';



CREATE OR REPLACE VIEW factory_staging.other_events AS

SELECT *

FROM factory_staging.events

WHERE event_category = 'other';