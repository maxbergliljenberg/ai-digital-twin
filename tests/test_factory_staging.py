import duckdb
import pytest

from src.pipeline.export_factory_run import (
    export_factory_run
)

from src.pipeline.load_factory_raw import (
    load_factory_runs
)

from src.pipeline.transform_factory_staging import (
    build_factory_staging
)


@pytest.fixture
def connection(tmp_path):

    config = {
        "schema_version": 3,
        "simulation": {
            "operating_days": 2,
            "minutes_per_day": 60
        }
    }

    result = {
        "duration_minutes": 120,

        "events": [

            {
                "time_minutes": 0,
                "event_type": "supplier_delivery",
                "supplier_id": "SUPPLIER_01",
                "scheduled_quantity": 100,
                "received_quantity": 100,
                "status": "received"
            },

            {
                "time_minutes": 60,
                "event_type": "production_completed",
                "line_id": "ASSEMBLY_01",
                "quantity": 1,
                "is_final_line": True
            },

            {
                "time_minutes": 60,
                "event_type": "transport_job_created",
                "job_id": "JOB_01"
            },

            {
                "time_minutes": 60.5,
                "event_type": "transport_completed",
                "job_id": "JOB_01",
                "truck_id": "TRUCK_01",
                "quantity": 10,
                "cross_area_support": True
            },

            {
                "time_minutes": 120,
                "event_type": "customer_order",
                "quantity": 5,
                "delivered_quantity": 4,
                "unfulfilled_quantity": 1
            },

            {
                "time_minutes": 120,
                "event_type": "disruption_started",
                "resource_type": "line",
                "resource_id": "LINE_01",
                "configured_duration_minutes": 30
            },

            {
                "time_minutes": 120,
                "event_type": "new_event_type"
            }
        ],

        "metrics": {
            "finished_products": 1,
            "transport_jobs_created": 1,
            "completed_transports": 1,
            "customer_orders": 1
        }
    }

    export_factory_run(
        config,
        result,
        tmp_path
    )

    with duckdb.connect(":memory:") as connection:

        load_factory_runs(
            connection,
            tmp_path
        )

        yield connection


def test_staging_reconciliation(connection):

    report = build_factory_staging(connection)

    assert report["raw_events"] == 7

    assert report["staging_events"] == 7

    assert report["categorized_events"] == 7


def test_production_transformation(connection):

    build_factory_staging(connection)

    result = connection.execute(
        """
        SELECT
            line_id,
            quantity,
            is_final_line,
            simulation_day

        FROM factory_staging.production_events
        """
    ).fetchone()

    assert result == (
        "ASSEMBLY_01", 1, True, 1
    )


def test_transport_transformation(connection):

    build_factory_staging(connection)

    result = connection.execute(
        """
        SELECT
            truck_id,
            quantity,
            cross_area_support,
            simulation_day

        FROM factory_staging.transport_events

        WHERE event_type = 'transport_completed'
        """
    ).fetchone()

    assert result == (
        "TRUCK_01", 10, True, 2
    )


def test_supplier_transformation(connection):

    build_factory_staging(connection)

    result = connection.execute(
        """
        SELECT
            scheduled_quantity,
            received_quantity,
            status

        FROM factory_staging.supplier_deliveries
        """
    ).fetchone()

    assert result == (
        100, 100, "received"
    )


def test_customer_transformation(connection):

    build_factory_staging(connection)

    result = connection.execute(
        """
        SELECT
            ordered_units,
            delivered_units,
            unfulfilled_units

        FROM factory_staging.customer_orders
        """
    ).fetchone()

    assert result == (5, 4, 1)


def test_disruption_transformation(connection):

    build_factory_staging(connection)

    result = connection.execute(
        """
        SELECT
            resource_type,
            resource_id,
            configured_duration_minutes

        FROM factory_staging.disruption_events
        """
    ).fetchone()

    assert result == (
        "line", "LINE_01", 30.0
    )


def test_unknown_event_preserved(connection):

    report = build_factory_staging(connection)

    assert report[
        "event_categories"
    ]["other_events"] == 1


def test_rebuild_staging(connection):

    first = build_factory_staging(connection)

    second = build_factory_staging(connection)

    assert first == second