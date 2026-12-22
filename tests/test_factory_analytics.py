import json

import duckdb
import pytest

from src.pipeline.build_factory_analytics import (
    build_factory_analytics,
    validate_scenario_kpis,
    values_match
)


@pytest.fixture
def connection():

    with duckdb.connect(":memory:") as connection:

        connection.execute(
            """
            CREATE SCHEMA factory_warehouse;

            CREATE SCHEMA factory_raw;

            CREATE TABLE factory_warehouse.dim_run (
                run_id VARCHAR,
                scenario_id VARCHAR,
                duration_minutes DOUBLE
            );

            CREATE TABLE factory_raw.runs (
                run_id VARCHAR,
                result_json JSON
            );

            CREATE TABLE
            factory_warehouse.fact_production_events (
                run_id VARCHAR,
                event_type VARCHAR,
                quantity BIGINT,
                is_final_line BOOLEAN
            );

            CREATE TABLE
            factory_warehouse.fact_transport_events (
                run_id VARCHAR,
                job_id VARCHAR,
                event_type VARCHAR,
                cross_area_support BOOLEAN
            );

            CREATE TABLE
            factory_warehouse.fact_supplier_deliveries (
                run_id VARCHAR,
                status VARCHAR,
                scheduled_quantity BIGINT,
                received_quantity BIGINT
            );

            CREATE TABLE
            factory_warehouse.fact_customer_orders (
                run_id VARCHAR,
                ordered_units BIGINT,
                delivered_units BIGINT,
                unfulfilled_units BIGINT
            );


            INSERT INTO factory_warehouse.dim_run

            VALUES
                ('RUN_01', 'reference', 60),
                ('RUN_02', 'inactive', 60);


            INSERT INTO
            factory_warehouse.fact_production_events

            VALUES
                ('RUN_01', 'production_completed', 10, TRUE),
                ('RUN_01', 'production_completed', 40, FALSE),
                ('RUN_01', 'material_shortage', NULL, NULL),
                ('RUN_01', 'output_blocked', NULL, NULL);


            INSERT INTO
            factory_warehouse.fact_transport_events

            VALUES
                ('RUN_01', 'JOB_01', 'transport_job_created', NULL),
                ('RUN_01', 'JOB_01', 'transport_started', TRUE),
                ('RUN_01', 'JOB_01', 'transport_completed', NULL);


            INSERT INTO
            factory_warehouse.fact_supplier_deliveries

            VALUES
                ('RUN_01', 'received', 100, 100),
                ('RUN_01', 'cancelled', 50, 0);


            INSERT INTO
            factory_warehouse.fact_customer_orders

            VALUES
                ('RUN_01', 10, 10, 0),
                ('RUN_01', 10, 5, 5);
            """
        )

        metrics = {
            "finished_products": 10,
            "material_shortage_events": 1,
            "output_blocked_events": 1,
            "transport_jobs_created": 1,
            "completed_transports": 1,
            "cross_area_transports": 1,
            "scheduled_deliveries": 2,
            "cancelled_deliveries": 1,
            "scheduled_material": 150,
            "received_material": 100,
            "customer_orders": 2,
            "ordered_units": 20,
            "delivered_units": 15,
            "unfulfilled_units": 5,
            "fill_rate_pct": 75.0,
            "fulfilled_orders_pct": 50.0
        }

        inactive_metrics = {
            key: 0

            for key in metrics
        }

        inactive_metrics["fill_rate_pct"] = None

        inactive_metrics["fulfilled_orders_pct"] = None

        for run_id, values in [

            ("RUN_01", metrics),

            ("RUN_02", inactive_metrics)

        ]:

            connection.execute(
                """
                INSERT INTO factory_raw.runs

                VALUES (?, CAST(? AS JSON))
                """,
                [
                    run_id,

                    json.dumps({
                        "metrics": values
                    })
                ]
            )

        yield connection


def test_reconcile_kpis(connection):

    report = build_factory_analytics(connection)

    assert report["runs_validated"] == 2

    assert report["kpi_checks"] == 32


def test_finished_products(connection):

    build_factory_analytics(connection)

    result = connection.execute(
        """
        SELECT finished_products

        FROM factory_analytics.scenario_kpis

        WHERE run_id = 'RUN_01'
        """
    ).fetchone()[0]

    assert result == 10


def test_cross_area_transports(connection):

    build_factory_analytics(connection)

    result = connection.execute(
        """
        SELECT
            completed_transports,
            cross_area_transports

        FROM factory_analytics.scenario_kpis

        WHERE run_id = 'RUN_01'
        """
    ).fetchone()

    assert result == (1, 1)


def test_customer_performance(connection):

    build_factory_analytics(connection)

    result = connection.execute(
        """
        SELECT
            fill_rate_pct,
            fulfilled_orders_pct

        FROM factory_analytics.scenario_kpis

        WHERE run_id = 'RUN_01'
        """
    ).fetchone()

    assert result == (75.0, 50.0)


def test_no_customer_orders(connection):

    build_factory_analytics(connection)

    result = connection.execute(
        """
        SELECT
            customer_orders,
            fill_rate_pct,
            fulfilled_orders_pct

        FROM factory_analytics.scenario_kpis

        WHERE run_id = 'RUN_02'
        """
    ).fetchone()

    assert result == (0, None, None)


def test_float_comparison():

    assert values_match(
        96.8888888888,
        96.8888888889
    )


def test_kpi_mismatch(connection):

    build_factory_analytics(connection)

    connection.execute(
        """
        UPDATE factory_warehouse.fact_customer_orders

        SET delivered_units = 0

        WHERE run_id = 'RUN_01'
        """
    )

    with pytest.raises(
        ValueError,
        match="KPI mismatch"
    ):

        validate_scenario_kpis(connection)


def test_rebuild_analytics(connection):

    first = build_factory_analytics(connection)

    second = build_factory_analytics(connection)

    assert first == second