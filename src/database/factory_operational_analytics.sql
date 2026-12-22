CREATE OR REPLACE VIEW
factory_analytics.daily_line_production AS

WITH production AS (

    SELECT
        run_id,
        simulation_day,
        line_id,

        SUM(quantity) FILTER (
            WHERE event_type = 'production_completed'
        ) AS produced_units,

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

    GROUP BY
        run_id,
        simulation_day,
        line_id

)


SELECT

    l.run_id,
    d.simulation_day,
    d.day_name,
    d.is_weekend,

    l.line_id,
    l.line_name,
    l.role,
    l.zone,

    COALESCE(
        p.produced_units, 0
    ) AS produced_units,

    COALESCE(
        p.finished_products, 0
    ) AS finished_products,

    COALESCE(
        p.material_shortage_events, 0
    ) AS material_shortage_events,

    COALESCE(
        p.output_blocked_events, 0
    ) AS output_blocked_events

FROM factory_warehouse.dim_line AS l

JOIN factory_warehouse.dim_day AS d

    ON l.run_id = d.run_id

LEFT JOIN production AS p

    ON l.run_id = p.run_id

    AND l.line_id = p.line_id

    AND d.simulation_day = p.simulation_day;



CREATE OR REPLACE VIEW
factory_analytics.transport_jobs AS

WITH job_events AS (

    SELECT

        run_id,
        job_id,

        MAX(truck_id) AS truck_id,

        MAX(route_id) AS route_id,

        MAX(route_type) AS route_type,

        MAX(source_id) AS source_id,

        MAX(destination_id) AS destination_id,

        MAX(material_id) AS material_id,

        MAX(quantity) AS quantity,

        BOOL_OR(
            COALESCE(cross_area_support, FALSE)
        ) AS cross_area_support,

        MIN(time_minutes) FILTER (
            WHERE event_type = 'transport_job_created'
        ) AS created_at_minutes,

        MIN(time_minutes) FILTER (
            WHERE event_type = 'transport_started'
        ) AS started_at_minutes,

        MIN(time_minutes) FILTER (
            WHERE event_type = 'transport_pickup'
        ) AS picked_up_at_minutes,

        MIN(time_minutes) FILTER (
            WHERE event_type = 'transport_completed'
        ) AS delivered_at_minutes,

        MIN(time_minutes) FILTER (
            WHERE event_type = 'truck_available'
        ) AS available_at_minutes,

        MAX(total_job_duration_minutes) FILTER (
            WHERE event_type = 'truck_available'
        ) AS logged_job_duration_minutes

    FROM factory_warehouse.fact_transport_events

    WHERE job_id IS NOT NULL

    GROUP BY run_id, job_id

)


SELECT
    *,

    started_at_minutes
        - created_at_minutes
        AS queue_wait_minutes,

    delivered_at_minutes
        - started_at_minutes
        AS delivery_duration_minutes,

    COALESCE(
        logged_job_duration_minutes,

        available_at_minutes
            - started_at_minutes

    ) AS full_job_duration_minutes,

    CASE

        WHEN delivered_at_minutes IS NOT NULL
            THEN 'completed'

        WHEN started_at_minutes IS NOT NULL
            THEN 'in_progress'

        WHEN created_at_minutes IS NOT NULL
            THEN 'queued'

        ELSE 'unknown'

    END AS job_status

FROM job_events;



CREATE OR REPLACE VIEW
factory_analytics.truck_performance AS

WITH jobs AS (

    SELECT
        run_id,
        truck_id,

        COUNT(*) FILTER (
            WHERE started_at_minutes IS NOT NULL
        ) AS started_jobs,

        COUNT(*) FILTER (
            WHERE delivered_at_minutes IS NOT NULL
        ) AS completed_jobs,

        COUNT(*) FILTER (
            WHERE available_at_minutes IS NOT NULL
        ) AS ready_jobs,

        COUNT(*) FILTER (
            WHERE delivered_at_minutes IS NOT NULL
            AND route_type = 'inbound'
        ) AS inbound_jobs,

        COUNT(*) FILTER (
            WHERE delivered_at_minutes IS NOT NULL
            AND route_type = 'outbound'
        ) AS outbound_jobs,

        COUNT(*) FILTER (
            WHERE delivered_at_minutes IS NOT NULL
            AND cross_area_support = TRUE
        ) AS cross_area_jobs,

        SUM(
            full_job_duration_minutes
        ) AS recorded_busy_minutes,

        AVG(
            queue_wait_minutes
        ) AS avg_queue_wait_minutes,

        AVG(
            delivery_duration_minutes
        ) AS avg_delivery_duration_minutes,

        AVG(
            full_job_duration_minutes
        ) AS avg_job_duration_minutes

    FROM factory_analytics.transport_jobs

    WHERE truck_id IS NOT NULL

    GROUP BY run_id, truck_id

)


SELECT

    t.run_id,
    t.truck_id,
    t.home_zone,
    t.capacity_racks,

    COALESCE(j.started_jobs, 0)
        AS started_jobs,

    COALESCE(j.completed_jobs, 0)
        AS completed_jobs,

    COALESCE(j.ready_jobs, 0)
        AS ready_jobs,

    COALESCE(j.inbound_jobs, 0)
        AS inbound_jobs,

    COALESCE(j.outbound_jobs, 0)
        AS outbound_jobs,

    COALESCE(j.cross_area_jobs, 0)
        AS cross_area_jobs,

    COALESCE(j.recorded_busy_minutes, 0)
        AS recorded_busy_minutes,

    j.avg_queue_wait_minutes,

    j.avg_delivery_duration_minutes,

    j.avg_job_duration_minutes

FROM factory_warehouse.dim_truck AS t

LEFT JOIN jobs AS j

    ON t.run_id = j.run_id

    AND t.truck_id = j.truck_id;