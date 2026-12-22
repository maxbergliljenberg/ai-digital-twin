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

from src.pipeline.build_factory_dimensions import (
    build_factory_dimensions
)

from src.pipeline.build_factory_facts import (
    build_factory_facts
)


@pytest.fixture
def connection(tmp_path):

    config = {

        "schema_version": 3,

        "simulation": {
            "operating_days": 1,
            "minutes_per_day": 60
        },

        "production_lines": [
            {
                "line_id": "ASSEMBLY_01",
                "name": "Assembly",
                "role": "assembly",
                "zone": "AREA_01",
                "cycle_time_seconds": 180
            }
        ],

        "trucks": [
            {
                "truck_id": "TRUCK_01",
                "home_zone": "AREA_01",
                "capacity_racks": 1
            }
        ],

        "materials": {
            "CAR": {
                "name": "Finished car"
            }
        },

        "locations": {
            "FINISHED_CARS": {
                "zone": "AREA_01",
                "material_id": "CAR",
                "initial_units": 0,
                "capacity_units": None
            }
        }
    }

    result = {

        "duration_minutes": 60,

        "events": [

            {
                "time_minutes": 1,
                "event_type": "material_shortage",
                "line_id": "ASSEMBLY_01"
            },

            {
                "time_minutes": 5,
                "event_type": "production_completed",
                "line_id": "ASSEMBLY_01",
                "location_id": "FINISHED_CARS",
                "material_id": "CAR",
                "quantity": 1,
                "is_final_line": True
            },

            {
                "time_minutes": 10,
                "event_type": "transport_job_created",
                "job_id": "JOB_01"
            },

            {
                "time_minutes": 15,
                "event_type": "transport_completed",
                "job_id": "JOB_01",
                "truck_id": "TRUCK_01",
                "quantity": 1
            },

            {
                "time_minutes": 20,
                "event_type": "supplier_delivery",
                "supplier_id": "SUPPLIER_01",
                "delivery_id": "DELIVERY_01",
                "location_id": "FINISHED_CARS",
                "material_id": "CAR",
                "status": "received",
                "scheduled_quantity": 10,
                "received_quantity": 10
            },

            {
                "time_minutes": 25,
                "event_type": "customer_order",
                "customer_id": "CUSTOMER_01",
                "order_id": "ORDER_01",
                "location_id": "FINISHED_CARS",
                "material_id": "CAR",
                "quantity": 5,
                "delivered_quantity": 4,
                "unfulfilled_quantity": 1
            },

            {
                "time_minutes": 30,
                "event_type": "disruption_started",
                "disruption_id": "STOP_01",
                "resource_type": "line",
                "resource_id": "ASSEMBLY_01",
                "configured_duration_minutes": 10
            },

            {
                "time_minutes": 40,
                "event_type": "unknown_event"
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

        build_factory_staging(connection)

        build_factory_dimensions(connection)

        yield connection


def test_fact_reconciliation(connection):

    report = build_factory_facts(connection)

    assert report["warehouse_events"] == 8

    assert report["staging_events"] == 8


def test_production_fact_dimension_join(connection):

    build_factory_facts(connection)

    result = connection.execute(
        """
        SELECT
            l.cycle_time_seconds,
            f.quantity

        FROM factory_warehouse.fact_production_events AS f

        JOIN factory_warehouse.dim_line AS l

            ON f.run_id = l.run_id
            AND f.line_id = l.line_id

        WHERE f.event_type = 'production_completed'
        """
    ).fetchone()

    assert result == (180.0, 1)


def test_transport_fact(connection):

    build_factory_facts(connection)

    result = connection.execute(
        """
        SELECT
            truck_id,
            quantity

        FROM factory_warehouse.fact_transport_events

        WHERE event_type = 'transport_completed'
        """
    ).fetchone()

    assert result == ("TRUCK_01", 1)


def test_unassigned_transport_job(connection):

    build_factory_facts(connection)

    result = connection.execute(
        """
        SELECT truck_id

        FROM factory_warehouse.fact_transport_events

        WHERE event_type = 'transport_job_created'
        """
    ).fetchone()

    assert result == (None,)


def test_supplier_fact(connection):

    build_factory_facts(connection)

    result = connection.execute(
        """
        SELECT received_quantity

        FROM factory_warehouse.fact_supplier_deliveries
        """
    ).fetchone()

    assert result == (10,)


def test_customer_fact(connection):

    build_factory_facts(connection)

    result = connection.execute(
        """
        SELECT
            ordered_units,
            delivered_units,
            unfulfilled_units

        FROM factory_warehouse.fact_customer_orders
        """
    ).fetchone()

    assert result == (5, 4, 1)


def test_disruption_fact(connection):

    build_factory_facts(connection)

    result = connection.execute(
        """
        SELECT
            resource_id,
            configured_duration_minutes

        FROM factory_warehouse.fact_disruption_events
        """
    ).fetchone()

    assert result == ("ASSEMBLY_01", 10.0)


def test_other_events_preserved(connection):

    report = build_factory_facts(connection)

    assert report[
        "fact_tables"
    ]["fact_other_events"] == 1


def test_fact_idempotency(connection):

    first = build_factory_facts(connection)

    second = build_factory_facts(connection)

    assert first == second