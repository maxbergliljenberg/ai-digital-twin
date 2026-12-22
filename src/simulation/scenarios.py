from copy import deepcopy
from pathlib import Path

import pandas as pd
import yaml

from src.simulation.production import run_production


def summarize_events(events):

    produced = sum(
        event["quantity"]
        for event in events
        if event["event_type"] == "production_completed"
        and event["is_final_line"]
    )

    orders = [
        event for event in events
        if event["event_type"] == "customer_order"
    ]

    ordered = sum(
        order["quantity"] for order in orders
    )

    delivered = sum(
        order["delivered_quantity"] for order in orders
    )

    unfulfilled = sum(
        order["unfulfilled_quantity"] for order in orders
    )

    return {
        "produced_units": produced,
        "customer_orders": len(orders),
        "ordered_units": ordered,
        "delivered_units": delivered,
        "unfulfilled_units": unfulfilled,
        "fill_rate_pct": (
            delivered / ordered * 100
            if ordered > 0 else float("nan")
        )
    }


def run_scenario(config):

    scenario_config = deepcopy(config)

    events = run_production(scenario_config)

    return {
        "config": scenario_config,
        "events": events,
        "metrics": summarize_events(events)
    }


def compare_scenarios(reference_config, alternative_config):

    reference = run_scenario(reference_config)
    alternative = run_scenario(alternative_config)

    comparison = pd.DataFrame({
        "reference": reference["metrics"],
        "alternative": alternative["metrics"]
    })

    comparison["difference"] = (
        comparison["alternative"]
        - comparison["reference"]
    )

    return comparison

def build_standard_scenarios(config):

    reference = deepcopy(config)

    reference.setdefault("disruptions", {})[
        "cancelled_supplier_deliveries"
    ] = []

    reference["calendar"]["saturday_hours"] = 0
    reference["calendar"]["sunday_hours"] = 0

    for line in reference["production"]["lines"]:
        line.pop("overtime", None)

    if reference.get("transport") is not None:
        reference["transport"].pop("overtime", None)

    disruption = deepcopy(reference)

    disruption["disruptions"][
        "cancelled_supplier_deliveries"
    ] = [1]

    overtime = deepcopy(disruption)

    overtime["calendar"]["saturday_hours"] = 8

    return {
        "reference": reference,
        "disruption": disruption,
        "overtime": overtime
    }

if __name__ == "__main__":

    config_path = (
        Path(__file__).resolve().parents[2]
        / "config"
        / "simulation.yaml"
    )

    with open(config_path, encoding="utf-8") as file:
        reference_config = yaml.safe_load(file)

    reference_config.setdefault("disruptions", {})[
        "cancelled_supplier_deliveries"
    ] = []

    alternative_config = deepcopy(reference_config)

    alternative_config["disruptions"][
        "cancelled_supplier_deliveries"
    ] = [1]

    comparison = compare_scenarios(
        reference_config,
        alternative_config
    )

    print(comparison.round(2).to_string())