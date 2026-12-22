from math import ceil
from copy import deepcopy
from pathlib import Path

import pandas as pd
import yaml

from src.simulation.scenarios import run_scenario


def daily_production(events, config):

    days = config["simulation"]["operating_days"]
    minutes_per_day = config["simulation"]["minutes_per_day"]

    line_ids = [
        line["line_id"]
        for line in config["production"]["lines"]
    ]

    counts = {
        (day, line_id): 0
        for day in range(1, days + 1)
        for line_id in line_ids
    }

    for event in events:

        if event["event_type"] == "production_completed":

            day = max(
                1,
                ceil(event["time_minutes"] / minutes_per_day)
            )

            key = (day, event["line_id"])

            counts[key] += event["quantity"]

    rows = [
        {
            "day": day,
            "line_id": line_id,
            "produced_units": quantity
        }
        for (day, line_id), quantity in counts.items()
    ]

    return pd.DataFrame(rows)


def compare_daily_production(reference_config, alternative_config):

    reference = run_scenario(reference_config)
    alternative = run_scenario(alternative_config)

    reference_daily = daily_production(
        reference["events"], reference["config"]
    )

    alternative_daily = daily_production(
        alternative["events"], alternative["config"]
    )

    comparison = reference_daily.merge(
        alternative_daily,
        on=["day", "line_id"],
        how="outer",
        suffixes=("_reference", "_alternative"),
        validate="one_to_one"
    )

    comparison["difference"] = (
        comparison["produced_units_alternative"]
        - comparison["produced_units_reference"]
    )

    comparison = comparison.sort_values(
        ["line_id", "day"]
    )

    comparison["cumulative_difference"] = (
        comparison.groupby("line_id")["difference"].cumsum()
    )

    return comparison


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

    comparison = compare_daily_production(
        reference_config,
        alternative_config
    )

    print(comparison.to_string(index=False))