CREATE SCHEMA IF NOT EXISTS warehouse;

DROP TABLE IF EXISTS warehouse.fact_customer_orders;
DROP TABLE IF EXISTS warehouse.fact_supplier_deliveries;
DROP TABLE IF EXISTS warehouse.fact_transport_events;
DROP TABLE IF EXISTS warehouse.fact_production_events;

DROP TABLE IF EXISTS warehouse.dim_line;
DROP TABLE IF EXISTS warehouse.dim_day;
DROP TABLE IF EXISTS warehouse.dim_run;


-- Dimension: simuleringskörning

CREATE TABLE warehouse.dim_run (
    run_id VARCHAR PRIMARY KEY,
    scenario_id VARCHAR NOT NULL,
    simulation_days INTEGER NOT NULL,
    minutes_per_day DOUBLE NOT NULL,
    saturday_overtime_hours DOUBLE,
    sunday_overtime_hours DOUBLE
);

INSERT INTO warehouse.dim_run
SELECT
    run_id,
    scenario_id,
    simulation_days,
    minutes_per_day,
    saturday_overtime_hours,
    sunday_overtime_hours
FROM staging.simulation_runs;


-- Dimension: produktionslinje

CREATE TABLE warehouse.dim_line (
    line_key VARCHAR PRIMARY KEY,
    run_id VARCHAR NOT NULL,
    line_id VARCHAR NOT NULL,
    line_position INTEGER NOT NULL,
    cycle_time_minutes DOUBLE NOT NULL,
    material_per_unit DOUBLE NOT NULL,
    input_buffer_capacity DOUBLE,
    is_final_line BOOLEAN NOT NULL,

    UNIQUE (run_id, line_id)
);

INSERT INTO warehouse.dim_line

SELECT
    r.run_id || '|' ||
        json_extract_string(j.value, '$.line_id'),

    r.run_id,

    json_extract_string(j.value, '$.line_id'),

    CAST(j.key AS INTEGER) + 1,

    CAST(
        json_extract_string(
            j.value, '$.cycle_time_minutes'
        ) AS DOUBLE
    ),

    CAST(
        json_extract_string(
            j.value, '$.material_per_unit'
        ) AS DOUBLE
    ),

    CAST(
        json_extract_string(
            j.value, '$.input_buffer_capacity'
        ) AS DOUBLE
    ),

    CAST(j.key AS INTEGER) + 1 =
        json_array_length(
            r.config_json, '$.production.lines'
        )

FROM raw.simulation_runs AS r

CROSS JOIN LATERAL json_each(
    r.config_json, '$.production.lines'
) AS j;


-- Dimension: simuleringsdag

CREATE TABLE warehouse.dim_day (
    simulation_day INTEGER PRIMARY KEY,
    day_label VARCHAR NOT NULL
);

INSERT INTO warehouse.dim_day

SELECT DISTINCT
    CAST(d.day_number AS INTEGER),
    'Day ' || CAST(d.day_number AS VARCHAR)

FROM warehouse.dim_run AS r

CROSS JOIN LATERAL range(
    1, CAST(r.simulation_days AS BIGINT) + 1
) AS d(day_number);


-- Faktatabell: produktionshändelser

CREATE TABLE warehouse.fact_production_events (
    event_id VARCHAR PRIMARY KEY,
    run_id VARCHAR NOT NULL,
    line_key VARCHAR NOT NULL,
    simulation_day INTEGER NOT NULL,
    event_sequence INTEGER NOT NULL,
    time_minutes DOUBLE NOT NULL,
    event_type VARCHAR NOT NULL,
    quantity DOUBLE NOT NULL,
    input_inventory_level DOUBLE,
    output_inventory_level DOUBLE,

    FOREIGN KEY (run_id)
        REFERENCES warehouse.dim_run(run_id),

    FOREIGN KEY (line_key)
        REFERENCES warehouse.dim_line(line_key),

    FOREIGN KEY (simulation_day)
        REFERENCES warehouse.dim_day(simulation_day)
);

INSERT INTO warehouse.fact_production_events

SELECT
    event_id,
    run_id,
    run_id || '|' || line_id,
    simulation_day,
    event_sequence,
    time_minutes,
    event_type,
    quantity,
    input_inventory_level,
    output_inventory_level

FROM staging.events

WHERE event_type IN (
    'production_completed',
    'material_shortage',
    'production_resumed'
);