-- Faktatabell: kundorder

CREATE TABLE warehouse.fact_customer_orders (
    event_id VARCHAR PRIMARY KEY,
    run_id VARCHAR NOT NULL,
    simulation_day INTEGER NOT NULL,
    order_id VARCHAR NOT NULL,
    time_minutes DOUBLE NOT NULL,
    ordered_quantity DOUBLE NOT NULL,
    delivered_quantity DOUBLE NOT NULL,
    unfulfilled_quantity DOUBLE NOT NULL,
    finished_goods_level DOUBLE,

    FOREIGN KEY (run_id)
        REFERENCES warehouse.dim_run(run_id),

    FOREIGN KEY (simulation_day)
        REFERENCES warehouse.dim_day(simulation_day),

    UNIQUE (run_id, order_id),

    CHECK (
        ordered_quantity = delivered_quantity + unfulfilled_quantity
    )
);

INSERT INTO warehouse.fact_customer_orders

SELECT
    event_id,
    run_id,
    simulation_day,
    order_id,
    time_minutes,
    quantity,
    delivered_quantity,
    unfulfilled_quantity,
    finished_goods_level

FROM staging.events

WHERE event_type = 'customer_order';


-- Faktatabell: leverantörsleveranser

CREATE TABLE warehouse.fact_supplier_deliveries (
    event_id VARCHAR PRIMARY KEY,
    run_id VARCHAR NOT NULL,
    simulation_day INTEGER NOT NULL,
    delivery_id INTEGER NOT NULL,
    time_minutes DOUBLE NOT NULL,
    scheduled_quantity DOUBLE NOT NULL,
    received_quantity DOUBLE NOT NULL,
    is_cancelled BOOLEAN NOT NULL,
    raw_material_remaining DOUBLE,

    FOREIGN KEY (run_id)
        REFERENCES warehouse.dim_run(run_id),

    FOREIGN KEY (simulation_day)
        REFERENCES warehouse.dim_day(simulation_day),

    UNIQUE (run_id, delivery_id)
);

INSERT INTO warehouse.fact_supplier_deliveries

SELECT
    event_id,
    run_id,
    simulation_day,
    delivery_id,
    time_minutes,
    COALESCE(scheduled_quantity, quantity),
    quantity,
    event_type = 'supplier_delivery_cancelled',
    raw_material_remaining

FROM staging.events

WHERE event_type IN (
    'material_delivery',
    'supplier_delivery_cancelled'
);


-- Faktatabell: interna transporter

CREATE TABLE warehouse.fact_transport_events (
    event_id VARCHAR PRIMARY KEY,
    run_id VARCHAR NOT NULL,
    simulation_day INTEGER NOT NULL,
    forklift_id VARCHAR NOT NULL,
    time_minutes DOUBLE NOT NULL,
    event_type VARCHAR NOT NULL,
    quantity DOUBLE NOT NULL,
    from_location VARCHAR NOT NULL,
    to_location VARCHAR NOT NULL,

    FOREIGN KEY (run_id)
        REFERENCES warehouse.dim_run(run_id),

    FOREIGN KEY (simulation_day)
        REFERENCES warehouse.dim_day(simulation_day)
);

INSERT INTO warehouse.fact_transport_events

SELECT
    event_id,
    run_id,
    simulation_day,
    forklift_id,
    time_minutes,
    event_type,
    quantity,
    from_location,
    to_location

FROM staging.events

WHERE event_type IN (
    'transport_started',
    'transport_completed'
);