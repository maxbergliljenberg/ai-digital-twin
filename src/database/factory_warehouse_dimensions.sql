CREATE SCHEMA IF NOT EXISTS factory_warehouse;


CREATE TABLE IF NOT EXISTS factory_warehouse.dim_run (

    run_id VARCHAR PRIMARY KEY,

    scenario_id VARCHAR NOT NULL,

    created_at_utc TIMESTAMPTZ NOT NULL,

    duration_minutes DOUBLE NOT NULL,

    operating_days INTEGER NOT NULL,

    minutes_per_day INTEGER NOT NULL,

    config_hash VARCHAR NOT NULL

);


CREATE TABLE IF NOT EXISTS factory_warehouse.dim_line (

    run_id VARCHAR NOT NULL,

    line_id VARCHAR NOT NULL,

    line_name VARCHAR NOT NULL,

    role VARCHAR NOT NULL,

    zone VARCHAR NOT NULL,

    cycle_time_seconds DOUBLE NOT NULL,

    PRIMARY KEY (run_id, line_id),

    FOREIGN KEY (run_id)
        REFERENCES factory_warehouse.dim_run(run_id)

);


CREATE TABLE IF NOT EXISTS factory_warehouse.dim_truck (

    run_id VARCHAR NOT NULL,

    truck_id VARCHAR NOT NULL,

    home_zone VARCHAR NOT NULL,

    capacity_racks INTEGER NOT NULL,

    allowed_service_zones JSON,

    PRIMARY KEY (run_id, truck_id),

    FOREIGN KEY (run_id)
        REFERENCES factory_warehouse.dim_run(run_id)

);


CREATE TABLE IF NOT EXISTS factory_warehouse.dim_material (

    run_id VARCHAR NOT NULL,

    material_id VARCHAR NOT NULL,

    material_name VARCHAR NOT NULL,

    material_config JSON NOT NULL,

    PRIMARY KEY (run_id, material_id),

    FOREIGN KEY (run_id)
        REFERENCES factory_warehouse.dim_run(run_id)

);


CREATE TABLE IF NOT EXISTS factory_warehouse.dim_location (

    run_id VARCHAR NOT NULL,

    location_id VARCHAR NOT NULL,

    zone VARCHAR NOT NULL,

    material_id VARCHAR NOT NULL,

    initial_units BIGINT NOT NULL,

    capacity_units BIGINT,

    PRIMARY KEY (run_id, location_id),

    FOREIGN KEY (run_id)
        REFERENCES factory_warehouse.dim_run(run_id),

    FOREIGN KEY (run_id, material_id)
        REFERENCES factory_warehouse.dim_material(
            run_id, material_id
        )

);


CREATE TABLE IF NOT EXISTS factory_warehouse.dim_day (

    run_id VARCHAR NOT NULL,

    simulation_day INTEGER NOT NULL,

    day_of_week INTEGER NOT NULL,

    day_name VARCHAR NOT NULL,

    is_weekend BOOLEAN NOT NULL,

    start_minutes DOUBLE NOT NULL,

    end_minutes DOUBLE NOT NULL,

    PRIMARY KEY (run_id, simulation_day),

    FOREIGN KEY (run_id)
        REFERENCES factory_warehouse.dim_run(run_id)

);



INSERT INTO factory_warehouse.dim_run

SELECT
    run_id,
    scenario_id,
    created_at_utc,
    duration_minutes,
    operating_days,
    minutes_per_day,
    config_hash

FROM factory_staging.runs

ON CONFLICT DO NOTHING;



INSERT INTO factory_warehouse.dim_line

SELECT
    r.run_id,

    json_extract_string(l.value, '$.line_id'),

    COALESCE(
        json_extract_string(l.value, '$.name'),
        json_extract_string(l.value, '$.line_id')
    ),

    json_extract_string(l.value, '$.role'),

    json_extract_string(l.value, '$.zone'),

    CAST(
        json_extract_string(
            l.value,
            '$.cycle_time_seconds'
        ) AS DOUBLE
    )

FROM factory_raw.runs AS r

CROSS JOIN LATERAL
    json_each(
        r.config_json,
        '$.production_lines'
    ) AS l

ON CONFLICT DO NOTHING;



INSERT INTO factory_warehouse.dim_truck

SELECT
    r.run_id,

    json_extract_string(t.value, '$.truck_id'),

    json_extract_string(t.value, '$.home_zone'),

    CAST(
        json_extract_string(
            t.value,
            '$.capacity_racks'
        ) AS INTEGER
    ),

    json_extract(
        t.value,
        '$.allowed_service_zones'
    )

FROM factory_raw.runs AS r

CROSS JOIN LATERAL
    json_each(
        r.config_json,
        '$.trucks'
    ) AS t

ON CONFLICT DO NOTHING;



INSERT INTO factory_warehouse.dim_material

SELECT
    r.run_id,

    COALESCE(
        json_extract_string(m.value, '$.material_id'),
        m.key
    ),

    COALESCE(
        json_extract_string(m.value, '$.name'),
        json_extract_string(m.value, '$.material_id'),
        m.key
    ),

    m.value

FROM factory_raw.runs AS r

CROSS JOIN LATERAL
    json_each(
        r.config_json,
        '$.materials'
    ) AS m

ON CONFLICT DO NOTHING;



INSERT INTO factory_warehouse.dim_location

SELECT
    r.run_id,

    COALESCE(
        json_extract_string(l.value, '$.location_id'),
        l.key
    ),

    json_extract_string(l.value, '$.zone'),

    json_extract_string(l.value, '$.material_id'),

    CAST(
        json_extract_string(
            l.value,
            '$.initial_units'
        ) AS BIGINT
    ),

    CAST(
        json_extract_string(
            l.value,
            '$.capacity_units'
        ) AS BIGINT
    )

FROM factory_raw.runs AS r

CROSS JOIN LATERAL
    json_each(
        r.config_json,
        '$.locations'
    ) AS l

ON CONFLICT DO NOTHING;



INSERT INTO factory_warehouse.dim_day

SELECT
    r.run_id,

    d.simulation_day,

    ((d.simulation_day - 1) % 7) + 1,

    CASE ((d.simulation_day - 1) % 7) + 1

        WHEN 1 THEN 'Monday'
        WHEN 2 THEN 'Tuesday'
        WHEN 3 THEN 'Wednesday'
        WHEN 4 THEN 'Thursday'
        WHEN 5 THEN 'Friday'
        WHEN 6 THEN 'Saturday'
        WHEN 7 THEN 'Sunday'

    END,

    ((d.simulation_day - 1) % 7) + 1 IN (6, 7),

    (d.simulation_day - 1) * r.minutes_per_day,

    LEAST(
        d.simulation_day * r.minutes_per_day,
        r.duration_minutes
    )

FROM factory_warehouse.dim_run AS r

CROSS JOIN LATERAL generate_series(

    1,

    CAST(
        CEIL(
            r.duration_minutes / r.minutes_per_day
        ) AS BIGINT
    )

) AS d(simulation_day)

ON CONFLICT DO NOTHING;