CREATE TABLE IF NOT EXISTS
factory_warehouse.fact_production_events (

    run_id VARCHAR NOT NULL,
    event_index BIGINT NOT NULL,
    simulation_day INTEGER NOT NULL,
    time_minutes DOUBLE NOT NULL,
    event_type VARCHAR NOT NULL,

    line_id VARCHAR NOT NULL,
    location_id VARCHAR,
    material_id VARCHAR,

    quantity BIGINT,
    output_inventory_level BIGINT,
    is_final_line BOOLEAN,
    previous_wait_reason VARCHAR,

    PRIMARY KEY (run_id, event_index),

    FOREIGN KEY (run_id, simulation_day)
        REFERENCES factory_warehouse.dim_day(
            run_id, simulation_day
        ),

    FOREIGN KEY (run_id, line_id)
        REFERENCES factory_warehouse.dim_line(
            run_id, line_id
        ),

    FOREIGN KEY (run_id, material_id)
        REFERENCES factory_warehouse.dim_material(
            run_id, material_id
        ),

    FOREIGN KEY (run_id, location_id)
        REFERENCES factory_warehouse.dim_location(
            run_id, location_id
        )

);



CREATE TABLE IF NOT EXISTS
factory_warehouse.fact_transport_events (

    run_id VARCHAR NOT NULL,
    event_index BIGINT NOT NULL,
    simulation_day INTEGER NOT NULL,
    time_minutes DOUBLE NOT NULL,
    event_type VARCHAR NOT NULL,

    job_id VARCHAR,
    truck_id VARCHAR,
    route_id VARCHAR,
    route_type VARCHAR,
    service_zone VARCHAR,

    source_id VARCHAR,
    destination_id VARCHAR,
    material_id VARCHAR,

    quantity BIGINT,
    racks INTEGER,

    cross_area_support BOOLEAN,

    empty_travel_minutes DOUBLE,
    loaded_travel_minutes DOUBLE,
    waiting_minutes DOUBLE,
    delivery_duration_minutes DOUBLE,
    total_job_duration_minutes DOUBLE,

    PRIMARY KEY (run_id, event_index),

    FOREIGN KEY (run_id, simulation_day)
        REFERENCES factory_warehouse.dim_day(
            run_id, simulation_day
        ),

    FOREIGN KEY (run_id, truck_id)
        REFERENCES factory_warehouse.dim_truck(
            run_id, truck_id
        ),

    FOREIGN KEY (run_id, material_id)
        REFERENCES factory_warehouse.dim_material(
            run_id, material_id
        ),

    FOREIGN KEY (run_id, source_id)
        REFERENCES factory_warehouse.dim_location(
            run_id, location_id
        ),

    FOREIGN KEY (run_id, destination_id)
        REFERENCES factory_warehouse.dim_location(
            run_id, location_id
        )

);



CREATE TABLE IF NOT EXISTS
factory_warehouse.fact_supplier_deliveries (

    run_id VARCHAR NOT NULL,
    event_index BIGINT NOT NULL,
    simulation_day INTEGER NOT NULL,
    time_minutes DOUBLE NOT NULL,

    supplier_id VARCHAR NOT NULL,
    delivery_id VARCHAR NOT NULL,
    location_id VARCHAR NOT NULL,
    material_id VARCHAR NOT NULL,

    status VARCHAR NOT NULL,

    scheduled_quantity BIGINT NOT NULL,
    received_quantity BIGINT NOT NULL,
    inventory_level BIGINT,

    PRIMARY KEY (run_id, event_index),

    FOREIGN KEY (run_id, simulation_day)
        REFERENCES factory_warehouse.dim_day(
            run_id, simulation_day
        ),

    FOREIGN KEY (run_id, location_id)
        REFERENCES factory_warehouse.dim_location(
            run_id, location_id
        ),

    FOREIGN KEY (run_id, material_id)
        REFERENCES factory_warehouse.dim_material(
            run_id, material_id
        )

);



CREATE TABLE IF NOT EXISTS
factory_warehouse.fact_customer_orders (

    run_id VARCHAR NOT NULL,
    event_index BIGINT NOT NULL,
    simulation_day INTEGER NOT NULL,
    time_minutes DOUBLE NOT NULL,

    customer_id VARCHAR NOT NULL,
    order_id VARCHAR NOT NULL,
    location_id VARCHAR NOT NULL,
    material_id VARCHAR NOT NULL,

    ordered_units BIGINT NOT NULL,
    delivered_units BIGINT NOT NULL,
    unfulfilled_units BIGINT NOT NULL,
    inventory_level BIGINT,

    PRIMARY KEY (run_id, event_index),

    FOREIGN KEY (run_id, simulation_day)
        REFERENCES factory_warehouse.dim_day(
            run_id, simulation_day
        ),

    FOREIGN KEY (run_id, location_id)
        REFERENCES factory_warehouse.dim_location(
            run_id, location_id
        ),

    FOREIGN KEY (run_id, material_id)
        REFERENCES factory_warehouse.dim_material(
            run_id, material_id
        ),

    CHECK (ordered_units >= 0),
    CHECK (delivered_units >= 0),
    CHECK (unfulfilled_units >= 0),

    CHECK (
        ordered_units =
        delivered_units + unfulfilled_units
    )

);



CREATE TABLE IF NOT EXISTS
factory_warehouse.fact_disruption_events (

    run_id VARCHAR NOT NULL,
    event_index BIGINT NOT NULL,
    simulation_day INTEGER NOT NULL,
    time_minutes DOUBLE NOT NULL,
    event_type VARCHAR NOT NULL,

    disruption_id VARCHAR NOT NULL,
    resource_type VARCHAR NOT NULL,
    resource_id VARCHAR NOT NULL,
    configured_duration_minutes DOUBLE,

    PRIMARY KEY (run_id, event_index),

    FOREIGN KEY (run_id, simulation_day)
        REFERENCES factory_warehouse.dim_day(
            run_id, simulation_day
        )

);



CREATE TABLE IF NOT EXISTS
factory_warehouse.fact_other_events (

    run_id VARCHAR NOT NULL,
    event_index BIGINT NOT NULL,
    event_type VARCHAR NOT NULL,
    time_minutes DOUBLE NOT NULL,

    simulation_day INTEGER NOT NULL,
    event_category VARCHAR NOT NULL,
    event_json JSON NOT NULL,

    PRIMARY KEY (run_id, event_index),

    FOREIGN KEY (run_id, simulation_day)
        REFERENCES factory_warehouse.dim_day(
            run_id, simulation_day
        )

);