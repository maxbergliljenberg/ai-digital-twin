import json
import math
import re

from copy import deepcopy

import duckdb

from src.agent.factory_tools import (

    RUN_ID_SCHEMA,

    require_saved_run
)

from src.analytics.factory_diagnostics import (
    diagnose_factory_runs
)

from src.ui.factory_rca_data import (

    load_saved_factory_scenario,

    analyze_saved_factory_scenario
)

from src.ui.factory_optimization_data import (

    load_optimization_scenario,

    optimize_saved_scenario
)

from src.simulation.factory_scenarios import (
    apply_overtime
)

from src.optimization.factory_overtime import (
    evaluate_candidate
)


MAX_AGENT_OVERTIME_HOURS = 8

MAX_CAUSE_CANDIDATES = 8

MAX_REPORT_CHARS = 24000


PRODUCTION_TARGET_SCHEMA = {

    "type": "integer",

    "minimum": 1,

    "maximum": 1000000
}


OVERTIME_SCHEMA = {

    "type": "integer",

    "minimum": 0,

    "maximum": MAX_AGENT_OVERTIME_HOURS
}


FILL_RATE_SCHEMA = {

    "type": "number",

    "minimum": 0,

    "maximum": 100
}


ADVANCED_TOOL_SPECS = {

    "diagnose_simulations": {

        "description":

            "Investigate operational deviations and "
            "potential explanations between two saved simulations.",

        "parameters": {

            "type": "object",

            "properties": {

                "reference_run_id": RUN_ID_SCHEMA,

                "alternative_run_id": RUN_ID_SCHEMA
            },

            "required": [

                "reference_run_id",

                "alternative_run_id"
            ],

            "additionalProperties": False
        }
    },

        "analyze_disruptions": {

        "description": (
            "Inspect configured factory disruptions or "
            "evaluate their simulated consequences. "
            "Use mode='configuration' for questions about "
            "which production line or truck has a stop, "
            "its configured start time and duration, "
            "or cancelled supplier deliveries. "
            "Use mode='counterfactual' to measure what "
            "would happen if disruptions were removed. "
            "Configured stop duration is not necessarily "
            "equal to actual production downtime."
        ),

        "parameters": {

            "type": "object",

            "properties": {

                "run_id": RUN_ID_SCHEMA,

                "mode": {

                    "type": "string",

                    "enum": [

                        "configuration",

                        "counterfactual"
                    ],

                    "description": (
                        "Read configured disruptions "
                        "or evaluate their counterfactual effect."
                    )
                }
            },

            "required": ["run_id"],

            "additionalProperties": False
        }
    },

    "simulate_overtime": {

        "description":

            "Simulate Saturday overtime for all production "
            "lines and trucks in a saved weekly scenario.",

        "parameters": {

            "type": "object",

            "properties": {

                "run_id": RUN_ID_SCHEMA,

                "saturday_hours": OVERTIME_SCHEMA,

                "production_target":
                    PRODUCTION_TARGET_SCHEMA
            },

            "required": [

                "run_id",

                "saturday_hours",

                "production_target"
            ],

            "additionalProperties": False
        }
    },

    "optimize_overtime": {

        "description":

            "Identify the lowest-cost feasible overtime "
            "strategy among evaluated alternatives.",

        "parameters": {

            "type": "object",

            "properties": {

                "run_id": RUN_ID_SCHEMA,

                "affected_line": {

                    "type": "string",

                    "description":
                        "Production line ID"
                },

                "production_target":
                    PRODUCTION_TARGET_SCHEMA,

                "max_saturday_hours":
                    OVERTIME_SCHEMA,

                "minimum_fill_rate_pct":
                    FILL_RATE_SCHEMA
            },

            "required": [

                "run_id",

                "affected_line",

                "production_target",

                "max_saturday_hours"
            ],

            "additionalProperties": False
        }
    }
}


def get_advanced_tool_definitions():

    return [

        {

            "type": "function",

            "function": {

                "name": name,

                **deepcopy(spec)
            }
        }

        for name, spec in ADVANCED_TOOL_SPECS.items()
    ]


def validate_advanced_arguments(
    tool_name,
    arguments
):

    if tool_name not in ADVANCED_TOOL_SPECS:

        raise ValueError(
            "Unknown advanced tool"
        )

    if not isinstance(arguments, dict):

        raise ValueError(
            "Tool arguments must be a dictionary"
        )

    schema = ADVANCED_TOOL_SPECS[
        tool_name
    ]["parameters"]

    properties = schema["properties"]

    if not set(schema["required"]).issubset(
        arguments
    ):

        raise ValueError(
            "Missing required arguments"
        )

    if not set(arguments).issubset(
        properties
    ):

        raise ValueError(
            "Unexpected tool arguments"
        )

    for key, value in arguments.items():

        spec = properties[key]

        expected_type = spec["type"]

        if expected_type == "string":

            if (

                not isinstance(value, str)

                or not value.strip()

                or len(value) > 100

            ):

                raise ValueError(
                    f"Invalid argument: {key}"
                )

            if key.endswith("run_id"):

                if not re.fullmatch(
                    r"[0-9a-f]{32}", value
                ):

                    raise ValueError(
                        f"Invalid run ID: {key}"
                    )

        elif expected_type == "integer":

            if type(value) is not int:

                raise ValueError(
                    f"Expected integer: {key}"
                )

        elif expected_type == "number":

            if (

                not isinstance(value, (int, float))

                or isinstance(value, bool)

                or not math.isfinite(value)

            ):

                raise ValueError(
                    f"Expected finite number: {key}"
                )

        if "enum" in spec:

            if value not in spec["enum"]:

                raise ValueError(
                    f"Invalid argument value: {key}"
                )

        if "minimum" in spec:

            if value < spec["minimum"]:

                raise ValueError(
                    f"Argument outside limits: {key}"
                )

        if "maximum" in spec:

            if value > spec["maximum"]:

                raise ValueError(
                    f"Argument outside limits: {key}"
                )

    if tool_name == "diagnose_simulations":

        if (

            arguments["reference_run_id"]

            == arguments["alternative_run_id"]

        ):

            raise ValueError(
                "Select two different simulation runs"
            )


def simulate_full_factory_overtime(
    scenario,
    saturday_hours,
    production_target
):

    config = scenario["config"]

    expected_duration = (

        config["simulation"]["operating_days"]

        * config["simulation"]["minutes_per_day"]
    )

    if (

        config["simulation"]["operating_days"] != 7

        or scenario["duration_minutes"]
        != expected_duration

    ):

        raise ValueError(
            "Overtime simulation requires a complete week"
        )

    line_ids = [

        line["line_id"]

        for line in config["production_lines"]
    ]

    truck_ids = [

        truck["truck_id"]

        for truck in config["trucks"]
    ]

    alternative = apply_overtime(

        config,

        line_ids=line_ids,

        truck_ids=truck_ids,

        saturday_hours=saturday_hours
    )

    return evaluate_candidate(

        alternative,

        scenario["economics"],

        strategy_id="full_overtime",

        saturday_hours=saturday_hours,

        production_target=production_target,

        minimum_fill_rate_pct=None
    )


def bound_report(report):

    truncated = False

    def limit_lists(value):

        nonlocal truncated

        if isinstance(value, dict):

            return {

                key: limit_lists(item)

                for key, item in value.items()
            }

        if isinstance(value, list):

            if len(value) > 20:

                truncated = True

            return [

                limit_lists(item)

                for item in value[:20]
            ]

        if isinstance(value, str):

            if len(value) > 1500:

                truncated = True

                return value[:1500] + "..."

        return value

    bounded = limit_lists(report)

    omitted_sections = []

    while len(

        json.dumps(
            bounded,
            allow_nan=False
        )

    ) > MAX_REPORT_CHARS:

        if not isinstance(bounded, dict) or not bounded:

            raise ValueError(
                "Advanced tool result exceeds size limit"
            )

        largest = max(

            bounded,

            key=lambda key: len(

                json.dumps(
                    bounded[key]
                )
            )
        )

        bounded.pop(largest)

        omitted_sections.append(largest)

        truncated = True

    return {

        "data": bounded,

        "truncated": truncated,

        "omitted_sections": omitted_sections
    }

def summarize_configured_disruptions(scenario):

    config = scenario["config"]

    disruptions = config.get(
        "disruptions",
        {}
    )

    line_stops = deepcopy(
        disruptions.get("line_stops", [])
    )

    truck_stops = deepcopy(
        disruptions.get("truck_stops", [])
    )

    supplier_cancellations = []

    for supplier in config.get("suppliers", []):

        cancellations = supplier.get(
            "cancelled_deliveries",
            []
        )

        if cancellations:

            supplier_cancellations.append({

                "supplier_id": supplier["supplier_id"],

                "cancelled_deliveries": deepcopy(
                    cancellations
                )
            })

    return {

        "analysis_mode": "configuration",

        "run_id": scenario.get("run_id"),

        "scenario_id": scenario.get("scenario_id"),

        "line_stop_count": len(line_stops),

        "truck_stop_count": len(truck_stops),

        "supplier_cancellation_count": sum(

            len(item["cancelled_deliveries"])

            for item in supplier_cancellations
        ),

        "line_stops": line_stops,

        "truck_stops": truck_stops,

        "supplier_cancellations": supplier_cancellations,

        "interpretation": (
            "These are configured disruptions. "
            "Configured durations do not necessarily equal "
            "actual downtime or lost production."
        )
    }

def execute_advanced_tool(
    database_path,
    tool_name,
    arguments
):

    validate_advanced_arguments(

        tool_name,

        arguments
    )

    with duckdb.connect(

        str(database_path),

        read_only=True

    ) as connection:

        for key, value in arguments.items():

            if key.endswith("run_id"):

                require_saved_run(

                    connection,

                    value
                )

        if tool_name == "diagnose_simulations":

            report = diagnose_factory_runs(

                connection,

                arguments["reference_run_id"],

                arguments["alternative_run_id"]
            )

        elif tool_name == "analyze_disruptions":

            scenario = load_saved_factory_scenario(

                connection,

                arguments["run_id"]
            )

        else:

            scenario = load_optimization_scenario(

                connection,

                arguments["run_id"]
            )

    if tool_name == "analyze_disruptions":

        configured = summarize_configured_disruptions(
            scenario
        )

        mode = arguments.get(
            "mode",
            "counterfactual"
        )

        if mode == "configuration":

            report = configured

        else:

            report = analyze_saved_factory_scenario(
                scenario,
                max_candidates=MAX_CAUSE_CANDIDATES
            )

            report["configured_disruptions"] = configured

    elif tool_name == "simulate_overtime":

        report = simulate_full_factory_overtime(

            scenario,

            saturday_hours=arguments[
                "saturday_hours"
            ],

            production_target=arguments[
                "production_target"
            ]
        )

    elif tool_name == "optimize_overtime":

        optimization = optimize_saved_scenario(

            scenario,

            affected_line=arguments[
                "affected_line"
            ],

            production_target=arguments[
                "production_target"
            ],

            max_saturday_hours=arguments[
                "max_saturday_hours"
            ],

            minimum_fill_rate_pct=arguments.get(
                "minimum_fill_rate_pct"
            )
        )

        comparison = optimization["comparison"]

        ranked = comparison.sort_values(

            ["feasible", "total_activity_cost"],

            ascending=[False, True]
        )

        report = {

            "best_candidate":

                optimization["best_candidate"],

            "evaluated_strategies":

                len(comparison),

            "feasible_strategies":

                int(comparison["feasible"].sum()),

            "alternative_preview":

                json.loads(

                    ranked.head(10).to_json(

                        orient="records",

                        double_precision=15
                    )
                ),

            "preview_truncated":

                len(comparison) > 10
        }

    return {

        "status": "success",

        "tool": tool_name,

        "arguments": arguments,

        "result": bound_report(report)
    }