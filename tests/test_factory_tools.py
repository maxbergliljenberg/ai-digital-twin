import duckdb
import pytest

from src.agent.factory_tools import (

    execute_factory_tool,

    validate_tool_arguments,

    get_tool_definitions,

    dataframe_result,

    MAX_ROWS
)

import pandas as pd


RUN_ID = "a" * 32


@pytest.fixture
def database_path(tmp_path):

    path = tmp_path / "test.duckdb"

    with duckdb.connect(str(path)) as connection:

        connection.execute(
            """
            CREATE SCHEMA factory_warehouse;

            CREATE SCHEMA factory_analytics;

            CREATE TABLE factory_warehouse.dim_run (

                run_id VARCHAR,

                scenario_id VARCHAR,

                created_at_utc TIMESTAMP
            );

            CREATE TABLE factory_analytics.scenario_kpis (

                run_id VARCHAR,

                finished_products BIGINT,

                fill_rate_pct DOUBLE
            );

            CREATE TABLE factory_analytics.transport_jobs (

                run_id VARCHAR,

                job_status VARCHAR
            );
            """
        )

        connection.execute(

            """
            INSERT INTO factory_warehouse.dim_run

            VALUES (

                ?,

                'reference',

                CURRENT_TIMESTAMP
            )
            """,

            [RUN_ID]
        )

        connection.execute(

            """
            INSERT INTO factory_analytics.scenario_kpis

            VALUES (?, 1800, 100.0)
            """,

            [RUN_ID]
        )

        connection.execute(

            """
            INSERT INTO factory_analytics.transport_jobs

            VALUES

                (?, 'completed'),

                (?, 'completed'),

                (?, 'queued')
            """,

            [RUN_ID, RUN_ID, RUN_ID]
        )

    return path


def test_tool_definitions():

    definitions = get_tool_definitions()

    assert len(definitions) == 6

    assert all(

        tool["type"] == "function"

        for tool in definitions
    )


def test_list_simulations(database_path):

    response = execute_factory_tool(

        database_path,

        "list_simulations",

        {}
    )

    assert response["status"] == "success"

    assert response["result"][
        "returned_rows"
    ] == 1


def test_get_scenario_kpis(database_path):

    response = execute_factory_tool(

        database_path,

        "get_scenario_kpis",

        {"run_id": RUN_ID}
    )

    row = response["result"]["rows"][0]

    assert row["finished_products"] == 1800


def test_transport_status(database_path):

    response = execute_factory_tool(

        database_path,

        "get_transport_status",

        {"run_id": RUN_ID}
    )

    counts = {

        row["job_status"]: row["jobs"]

        for row in response["result"]["rows"]
    }

    assert counts == {

        "completed": 2,

        "queued": 1
    }


def test_unknown_tool_rejected():

    with pytest.raises(

        ValueError,

        match="Unknown tool"

    ):

        validate_tool_arguments(

            "delete_database",

            {}
        )


def test_unexpected_argument_rejected():

    with pytest.raises(

        ValueError,

        match="Unexpected tool arguments"

    ):

        validate_tool_arguments(

            "list_simulations",

            {"sql": "SELECT 1"}
        )


def test_invalid_run_id_rejected():

    with pytest.raises(

        ValueError,

        match="Invalid run ID"

    ):

        validate_tool_arguments(

            "get_scenario_kpis",

            {"run_id": "invalid"}
        )


def test_missing_run(database_path):

    with pytest.raises(

        ValueError,

        match="Simulation run not found"

    ):

        execute_factory_tool(

            database_path,

            "get_scenario_kpis",

            {"run_id": "b" * 32}
        )


def test_result_limit():

    frame = pd.DataFrame({

        "quantity": range(MAX_ROWS + 10)
    })

    result = dataframe_result(frame)

    assert result["returned_rows"] == MAX_ROWS

    assert result["truncated"] is True


def test_missing_value_serialization():

    frame = pd.DataFrame({

        "fill_rate_pct": [float("nan")]
    })

    result = dataframe_result(frame)

    assert result["rows"][0][
        "fill_rate_pct"
    ] is None