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


@pytest.fixture
def config():

    return {
        "schema_version": 3,

        "simulation": {
            "operating_days": 7,
            "minutes_per_day": 1440
        },

        "production_lines": [
            {
                "line_id": "LINE_01",
                "name": "Component line",
                "role": "component",
                "zone": "AREA_01",
                "cycle_time_seconds": 180
            }
        ],

        "trucks": [
            {
                "truck_id": "TRUCK_01",
                "home_zone": "AREA_01",
                "capacity_racks": 1,
                "allowed_service_zones": [
                    "AREA_01"
                ]
            }
        ],

        "materials": {
            "RAW_A": {
                "name": "Material A"
            }
        },

        "locations": {
            "WAREHOUSE_A": {
                "zone": "WAREHOUSE",
                "material_id": "RAW_A",
                "initial_units": 100,
                "capacity_units": None
            }
        }
    }


@pytest.fixture
def result():

    return {
        "duration_minutes": 10080,

        "events": [],

        "metrics": {
            "finished_products": 0,
            "transport_jobs_created": 0,
            "completed_transports": 0,
            "customer_orders": 0
        }
    }


@pytest.fixture
def connection(tmp_path, config, result):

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

        yield connection


def test_dimension_counts(connection):

    report = build_factory_dimensions(connection)

    assert report["dim_run"] == 1
    assert report["dim_line"] == 1
    assert report["dim_truck"] == 1
    assert report["dim_material"] == 1
    assert report["dim_location"] == 1
    assert report["dim_day"] == 7


def test_line_dimension(connection):

    build_factory_dimensions(connection)

    row = connection.execute(
        """
        SELECT
            line_id,
            cycle_time_seconds

        FROM factory_warehouse.dim_line
        """
    ).fetchone()

    assert row == ("LINE_01", 180.0)


def test_truck_dimension(connection):

    build_factory_dimensions(connection)

    row = connection.execute(
        """
        SELECT
            truck_id,
            capacity_racks

        FROM factory_warehouse.dim_truck
        """
    ).fetchone()

    assert row == ("TRUCK_01", 1)


def test_material_dimension(connection):

    build_factory_dimensions(connection)

    row = connection.execute(
        """
        SELECT
            material_id,
            material_name

        FROM factory_warehouse.dim_material
        """
    ).fetchone()

    assert row == (
        "RAW_A",
        "Material A"
    )


def test_location_dimension(connection):

    build_factory_dimensions(connection)

    row = connection.execute(
        """
        SELECT
            material_id,
            initial_units,
            capacity_units

        FROM factory_warehouse.dim_location
        """
    ).fetchone()

    assert row == (
        "RAW_A",
        100,
        None
    )


def test_weekend_dimension(connection):

    build_factory_dimensions(connection)

    days = connection.execute(
        """
        SELECT day_name

        FROM factory_warehouse.dim_day

        WHERE is_weekend = TRUE

        ORDER BY simulation_day
        """
    ).fetchall()

    assert days == [
        ("Saturday",),
        ("Sunday",)
    ]


def test_dimension_idempotency(connection):

    first = build_factory_dimensions(connection)

    second = build_factory_dimensions(connection)

    assert first == second


def test_run_specific_dimensions(
    connection,
    tmp_path,
    config,
    result
):

    build_factory_dimensions(connection)

    config["production_lines"][0][
        "cycle_time_seconds"
    ] = 240

    export_factory_run(
        config,
        result,
        tmp_path,
        scenario_id="alternative"
    )

    load_factory_runs(
        connection,
        tmp_path
    )

    build_factory_staging(connection)

    report = build_factory_dimensions(connection)

    assert report["dim_run"] == 2

    assert report["dim_line"] == 2

    rows = connection.execute(
        """
        SELECT cycle_time_seconds

        FROM factory_warehouse.dim_line

        ORDER BY cycle_time_seconds
        """
    ).fetchall()

    assert rows == [
        (180.0,),
        (240.0,)
    ]