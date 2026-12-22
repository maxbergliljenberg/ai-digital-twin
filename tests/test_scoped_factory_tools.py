import duckdb
import pytest

from src.agent.factory_tools import (
    execute_factory_tool,
    validate_tool_arguments
)


RUN_ID = "a" * 32


@pytest.fixture
def database_path(tmp_path):

    path = tmp_path / "scoped_tools.duckdb"

    with duckdb.connect(str(path)) as connection:

        connection.execute("""
            CREATE SCHEMA factory_warehouse;

            CREATE SCHEMA factory_analytics;

            CREATE TABLE factory_warehouse.dim_run (
                run_id VARCHAR
            );

            CREATE TABLE
                factory_analytics.daily_line_production (

                run_id VARCHAR,

                simulation_day INTEGER,

                day_name VARCHAR,

                is_weekend BOOLEAN,

                line_id VARCHAR,

                line_name VARCHAR,

                role VARCHAR,

                zone VARCHAR,

                produced_units INTEGER,

                finished_products INTEGER,

                material_shortage_events INTEGER,

                output_blocked_events INTEGER
            );

            CREATE TABLE
                factory_analytics.truck_performance (

                run_id VARCHAR,

                truck_id VARCHAR,

                completed_jobs INTEGER
            );
        """)

        connection.execute(
            """
            INSERT INTO factory_warehouse.dim_run
            VALUES (?)
            """,
            [RUN_ID]
        )

        connection.executemany(
            """
            INSERT INTO
                factory_analytics.daily_line_production

            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    RUN_ID, 1, "Monday", False,
                    "LINE_01", "Line 1", "component",
                    "AREA_01", 10, 0, 0, 3
                ),
                (
                    RUN_ID, 2, "Tuesday", False,
                    "LINE_01", "Line 1", "component",
                    "AREA_01", 20, 0, 0, 4
                ),
                (
                    RUN_ID, 1, "Monday", False,
                    "ASSEMBLY_01", "Assembly", "assembly",
                    "ASSEMBLY", 8, 8, 0, 0
                ),
                (
                    RUN_ID, 2, "Tuesday", False,
                    "ASSEMBLY_01", "Assembly", "assembly",
                    "ASSEMBLY", 12, 12, 0, 0
                )
            ]
        )

        connection.executemany(
            """
            INSERT INTO
                factory_analytics.truck_performance

            VALUES (?, ?, ?)
            """,
            [
                (RUN_ID, "TRUCK_01", 5),
                (RUN_ID, "TRUCK_02", 7)
            ]
        )

    return path


def test_line_summary(database_path):

    result = execute_factory_tool(
        database_path,
        "get_daily_production",
        {
            "run_id": RUN_ID,
            "line_id": "LINE_01",
            "aggregation": "line"
        }
    )

    rows = result["result"]["rows"]

    assert len(rows) == 1

    assert rows[0]["produced_units"] == 30

    assert rows[0]["output_blocked_events"] == 7


def test_daily_finished_products(database_path):

    result = execute_factory_tool(
        database_path,
        "get_daily_production",
        {
            "run_id": RUN_ID,
            "simulation_day": 2,
            "aggregation": "day"
        }
    )

    rows = result["result"]["rows"]

    assert len(rows) == 1

    assert rows[0]["finished_products"] == 12

    assert "produced_units" not in rows[0]


def test_filtered_production_detail(database_path):

    result = execute_factory_tool(
        database_path,
        "get_daily_production",
        {
            "run_id": RUN_ID,
            "simulation_day": 2,
            "line_id": "LINE_01"
        }
    )

    rows = result["result"]["rows"]

    assert len(rows) == 1

    assert rows[0]["produced_units"] == 20


def test_filtered_truck(database_path):

    result = execute_factory_tool(
        database_path,
        "get_truck_performance",
        {
            "run_id": RUN_ID,
            "truck_id": "TRUCK_02"
        }
    )

    rows = result["result"]["rows"]

    assert len(rows) == 1

    assert rows[0]["completed_jobs"] == 7


@pytest.mark.parametrize(
    "arguments",
    [
        {"simulation_day": 0},
        {"simulation_day": True},
        {"aggregation": "unknown"},
        {"line_id": ""}
    ]
)
def test_invalid_production_filters(arguments):

    with pytest.raises(ValueError):

        validate_tool_arguments(
            "get_daily_production",
            {
                "run_id": RUN_ID,
                **arguments
            }
        )


def test_unknown_line(database_path):

    with pytest.raises(
        ValueError,
        match="No production data"
    ):

        execute_factory_tool(
            database_path,
            "get_daily_production",
            {
                "run_id": RUN_ID,
                "line_id": "UNKNOWN_LINE"
            }
        )