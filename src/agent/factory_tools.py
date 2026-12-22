import json
import re

from copy import deepcopy
from pathlib import Path

import duckdb

from src.ui.factory_history_data import (
    compare_factory_runs
)


MAX_ROWS = 200


RUN_ID_SCHEMA = {

    "type": "string",

    "description": (
        "Unique simulation run ID returned "
        "by list_simulations."
    )
}

KPI_METRICS = [

    "finished_products",

    "material_shortage_events",

    "output_blocked_events",

    "transport_jobs_created",

    "completed_transports",

    "cross_area_transports",

    "scheduled_deliveries",

    "cancelled_deliveries",

    "scheduled_material",

    "received_material",

    "customer_orders",

    "ordered_units",

    "delivered_units",

    "unfulfilled_units",

    "fill_rate_pct",

    "fulfilled_orders_pct"
]


KPI_METRIC_SCHEMA = {

    "type": "string",

    "enum": KPI_METRICS,

    "description": (
        "Exact operational KPI to retrieve or compare."
    )
}


def require_kpi_metric(metric):

    if (
        not isinstance(metric, str)
        or metric not in KPI_METRICS
    ):

        raise ValueError("Invalid KPI metric")

    return metric

TOOL_SPECS = {

    "list_simulations": {

        "description":

            "List available saved factory simulations.",

        "parameters": {

            "type": "object",

            "properties": {},

            "required": [],

            "additionalProperties": False
        }
    },

        "get_scenario_kpis": {

        "description": (
            "Retrieve verified whole-factory KPIs "
            "for a saved simulation. "
            "Specify metric for one exact KPI. "
            "cross_area_transports is a subset of "
            "completed_transports, not the same metric. "
            "Use cancelled_deliveries for cancelled "
            "supplier deliveries. "
            "For individual trucks use get_truck_performance."
        ),

        "parameters": {

            "type": "object",

            "properties": {

                "run_id": RUN_ID_SCHEMA,

                "metric": KPI_METRIC_SCHEMA
            },

            "required": ["run_id"],

            "additionalProperties": False
        }
    },

    "compare_simulations": {

        "description": (
            "Compare operational KPIs between a reference "
            "and alternative simulation. "
            "For a specific numerical comparison, "
            "always specify metric. "
            "The returned difference is alternative "
            "minus reference. "
            "Differences in percentage KPIs are "
            "percentage-point changes."
        ),

        "parameters": {

            "type": "object",

            "properties": {

                "reference_run_id": RUN_ID_SCHEMA,

                "alternative_run_id": RUN_ID_SCHEMA,

                "metric": KPI_METRIC_SCHEMA
            },

            "required": [

                "reference_run_id",

                "alternative_run_id"
            ],

            "additionalProperties": False
        }
    },

      "get_daily_production": {

        "description": (
            "Retrieve production quantities, material shortages "
            "and output blocking. "
            "Use simulation_day to filter a specific day. "
            "Use line_id to filter a specific production line. "
            "For daily finished-product totals use aggregation='day'. "
            "For total production or blocking events across the "
            "selected period per line use aggregation='line'. "
            "Use aggregation='detail' for individual day-line rows. "
            "Produced units and finished products are different KPIs."
        ),

        "parameters": {

            "type": "object",

            "properties": {

                "run_id": RUN_ID_SCHEMA,

                "simulation_day": {

                    "type": "integer",

                    "minimum": 1,

                    "description": (
                        "Filter to one simulation day. "
                        "Day 1 is Monday."
                    )
                },

                "line_id": {

                    "type": "string",

                    "description": (
                        "Exact configured production line ID, "
                        "for example LINE_01 or ASSEMBLY_01."
                    )
                },

                "aggregation": {

                    "type": "string",

                    "enum": ["detail", "day", "line"],

                    "description": (
                        "detail: individual day-line records; "
                        "day: daily totals; "
                        "line: totals per production line "
                        "across the selected period."
                    )
                }
            },

            "required": ["run_id"],

            "additionalProperties": False
        }
    },

    "get_truck_performance": {

        "description": (
            "Retrieve completed_jobs, recorded busy minutes "
            "and waiting times for individual trucks. "
            "Use truck_id when the question concerns "
            "one specific truck. "
            "Do not confuse individual truck performance "
            "with total factory transports."
        ),

        "parameters": {

            "type": "object",

            "properties": {

                "run_id": RUN_ID_SCHEMA,

                "truck_id": {

                    "type": "string",

                    "description": (
                        "Exact configured truck ID, "
                        "for example TRUCK_01."
                    )
                }
            },

            "required": ["run_id"],

            "additionalProperties": False
        }
    },

    "get_transport_status": {

        "description":

            "Retrieve the number of completed, queued "
            "and ongoing transport jobs.",

        "parameters": {

            "type": "object",

            "properties": {
                "run_id": RUN_ID_SCHEMA
            },

            "required": ["run_id"],

            "additionalProperties": False
        }
    }
}


def get_tool_definitions():

    return [

        {

            "type": "function",

            "function": {

                "name": name,

                **deepcopy(spec)
            }
        }

        for name, spec in TOOL_SPECS.items()
    ]


def validate_tool_arguments(
    tool_name,
    arguments
):

    if tool_name not in TOOL_SPECS:

        raise ValueError(
            f"Unknown tool: {tool_name}"
        )

    if not isinstance(arguments, dict):

        raise ValueError(
            "Tool arguments must be a dictionary"
        )

    spec = TOOL_SPECS[
        tool_name
    ]["parameters"]

    allowed = set(
        spec["properties"]
    )

    required = set(
        spec["required"]
    )

    provided = set(arguments)

    if not required.issubset(provided):

        raise ValueError(
            "Missing required tool arguments"
        )

    if not provided.issubset(allowed):

        raise ValueError(
            "Unexpected tool arguments"
        )

    for key, value in arguments.items():

        if key in {
            "run_id",
            "reference_run_id",
            "alternative_run_id"
        }:

            if (
                not isinstance(value, str)
                or not re.fullmatch(
                    r"[0-9a-f]{32}",
                    value
                )
            ):

                raise ValueError(
                    f"Invalid run ID: {key}"
                )

        elif key in {"line_id", "truck_id"}:

            if (
                not isinstance(value, str)
                or not value.strip()
                or len(value) > 256
            ):

                raise ValueError(
                    f"Invalid resource ID: {key}"
                )

        elif key == "simulation_day":

            if (
                type(value) is not int
                or not 1 <= value <= 2147483647
            ):

                raise ValueError(
                    "Invalid simulation day"
                )

        elif key == "metric":

            require_kpi_metric(value)

        elif key == "aggregation":

            if (
                not isinstance(value, str)
                or value not in {
                    "detail",
                    "day",
                    "line"
                }
            ):

                raise ValueError(
                    "Invalid production aggregation"
                )

    if tool_name == "compare_simulations":

        if (

            arguments["reference_run_id"]

            == arguments["alternative_run_id"]
        ):

            raise ValueError(
                "Select two different simulation runs"
            )


def dataframe_result(frame):

    truncated = len(frame) > MAX_ROWS

    bounded = frame.head(MAX_ROWS)

    records = json.loads(

        bounded.to_json(

            orient="records",

            date_format="iso",

            double_precision=15
        )
    )

    return {

        "returned_rows": len(records),

        "truncated": truncated,

        "rows": records
    }


def read_query(
    connection,
    sql,
    parameters=None
):

    frame = connection.execute(

        sql + f"\nLIMIT {MAX_ROWS + 1}",

        parameters or []

    ).df()

    return dataframe_result(
        frame
    )


def require_saved_run(
    connection,
    run_id
):

    exists = connection.execute(
        """
        SELECT COUNT(*)

        FROM factory_warehouse.dim_run

        WHERE run_id = ?
        """,
        [run_id]
    ).fetchone()[0]

    if exists != 1:

        raise ValueError(
            "Simulation run not found"
        )

def read_production_data(connection, arguments):

    filters = ["run_id = ?"]

    parameters = [arguments["run_id"]]

    if "simulation_day" in arguments:

        filters.append("simulation_day = ?")

        parameters.append(
            arguments["simulation_day"]
        )

    if "line_id" in arguments:

        filters.append("line_id = ?")

        parameters.append(
            arguments["line_id"]
        )

    where_clause = " AND ".join(filters)

    aggregation = arguments.get(
        "aggregation",
        "detail"
    )

    if aggregation == "line":

        sql = f"""
            SELECT
                run_id,
                line_id,
                line_name,
                role,
                zone,

                SUM(produced_units)
                    AS produced_units,

                SUM(finished_products)
                    AS finished_products,

                SUM(material_shortage_events)
                    AS material_shortage_events,

                SUM(output_blocked_events)
                    AS output_blocked_events

            FROM factory_analytics.daily_line_production

            WHERE {where_clause}

            GROUP BY
                run_id,
                line_id,
                line_name,
                role,
                zone

            ORDER BY line_id
        """

    elif aggregation == "day":

        produced_column = ""

        if "line_id" in arguments:

            produced_column = """
                SUM(produced_units) AS produced_units,
            """

        sql = f"""
            SELECT
                run_id,
                simulation_day,
                day_name,
                is_weekend,

                {produced_column}

                SUM(finished_products)
                    AS finished_products,

                SUM(material_shortage_events)
                    AS material_shortage_events,

                SUM(output_blocked_events)
                    AS output_blocked_events

            FROM factory_analytics.daily_line_production

            WHERE {where_clause}

            GROUP BY
                run_id,
                simulation_day,
                day_name,
                is_weekend

            ORDER BY simulation_day
        """

    else:

        sql = f"""
            SELECT *

            FROM factory_analytics.daily_line_production

            WHERE {where_clause}

            ORDER BY simulation_day, line_id
        """

    result = read_query(
        connection,
        sql,
        parameters
    )

    if result["returned_rows"] == 0:

        raise ValueError(
            "No production data for requested day or line"
        )

    return result


def read_truck_data(connection, arguments):

    filters = ["run_id = ?"]

    parameters = [arguments["run_id"]]

    if "truck_id" in arguments:

        filters.append("truck_id = ?")

        parameters.append(
            arguments["truck_id"]
        )

    where_clause = " AND ".join(filters)

    result = read_query(

        connection,

        f"""
            SELECT *

            FROM factory_analytics.truck_performance

            WHERE {where_clause}

            ORDER BY truck_id
        """,

        parameters
    )

    if result["returned_rows"] == 0:

        raise ValueError(
            "No performance data for requested truck"
        )

    return result

def read_scenario_kpis(connection, arguments):

    columns = "*"

    if "metric" in arguments:

        metric = require_kpi_metric(
            arguments["metric"]
        )

        columns = f"run_id, {metric}"

    result = read_query(

        connection,

        f"""
            SELECT {columns}

            FROM factory_analytics.scenario_kpis

            WHERE run_id = ?
        """,

        [arguments["run_id"]]
    )

    if result["returned_rows"] == 0:

        raise ValueError("Scenario KPI data not found")

    return result


def read_scenario_comparison(connection, arguments):

    reference_id = arguments["reference_run_id"]

    alternative_id = arguments["alternative_run_id"]

    if "metric" not in arguments:

        history = connection.execute(

            """
            SELECT *

            FROM factory_analytics.scenario_kpis

            WHERE run_id IN (?, ?)
            """,

            [reference_id, alternative_id]

        ).df()

        comparison = compare_factory_runs(
            history,
            reference_id,
            alternative_id
        )

        return dataframe_result(comparison)

    metric = require_kpi_metric(
        arguments["metric"]
    )

    difference_unit = (

        "percentage_points"

        if metric.endswith("_pct")

        else "count"
    )

    result = read_query(

        connection,

        f"""
            SELECT

                ? AS metric,

                reference.run_id AS reference_run_id,

                alternative.run_id AS alternative_run_id,

                reference.{metric} AS reference,

                alternative.{metric} AS alternative,

                alternative.{metric}
                    - reference.{metric} AS difference,

                ? AS difference_unit

            FROM factory_analytics.scenario_kpis
                AS reference

            CROSS JOIN factory_analytics.scenario_kpis
                AS alternative

            WHERE reference.run_id = ?

              AND alternative.run_id = ?
        """,

        [
            metric,

            difference_unit,

            reference_id,

            alternative_id
        ]
    )

    if result["returned_rows"] != 1:

        raise ValueError("Scenario comparison data not found")

    return result

def execute_factory_tool(
    database_path,
    tool_name,
    arguments
):

    validate_tool_arguments(

        tool_name,

        arguments
    )

    with duckdb.connect(

        str(database_path),

        read_only=True

    ) as connection:

        for key, value in arguments.items():

            if key in {
                "run_id",
                "reference_run_id",
                "alternative_run_id"
            }:

                require_saved_run(
                    connection,
                    value
                )

        if tool_name == "list_simulations":

            result = read_query(

                connection,

                """
                SELECT

                    r.run_id,

                    r.scenario_id,

                    r.created_at_utc,

                    k.finished_products,

                    k.fill_rate_pct

                FROM factory_warehouse.dim_run AS r

                JOIN factory_analytics.scenario_kpis AS k

                    ON r.run_id = k.run_id

                ORDER BY

                    r.created_at_utc DESC,

                    r.run_id
                """
            )

        elif tool_name == "get_scenario_kpis":

            result = read_scenario_kpis(
                connection,
                arguments
            )

        elif tool_name == "compare_simulations":

            result = read_scenario_comparison(
                connection,
                arguments
            )

        elif tool_name == "get_daily_production":

            result = read_production_data(
                connection,
                arguments
            )

        elif tool_name == "get_truck_performance":

            result = read_truck_data(
                connection,
                arguments
            )

        elif tool_name == "get_transport_status":

            result = read_query(

                connection,

                """
                SELECT

                    job_status,

                    COUNT(*) AS jobs

                FROM factory_analytics.transport_jobs

                WHERE run_id = ?

                GROUP BY job_status

                ORDER BY job_status
                """,

                [arguments["run_id"]]
            )

    return {

        "status": "success",

        "tool": tool_name,

        "arguments": arguments,

        "result": result
    }


if __name__ == "__main__":

    project_root = Path(
        __file__
    ).resolve().parents[2]

    database_path = (

        project_root

        / "data"

        / "factory"

        / "factory_twin.duckdb"
    )

    print("Available AI agent tools:")

    for tool in get_tool_definitions():

        print(

            "-",

            tool["function"]["name"]
        )

    simulations = execute_factory_tool(

        database_path,

        "list_simulations",

        {}
    )

    print("\nSaved simulations:")

    print(

        json.dumps(

            simulations,

            indent=2
        )
    )

    rows = simulations["result"]["rows"]

    if rows:

        kpis = execute_factory_tool(

            database_path,

            "get_scenario_kpis",

            {

                "run_id":
                    rows[0]["run_id"]
            }
        )

        print("\nLatest simulation KPIs:")

        print(

            json.dumps(

                kpis,

                indent=2
            )
        )