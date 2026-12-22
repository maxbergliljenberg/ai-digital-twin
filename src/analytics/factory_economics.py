from pathlib import Path
from collections import defaultdict

import yaml
import pandas as pd

from src.simulation.factory_engine import load_factory_config

from src.simulation.factory_validation import (
    require,
    non_negative_number
)

from src.simulation.factory_scenarios import (
    build_factory_scenarios,
    compare_factory_scenarios
)

from src.simulation.work_calendar import (
    resource_work_intervals,
    business_work_intervals
)


def load_economic_assumptions(path):

    with open(path, encoding="utf-8") as file:

        return yaml.safe_load(file)


def economic_requirements(config):

    locations = config["locations"]

    produced_materials = {

        locations[output["location_id"]]["material_id"]

        for line in config["production_lines"]

        for output in line["outputs"]
    }

    input_materials = {

        locations[item["location_id"]]["material_id"]

        for line in config["production_lines"]

        for item in line["inputs"]
    }

    supplied_materials = {

        locations[supplier["destination"]]["material_id"]

        for supplier in config.get("suppliers", [])
    }

    require(
        not supplied_materials.intersection(
            produced_materials
        ),
        "Mixed internal and external material sourcing is not supported"
    )

    external_materials = (
        input_materials - produced_materials
    ) | supplied_materials

    sold_materials = {

        locations[customer["source"]]["material_id"]

        for customer in config.get("customers", [])
    }

    line_ids = {

        line["line_id"]

        for line in config["production_lines"]
    }

    truck_ids = {

        truck["truck_id"]

        for truck in config["trucks"]
    }

    return {

        "external_material_unit_cost": external_materials,

        "line_conversion_cost_per_cycle": line_ids,

        "truck_cost_per_busy_hour": truck_ids,

        "line_overtime_premium_per_hour": line_ids,

        "truck_overtime_premium_per_hour": truck_ids,

        "sales_price_per_unit": sold_materials,

        "standard_cogs_per_unit": sold_materials
    }


def validate_economics(config, assumptions):

    requirements = economic_requirements(config)

    for section, required_ids in requirements.items():

        values = assumptions.get(section)

        require(
            isinstance(values, dict),
            f"Missing economic section: {section}"
        )

        for resource_id in required_ids:

            require(
                non_negative_number(
                    values.get(resource_id)
                ),
                f"Missing or invalid cost: {resource_id}"
            )

    return requirements[
        "external_material_unit_cost"
    ]

    for section, required_ids in requirements.items():

        values = assumptions.get(section)

        require(
            isinstance(values, dict),
            f"Missing economic section: {section}"
        )

        for resource_id in required_ids:

            require(
                non_negative_number(
                    values.get(resource_id)
                ),
                f"Missing or invalid cost: {resource_id}"
            )

    return external_materials


def completed_production_cycles(config, events):

    quantities = defaultdict(int)

    for event in events:

        if event["event_type"] == "production_completed":

            key = (
                event["line_id"],
                event["location_id"]
            )

            quantities[key] += event["quantity"]

    cycles = {}

    for line in config["production_lines"]:

        line_id = line["line_id"]

        cycle_counts = []

        for output in line["outputs"]:

            location_id = output["location_id"]

            units_per_cycle = output["units_per_cycle"]

            produced = quantities[
                (line_id, location_id)
            ]

            require(
                produced % units_per_cycle == 0,
                f"{line_id}: Invalid production quantity"
            )

            cycle_counts.append(
                produced // units_per_cycle
            )

        require(
            len(set(cycle_counts)) == 1,
            f"{line_id}: Inconsistent output quantities"
        )

        cycles[line_id] = cycle_counts[0]

    return cycles


def scheduled_minutes(intervals, duration):

    return sum(

        max(
            0,
            min(end, duration) - max(start, 0)
        )

        for start, end in intervals
    )


def calculate_overtime_costs(
    config,
    assumptions,
    duration
):

    regular_minutes = scheduled_minutes(
        business_work_intervals(config),
        duration
    )

    line_cost = 0

    truck_cost = 0

    for line in config["production_lines"]:

        total_minutes = scheduled_minutes(
            resource_work_intervals(config, line),
            duration
        )

        overtime_hours = max(
            0,
            total_minutes - regular_minutes
        ) / 60

        rate = assumptions[
            "line_overtime_premium_per_hour"
        ][line["line_id"]]

        line_cost += overtime_hours * rate

    for truck in config["trucks"]:

        total_minutes = scheduled_minutes(
            resource_work_intervals(config, truck),
            duration
        )

        overtime_hours = max(
            0,
            total_minutes - regular_minutes
        ) / 60

        rate = assumptions[
            "truck_overtime_premium_per_hour"
        ][truck["truck_id"]]

        truck_cost += overtime_hours * rate

    return {

        "line_overtime_cost": line_cost,

        "truck_overtime_cost": truck_cost,

        "total_overtime_cost": line_cost + truck_cost
    }


def calculate_factory_economics(
    config,
    result,
    assumptions
):

    external_materials = validate_economics(
        config,
        assumptions
    )

    events = result["events"]

    cycles = completed_production_cycles(
        config,
        events
    )

    material_cost = 0

    conversion_cost = 0

    consumed_material = defaultdict(int)

    for line in config["production_lines"]:

        line_id = line["line_id"]

        completed_cycles = cycles[line_id]

        conversion_cost += (

            completed_cycles

            * assumptions[
                "line_conversion_cost_per_cycle"
            ][line_id]
        )

        for item in line["inputs"]:

            location = config["locations"][
                item["location_id"]
            ]

            material_id = location["material_id"]

            quantity = (
                completed_cycles
                * item["units_per_cycle"]
            )

            if material_id in external_materials:

                consumed_material[material_id] += quantity

                material_cost += (

                    quantity

                    * assumptions[
                        "external_material_unit_cost"
                    ][material_id]
                )

    transport_cost = sum(

        truck["busy_minutes"] / 60

        * assumptions["truck_cost_per_busy_hour"][
            truck_id
        ]

        for truck_id, truck in result["trucks"].items()
    )

    overtime = calculate_overtime_costs(
        config,
        assumptions,
        result["duration_minutes"]
    )

    purchase_value = 0

    revenue = 0

    standard_cogs = 0

    for event in events:

        if event["event_type"] == "supplier_delivery":

            purchase_value += (

                event["received_quantity"]

                * assumptions["external_material_unit_cost"][
                    event["material_id"]
                ]
            )

        elif event["event_type"] == "customer_order":

            material_id = event["material_id"]

            delivered = event["delivered_quantity"]

            revenue += (

                delivered

                * assumptions["sales_price_per_unit"][
                    material_id
                ]
            )

            standard_cogs += (

                delivered

                * assumptions["standard_cogs_per_unit"][
                    material_id
                ]
            )

    activity_cost = (
        material_cost
        + conversion_cost
        + transport_cost
        + overtime["total_overtime_cost"]
    )

    finished_products = result["metrics"][
        "finished_products"
    ]

    gross_profit = revenue - standard_cogs

    return {

        "finished_products": finished_products,

        "material_purchase_value": round(
            purchase_value, 2
        ),

        "material_consumption_cost": round(
            material_cost, 2
        ),

        "conversion_cost": round(
            conversion_cost, 2
        ),

        "transport_cost": round(
            transport_cost, 2
        ),

        "line_overtime_cost": round(
            overtime["line_overtime_cost"], 2
        ),

        "truck_overtime_cost": round(
            overtime["truck_overtime_cost"], 2
        ),

        "total_overtime_cost": round(
            overtime["total_overtime_cost"], 2
        ),

        "total_activity_cost": round(
            activity_cost, 2
        ),

        "activity_cost_per_finished_unit": (
            round(activity_cost / finished_products, 2)
            if finished_products > 0
            else None
        ),

        "revenue": round(revenue, 2),

        "standard_cogs": round(standard_cogs, 2),

        "standard_gross_profit": round(gross_profit, 2),

        "standard_gross_margin_pct": (
            round(100 * gross_profit / revenue, 2)
            if revenue > 0
            else None
        )
    }


if __name__ == "__main__":

    project_root = Path(__file__).resolve().parents[2]

    config = load_factory_config(
        project_root / "config" / "factory.yaml"
    )

    assumptions = load_economic_assumptions(
        project_root / "config" / "factory_economics.yaml"
    )

    scenarios = build_factory_scenarios(config)

    comparison = compare_factory_scenarios(
        scenarios,
        production_target=1800
    )

    rows = []

    for scenario_id, result in comparison[
        "results"
    ].items():

        economics = calculate_factory_economics(
            scenarios[scenario_id],
            result,
            assumptions
        )

        rows.append({
            "scenario_id": scenario_id,
            **economics
        })

    dataframe = pd.DataFrame(rows)

    print("\nActivity costs:")

    print(
        dataframe[
            [
                "scenario_id",
                "finished_products",
                "material_consumption_cost",
                "conversion_cost",
                "transport_cost",
                "total_overtime_cost",
                "total_activity_cost",
                "activity_cost_per_finished_unit"
            ]
        ].to_string(index=False)
    )

    print("\nCommercial performance:")

    print(
        dataframe[
            [
                "scenario_id",
                "revenue",
                "standard_cogs",
                "standard_gross_profit",
                "standard_gross_margin_pct"
            ]
        ].to_string(index=False)
    )