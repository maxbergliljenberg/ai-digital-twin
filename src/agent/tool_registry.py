import json

from pathlib import Path

from src.agent.factory_tools import (

    TOOL_SPECS,

    get_tool_definitions,

    execute_factory_tool
)

from src.agent.factory_advanced_tools import (

    ADVANCED_TOOL_SPECS,

    get_advanced_tool_definitions,

    execute_advanced_tool
)


def get_all_tool_definitions():

    return (

        get_tool_definitions()

        + get_advanced_tool_definitions()
    )


def execute_tool(
    database_path,
    tool_name,
    arguments
):

    if tool_name in TOOL_SPECS:

        return execute_factory_tool(

            database_path,

            tool_name,

            arguments
        )

    if tool_name in ADVANCED_TOOL_SPECS:

        return execute_advanced_tool(

            database_path,

            tool_name,

            arguments
        )

    raise ValueError(

        f"Unknown registered tool: {tool_name}"
    )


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

    definitions = get_all_tool_definitions()

    print(
        f"Registered tools: {len(definitions)}"
    )

    for tool in definitions:

        print(

            "-",

            tool["function"]["name"]
        )

    response = execute_tool(

        database_path,

        "list_simulations",

        {}
    )

    rows = response["result"]["rows"]

    disruption_runs = [

        row

        for row in rows

        if row["scenario_id"] == "disruption_test"
    ]

    if disruption_runs:

        run_id = disruption_runs[0]["run_id"]

        result = execute_tool(

            database_path,

            "simulate_overtime",

            {

                "run_id": run_id,

                "saturday_hours": 6,

                "production_target": 1800
            }
        )

        print("\nOvertime simulation result:")

        print(

            json.dumps(

                result,

                indent=2
            )
        )