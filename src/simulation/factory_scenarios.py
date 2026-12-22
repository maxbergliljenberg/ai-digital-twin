from copy import deepcopy
from pathlib import Path
from math import ceil

import pandas as pd

from src.simulation.factory_engine import (
    load_factory_config,
    run_factory
)

from src.simulation.factory_validation import (
    require,
    positive_integer,
    non_negative_number
)

from src.simulation.factory_disruptions import (
    validate_disruptions
)

from src.simulation.work_calendar import (
    resource_work_intervals,
    business_work_intervals
)


def create_reference(config):

    reference = deepcopy(config)

    reference.setdefault("calendar", {}).update({
        "saturday_hours": 0,
        "sunday_hours": 0
    })

    reference["disruptions"] = {
        "line_stops": [],
        "truck_stops": []
    }

    for line in reference["production_lines"]:

        line.pop("overtime", None)

    for truck in reference["trucks"]:

        truck.pop("overtime", None)

    for supplier in reference.get("suppliers", []):

        supplier["cancelled_deliveries"] = []

    return reference


def apply_overtime(
    config,
    line_ids,
    truck_ids,
    saturday_hours=8,
    sunday_hours=0
):

    scenario = deepcopy(config)

    for hours in (saturday_hours, sunday_hours):

        require(
            non_negative_number(hours)
            and hours <= 24,
            "Invalid overtime hours"
        )

    available_lines = {
        line["line_id"]
        for line in scenario["production_lines"]
    }

    available_trucks = {
        truck["truck_id"]
        for truck in scenario["trucks"]
    }

    require(
        set(line_ids).issubset(available_lines),
        "Unknown overtime production line"
    )

    require(
        set(truck_ids).issubset(available_trucks),
        "Unknown overtime truck"
    )

    for line in scenario["production_lines"]:

        if line["line_id"] in line_ids:

            line["overtime"] = {
                "saturday_hours": saturday_hours,
                "sunday_hours": sunday_hours
            }

    for truck in scenario["trucks"]:

        if truck["truck_id"] in truck_ids:

            truck["overtime"] = {
                "saturday_hours": saturday_hours,
                "sunday_hours": sunday_hours
            }

    return scenario


def build_factory_scenarios(
    config,
    affected_line="LINE_02",
    start_minutes=1440,
    stop_duration_minutes=480,
    overtime_hours=8
):

    reference = create_reference(config)

    disruption = deepcopy(reference)

    disruption["disruptions"]["line_stops"] = [
        {
            "disruption_id": "STOP_01",
            "line_id": affected_line,
            "start_minutes": start_minutes,
            "duration_minutes": stop_duration_minutes
        }
    ]

    validate_disruptions(disruption)

    line_overtime = apply_overtime(
        disruption,
        line_ids=[affected_line],
        truck_ids=[],
        saturday_hours=overtime_hours
    )

    all_line_ids = [
        line["line_id"]
        for line in disruption["production_lines"]
    ]

    all_truck_ids = [
        truck["truck_id"]
        for truck in disruption["trucks"]
    ]

    factory_overtime = apply_overtime(
        disruption,
        line_ids=all_line_ids,
        truck_ids=all_truck_ids,
        saturday_hours=overtime_hours
    )

    return {
        "reference": reference,
        "disruption": disruption,
        "line_overtime": line_overtime,
        "factory_overtime": factory_overtime
    }


def weekend_finished_units(events, minutes_per_day=1440):

    produced = 0

    for event in events:

        if event["event_type"] != "production_completed":

            continue

        if not event["is_final_line"]:

            continue

        day_index = max(
            0,
            ceil(
                event["time_minutes"] / minutes_per_day
            ) - 1
        )

        weekday = day_index % 7

        if weekday in (5, 6):

            produced += event["quantity"]

    return produced


def scheduled_overtime_hours(config):

    regular_minutes = sum(
        end - start

        for start, end in business_work_intervals(config)
    )

    totals = {
        "line_overtime_hours": 0,
        "truck_overtime_hours": 0
    }

    resources = (
        ("production_lines", "line_overtime_hours"),
        ("trucks", "truck_overtime_hours")
    )

    for section, metric_name in resources:

        for resource in config[section]:

            scheduled_minutes = sum(
                end - start

                for start, end in resource_work_intervals(
                    config,
                    resource
                )
            )

            overtime_minutes = max(
                0,
                scheduled_minutes - regular_minutes
            )

            totals[metric_name] += (
                overtime_minutes / 60
            )

    return totals


def simulation_duration(config):

    return (
        config["simulation"]["operating_days"]
        * config["simulation"]["minutes_per_day"]
    )


def compare_factory_scenarios(
    scenarios,
    production_target
):

    require(
        positive_integer(production_target),
        "Invalid production target"
    )

    require(
        "reference" in scenarios,
        "Missing reference scenario"
    )

    durations = {
        simulation_duration(config)

        for config in scenarios.values()
    }

    require(
        len(durations) == 1,
        "Scenarios must have equal duration"
    )

    results = {}

    for scenario_id, config in scenarios.items():

        results[scenario_id] = run_factory(
            config,
            duration_minutes=simulation_duration(config)
        )

    reference_production = results["reference"][
        "metrics"
    ]["finished_products"]

    rows = []

    for scenario_id, result in results.items():

        metrics = result["metrics"]

        config = scenarios[scenario_id]

        produced = metrics["finished_products"]

        overtime = scheduled_overtime_hours(config)

        rows.append({

            "scenario_id": scenario_id,

            "production_target": production_target,

            "finished_products": produced,

            "weekend_production": weekend_finished_units(
                result["events"],
                config["simulation"]["minutes_per_day"]
            ),

            "production_gap": max(
                0,
                production_target - produced
            ),

            "production_surplus": max(
                0,
                produced - production_target
            ),

            "difference_vs_reference": (
                produced - reference_production
            ),

            "delivered_units": metrics["delivered_units"],

            "unfulfilled_units": metrics[
                "unfulfilled_units"
            ],

            "fill_rate_pct": metrics["fill_rate_pct"],

            "line_overtime_hours": overtime[
                "line_overtime_hours"
            ],

            "truck_overtime_hours": overtime[
                "truck_overtime_hours"
            ],

            "cross_area_transports": metrics[
                "cross_area_transports"
            ]
        })

    comparison = pd.DataFrame(rows)

    return {
        "comparison": comparison,
        "results": results
    }


if __name__ == "__main__":

    project_root = Path(__file__).resolve().parents[2]

    config = load_factory_config(
        project_root / "config" / "factory.yaml"
    )

    scenarios = build_factory_scenarios(
        config,
        affected_line="LINE_02",
        start_minutes=1440,
        stop_duration_minutes=480,
        overtime_hours=8
    )

    result = compare_factory_scenarios(
        scenarios,
        production_target=1800
    )

    comparison = result["comparison"]

    print("Factory scenario comparison")

    print(
        comparison.to_string(
            index=False
        )
    )