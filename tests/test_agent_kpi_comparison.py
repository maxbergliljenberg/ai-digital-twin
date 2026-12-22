import duckdb
import pytest

from src.agent.factory_tools import (
    execute_factory_tool,
    validate_tool_arguments
)


REFERENCE_ID = "a" * 32

ALTERNATIVE_ID = "b" * 32

EMPTY_ID = "c" * 32


@pytest.fixture
def database_path(tmp_path):

    path = tmp_path / "kpi_tools.duckdb"

    with duckdb.connect(str(path)) as connection:

        connection.execute("""

            CREATE SCHEMA factory_warehouse;

            CREATE SCHEMA factory_analytics;

            CREATE TABLE factory_warehouse.dim_run (

                run_id VARCHAR
            );

            CREATE TABLE factory_analytics.scenario_kpis (

                run_id VARCHAR,

                finished_products INTEGER,

                completed_transports INTEGER,

                cross_area_transports INTEGER,

                fill_rate_pct DOUBLE
            );
        """)

        connection.executemany(
            """
            INSERT INTO factory_warehouse.dim_run
            VALUES (?)
            """,
            [
                (REFERENCE_ID,),
                (ALTERNATIVE_ID,),
                (EMPTY_ID,)
            ]
        )

        connection.executemany(
            """
            INSERT INTO factory_analytics.scenario_kpis
            VALUES (?, ?, ?, ?, ?)
            """,
            [
                (REFERENCE_ID, 1800, 1092, 172, 100.0),

                (ALTERNATIVE_ID, 1724, 1048, 167, 96.5),

                (EMPTY_ID, 0, 0, 0, None)
            ]
        )

    return path


def test_specific_kpi(database_path):

    result = execute_factory_tool(
        database_path,
        "get_scenario_kpis",
        {
            "run_id": REFERENCE_ID,
            "metric": "cross_area_transports"
        }
    )

    row = result["result"]["rows"][0]

    assert row["cross_area_transports"] == 172

    assert "completed_transports" not in row


def test_metric_comparison_direction(database_path):

    result = execute_factory_tool(
        database_path,
        "compare_simulations",
        {
            "reference_run_id": REFERENCE_ID,

            "alternative_run_id": ALTERNATIVE_ID,

            "metric": "finished_products"
        }
    )

    row = result["result"]["rows"][0]

    assert row["reference"] == 1800

    assert row["alternative"] == 1724

    assert row["difference"] == -76


def test_percentage_point_comparison(database_path):

    result = execute_factory_tool(
        database_path,
        "compare_simulations",
        {
            "reference_run_id": REFERENCE_ID,

            "alternative_run_id": ALTERNATIVE_ID,

            "metric": "fill_rate_pct"
        }
    )

    row = result["result"]["rows"][0]

    assert row["difference"] == -3.5

    assert row["difference_unit"] == "percentage_points"


def test_missing_metric_value(database_path):

    result = execute_factory_tool(
        database_path,
        "compare_simulations",
        {
            "reference_run_id": REFERENCE_ID,

            "alternative_run_id": EMPTY_ID,

            "metric": "fill_rate_pct"
        }
    )

    row = result["result"]["rows"][0]

    assert row["alternative"] is None

    assert row["difference"] is None


@pytest.mark.parametrize(
    "metric",
    [
        "unknown_metric",
        "finished_products; DROP TABLE example"
    ]
)
def test_invalid_metric(metric):

    with pytest.raises(
        ValueError,
        match="Invalid KPI metric"
    ):

        validate_tool_arguments(
            "get_scenario_kpis",
            {
                "run_id": REFERENCE_ID,
                "metric": metric
            }
        )