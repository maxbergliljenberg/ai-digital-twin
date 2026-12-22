import duckdb
import pytest

from src.pipeline.build_factory_operational_analytics import (
    build_operational_analytics,
    validate_operational_analytics
)


@pytest.fixture
def connection():

    with duckdb.connect(":memory:") as connection:

        connection.execute(
            """
            CREATE SCHEMA factory_warehouse;

            CREATE SCHEMA factory_analytics;


            CREATE TABLE factory_warehouse.dim_line (
                run_id VARCHAR,
                line_id VARCHAR,
                line_name VARCHAR,
                role VARCHAR,
                zone VARCHAR
            );


            CREATE TABLE factory_warehouse.dim_day (
                run_id VARCHAR,
                simulation_day INTEGER,
                day_name VARCHAR,
                is_weekend BOOLEAN
            );


            CREATE TABLE factory_warehouse.dim_truck (
                run_id VARCHAR,
                truck_id VARCHAR,
                home_zone VARCHAR,
                capacity_racks INTEGER
            );


            CREATE TABLE
            factory_warehouse.fact_production_events (
                run_id VARCHAR,
                simulation_day INTEGER,
                line_id VARCHAR,
                event_type VARCHAR,
                quantity BIGINT,
                is_final_line BOOLEAN
            );


            CREATE TABLE
            factory_warehouse.fact_transport_events (
                run_id VARCHAR,
                job_id VARCHAR,
                truck_id VARCHAR,
                route_id VARCHAR,
                route_type VARCHAR,
                source_id VARCHAR,
                destination_id VARCHAR,
                material_id VARCHAR,
                quantity BIGINT,
                cross_area_support BOOLEAN,
                event_type VARCHAR,
                time_minutes DOUBLE,
                total_job_duration_minutes DOUBLE
            );


            CREATE TABLE factory_analytics.scenario_kpis (
                run_id VARCHAR,
                finished_products BIGINT,
                transport_jobs_created BIGINT,
                completed_transports BIGINT,
                cross_area_transports BIGINT
            );


            INSERT INTO factory_warehouse.dim_line

            VALUES
                ('RUN_01', 'LINE_01',
                 'Component', 'component', 'AREA_01'),

                ('RUN_01', 'ASSEMBLY_01',
                 'Assembly', 'assembly', 'ASSEMBLY');


            INSERT INTO factory_warehouse.dim_day

            VALUES
                ('RUN_01', 1, 'Monday', FALSE),
                ('RUN_01', 2, 'Tuesday', FALSE);


            INSERT INTO factory_warehouse.dim_truck

            VALUES
                ('RUN_01', 'TRUCK_01', 'AREA_01', 1),
                ('RUN_01', 'TRUCK_02', 'AREA_02', 1);


            INSERT INTO
            factory_warehouse.fact_production_events

            VALUES

                ('RUN_01', 1, 'LINE_01',
                 'production_completed', 20, FALSE),

                ('RUN_01', 1, 'ASSEMBLY_01',
                 'production_completed', 5, TRUE);


            INSERT INTO
            factory_warehouse.fact_transport_events (

                run_id,
                job_id,
                truck_id,
                route_type,
                cross_area_support,
                event_type,
                time_minutes,
                total_job_duration_minutes

            )

            VALUES

                ('RUN_01', 'JOB_01', NULL,
                 'outbound', NULL,
                 'transport_job_created', 2, NULL),

                ('RUN_01', 'JOB_01', 'TRUCK_01',
                 'outbound', TRUE,
                 'transport_started', 5, NULL),

                ('RUN_01', 'JOB_01', 'TRUCK_01',
                 'outbound', TRUE,
                 'transport_completed', 15, NULL),

                ('RUN_01', 'JOB_01', 'TRUCK_01',
                 'outbound', TRUE,
                 'truck_available', 16, 11),

                ('RUN_01', 'JOB_02', NULL,
                 'inbound', NULL,
                 'transport_job_created', 20, NULL);


            INSERT INTO factory_analytics.scenario_kpis

            VALUES ('RUN_01', 5, 2, 1, 1);
            """
        )

        yield connection


def test_daily_production_rows(connection):

    report = build_operational_analytics(connection)

    assert report["daily_line_production"] == 4


def test_zero_production_day(connection):

    build_operational_analytics(connection)

    result = connection.execute(
        """
        SELECT SUM(produced_units)

        FROM factory_analytics.daily_line_production

        WHERE simulation_day = 2
        """
    ).fetchone()[0]

    assert result == 0


def test_transport_job_lifecycle(connection):

    build_operational_analytics(connection)

    result = connection.execute(
        """
        SELECT
            queue_wait_minutes,
            delivery_duration_minutes,
            full_job_duration_minutes

        FROM factory_analytics.transport_jobs

        WHERE job_id = 'JOB_01'
        """
    ).fetchone()

    assert result == (3.0, 10.0, 11.0)


def test_queued_transport_job(connection):

    build_operational_analytics(connection)

    result = connection.execute(
        """
        SELECT job_status

        FROM factory_analytics.transport_jobs

        WHERE job_id = 'JOB_02'
        """
    ).fetchone()[0]

    assert result == "queued"


def test_truck_performance(connection):

    build_operational_analytics(connection)

    result = connection.execute(
        """
        SELECT
            completed_jobs,
            cross_area_jobs,
            recorded_busy_minutes

        FROM factory_analytics.truck_performance

        WHERE truck_id = 'TRUCK_01'
        """
    ).fetchone()

    assert result == (1, 1, 11.0)


def test_unused_truck(connection):

    build_operational_analytics(connection)

    result = connection.execute(
        """
        SELECT
            completed_jobs,
            recorded_busy_minutes

        FROM factory_analytics.truck_performance

        WHERE truck_id = 'TRUCK_02'
        """
    ).fetchone()

    assert result == (0, 0.0)


def test_operational_reconciliation_failure(connection):

    build_operational_analytics(connection)

    connection.execute(
        """
        UPDATE factory_analytics.scenario_kpis

        SET completed_transports = 999
        """
    )

    with pytest.raises(
        ValueError,
        match="Operational KPI reconciliation failed"
    ):

        validate_operational_analytics(connection)


def test_operational_analytics_rebuild(connection):

    first = build_operational_analytics(connection)

    second = build_operational_analytics(connection)

    assert first == second