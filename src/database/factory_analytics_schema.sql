CREATE SCHEMA IF NOT EXISTS factory_analytics;


CREATE OR REPLACE VIEW factory_analytics.scenario_kpis AS

WITH production AS (

    SELECT
        run_id,

        SUM(quantity) FILTER (
            WHERE event_type = 'production_completed'
            AND is_final_line = TRUE
        ) AS finished_products,

        COUNT(*) FILTER (
            WHERE event_type = 'material_shortage'
        ) AS material_shortage_events,

        COUNT(*) FILTER (
            WHERE event_type = 'output_blocked'
        ) AS output_blocked_events

    FROM factory_warehouse.fact_production_events

    GROUP BY run_id

),


job_flags AS (

    SELECT
        run_id,
        job_id,

        BOOL_OR(
            COALESCE(cross_area_support, FALSE)
        ) AS cross_area_support

    FROM factory_warehouse.fact_transport_events

    WHERE job_id IS NOT NULL

    GROUP BY run_id, job_id

),


transport AS (

    SELECT
        f.run_id,

        COUNT(*) FILTER (
            WHERE f.event_type = 'transport_job_created'
        ) AS transport_jobs_created,

        COUNT(*) FILTER (
            WHERE f.event_type = 'transport_completed'
        ) AS completed_transports,

        COUNT(*) FILTER (
            WHERE f.event_type = 'transport_completed'

            AND COALESCE(
                j.cross_area_support,
                f.cross_area_support,
                FALSE
            )
        ) AS cross_area_transports

    FROM factory_warehouse.fact_transport_events AS f

    LEFT JOIN job_flags AS j

        ON f.run_id = j.run_id
        AND f.job_id = j.job_id

    GROUP BY f.run_id

),


suppliers AS (

    SELECT
        run_id,

        COUNT(*) AS scheduled_deliveries,

        COUNT(*) FILTER (
            WHERE status = 'cancelled'
        ) AS cancelled_deliveries,

        SUM(scheduled_quantity) AS scheduled_material,

        SUM(received_quantity) AS received_material

    FROM factory_warehouse.fact_supplier_deliveries

    GROUP BY run_id

),


customers AS (

    SELECT
        run_id,

        COUNT(*) AS customer_orders,

        SUM(ordered_units) AS ordered_units,

        SUM(delivered_units) AS delivered_units,

        SUM(unfulfilled_units) AS unfulfilled_units,

        COUNT(*) FILTER (
            WHERE unfulfilled_units = 0
        ) AS fulfilled_orders

    FROM factory_warehouse.fact_customer_orders

    GROUP BY run_id

)


SELECT

    r.run_id,
    r.scenario_id,
    r.duration_minutes,

    COALESCE(
        p.finished_products, 0
    ) AS finished_products,

    COALESCE(
        p.material_shortage_events, 0
    ) AS material_shortage_events,

    COALESCE(
        p.output_blocked_events, 0
    ) AS output_blocked_events,

    COALESCE(
        t.transport_jobs_created, 0
    ) AS transport_jobs_created,

    COALESCE(
        t.completed_transports, 0
    ) AS completed_transports,

    COALESCE(
        t.cross_area_transports, 0
    ) AS cross_area_transports,

    COALESCE(
        s.scheduled_deliveries, 0
    ) AS scheduled_deliveries,

    COALESCE(
        s.cancelled_deliveries, 0
    ) AS cancelled_deliveries,

    COALESCE(
        s.scheduled_material, 0
    ) AS scheduled_material,

    COALESCE(
        s.received_material, 0
    ) AS received_material,

    COALESCE(
        c.customer_orders, 0
    ) AS customer_orders,

    COALESCE(
        c.ordered_units, 0
    ) AS ordered_units,

    COALESCE(
        c.delivered_units, 0
    ) AS delivered_units,

    COALESCE(
        c.unfulfilled_units, 0
    ) AS unfulfilled_units,

    100.0 * c.delivered_units
        / NULLIF(c.ordered_units, 0)

        AS fill_rate_pct,

    100.0 * c.fulfilled_orders
        / NULLIF(c.customer_orders, 0)

        AS fulfilled_orders_pct

FROM factory_warehouse.dim_run AS r

LEFT JOIN production AS p
    ON r.run_id = p.run_id

LEFT JOIN transport AS t
    ON r.run_id = t.run_id

LEFT JOIN suppliers AS s
    ON r.run_id = s.run_id

LEFT JOIN customers AS c
    ON r.run_id = c.run_id;