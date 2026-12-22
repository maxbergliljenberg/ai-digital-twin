CREATE SCHEMA IF NOT EXISTS analytics;

CREATE OR REPLACE VIEW analytics.scenario_kpis AS

WITH production AS (

    SELECT
        f.run_id,

        SUM(f.quantity) FILTER (
            WHERE f.event_type = 'production_completed'
              AND l.is_final_line = TRUE
        ) AS produced_units,

        COUNT(*) FILTER (
            WHERE f.event_type = 'material_shortage'
        ) AS material_wait_events

    FROM warehouse.fact_production_events AS f

    JOIN warehouse.dim_line AS l
        ON f.line_key = l.line_key

    GROUP BY f.run_id

),

customer AS (

    SELECT
        run_id,
        COUNT(*) AS customer_orders,
        SUM(ordered_quantity) AS ordered_units,
        SUM(delivered_quantity) AS delivered_units,
        SUM(unfulfilled_quantity) AS unfulfilled_units,

        COUNT(*) FILTER (
            WHERE unfulfilled_quantity = 0
        ) AS fulfilled_orders

    FROM warehouse.fact_customer_orders

    GROUP BY run_id

),

supplier AS (

    SELECT
        run_id,
        COUNT(*) AS scheduled_deliveries,

        COUNT(*) FILTER (
            WHERE is_cancelled = TRUE
        ) AS cancelled_deliveries,

        SUM(scheduled_quantity) AS scheduled_material,
        SUM(received_quantity) AS received_material

    FROM warehouse.fact_supplier_deliveries

    GROUP BY run_id

),

transport AS (

    SELECT
        run_id,

        COUNT(*) FILTER (
            WHERE event_type = 'transport_completed'
        ) AS completed_transports,

        SUM(quantity) FILTER (
            WHERE event_type = 'transport_completed'
        ) AS transported_units

    FROM warehouse.fact_transport_events

    GROUP BY run_id

)

SELECT
    r.run_id,
    r.scenario_id,

    COALESCE(p.produced_units, 0) AS produced_units,

    COALESCE(p.material_wait_events, 0) AS material_wait_events,

    COALESCE(c.customer_orders, 0) AS customer_orders,

    COALESCE(c.ordered_units, 0) AS ordered_units,

    COALESCE(c.delivered_units, 0) AS delivered_units,

    COALESCE(c.unfulfilled_units, 0) AS unfulfilled_units,

    ROUND(
        100.0 * c.delivered_units
        / NULLIF(c.ordered_units, 0),
        2
    ) AS fill_rate_pct,

    ROUND(
        100.0 * c.fulfilled_orders
        / NULLIF(c.customer_orders, 0),
        2
    ) AS fulfilled_orders_pct,

    COALESCE(s.scheduled_deliveries, 0) AS scheduled_deliveries,

    COALESCE(s.cancelled_deliveries, 0) AS cancelled_deliveries,

    COALESCE(s.scheduled_material, 0) AS scheduled_material,

    COALESCE(s.received_material, 0) AS received_material,

    COALESCE(t.completed_transports, 0) AS completed_transports,

    COALESCE(t.transported_units, 0) AS transported_units

FROM warehouse.dim_run AS r

LEFT JOIN production AS p ON r.run_id = p.run_id

LEFT JOIN customer AS c ON r.run_id = c.run_id

LEFT JOIN supplier AS s ON r.run_id = s.run_id

LEFT JOIN transport AS t ON r.run_id = t.run_id;