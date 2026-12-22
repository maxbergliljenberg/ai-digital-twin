import hashlib
import itertools
import json
import random

from pathlib import Path

import pandas as pd

from src.simulation.factory_engine import (
    load_factory_config,
    run_factory
)

from src.simulation.factory_scenarios import (
    create_reference
)

from src.pipeline.export_factory_run import (
    write_json
)


PARAMETER_GRID = {

    "demand_multiplier": [
        0.8, 1.0, 1.2
    ],

    "door_cycle_multiplier": [
        0.85, 1.0, 1.15
    ],

    "loaded_transport_multiplier": [
        0.8, 1.0, 1.2
    ],

    "line_stop_minutes": [
        0, 120, 240, 480, 720
    ],

    "truck_stop_minutes": [
        0, 120, 240, 480
    ],

    "saturday_hours": [
        0, 4, 8
    ]
}


BASELINE_PARAMETERS = {

    "demand_multiplier": 1.0,

    "door_cycle_multiplier": 1.0,

    "loaded_transport_multiplier": 1.0,

    "line_stop_minutes": 0,

    "truck_stop_minutes": 0,

    "saturday_hours": 0
}


FEATURE_COLUMNS = list(
    PARAMETER_GRID.keys()
)


def generate_experiment_design(
    count=20,
    seed=42
):

    combinations = list(
        itertools.product(
            *PARAMETER_GRID.values()
        )
    )

    baseline = tuple(
        BASELINE_PARAMETERS[key]

        for key in FEATURE_COLUMNS
    )

    combinations.remove(baseline)

    if (
        type(count) is not int
        or not 1 <= count <= len(combinations) + 1
    ):

        raise ValueError(
            "Invalid experiment count"
        )

    rng = random.Random(seed)

    selected = [

        baseline,

        *rng.sample(
            combinations,
            count - 1
        )
    ]

    return [

        {
            "experiment_id": (
                f"EXP_{index:04d}"
            ),

            **dict(
                zip(
                    FEATURE_COLUMNS,
                    combination
                )
            )
        }

        for index, combination in enumerate(
            selected,
            start=1
        )
    ]


def build_experiment_config(
    base_config,
    parameters
):

    config = create_reference(
        base_config
    )

    simulation = config["simulation"]

    if (
        simulation["operating_days"] != 7

        or simulation["minutes_per_day"] != 1440
    ):

        raise ValueError(
            "Experiments require a seven-day reference week"
        )

    customers = config.get("customers")

    if customers is None:

        customer = config.get("customer")

        customers = (
            [customer]

            if isinstance(customer, dict)

            else customer
        )

    if not isinstance(customers, list) or not customers:

        raise ValueError(
            "No factory customers found"
        )

    for customer in customers:

        customer["order_quantity"] = max(

            1,

            round(
                customer["order_quantity"]

                * parameters["demand_multiplier"]
            )
        )

    door_line = next(

        line

        for line in config["production_lines"]

        if line["line_id"] == "LINE_02"
    )

    door_line["cycle_time_seconds"] = max(

        1,

        round(
            door_line["cycle_time_seconds"]

            * parameters["door_cycle_multiplier"]
        )
    )

    for route in config["transport_routes"]:

        route["loaded_travel_minutes"] *= (
            parameters["loaded_transport_multiplier"]
        )

    for resource in [

        *config["production_lines"],

        *config["trucks"]

    ]:

        resource["overtime"] = {

            "saturday_hours":
                parameters["saturday_hours"],

            "sunday_hours": 0
        }

    config["disruptions"] = {

        "line_stops": [],

        "truck_stops": []
    }

    if parameters["line_stop_minutes"] > 0:

        config["disruptions"][
            "line_stops"
        ].append({

            "disruption_id": "EXP_LINE_STOP",

            "line_id": "LINE_02",

            "start_minutes": 1440,

            "duration_minutes":
                parameters["line_stop_minutes"]
        })

    if parameters["truck_stop_minutes"] > 0:

        config["disruptions"][
            "truck_stops"
        ].append({

            "disruption_id": "EXP_TRUCK_STOP",

            "truck_id": "TRUCK_02",

            "start_minutes": 2880,

            "duration_minutes":
                parameters["truck_stop_minutes"]
        })

    return config


def config_fingerprint(config):

    content = json.dumps(

        config,

        sort_keys=True,

        ensure_ascii=False,

        allow_nan=False

    ).encode("utf-8")

    return hashlib.sha256(
        content
    ).hexdigest()


def create_experiment_record(
    parameters,
    config,
    result,
    production_target
):

    metrics = result["metrics"]

    finished_products = metrics[
        "finished_products"
    ]

    return {

        **parameters,

        "config_hash":
            config_fingerprint(config),

        "production_target":
            production_target,

        "finished_products":
            finished_products,

        "production_gap":
            max(
                0,
                production_target - finished_products
            ),

        "missed_production_target":
            int(
                finished_products < production_target
            ),

        "ordered_units":
            metrics["ordered_units"],

        "delivered_units":
            metrics["delivered_units"],

        "unfulfilled_units":
            metrics["unfulfilled_units"],

        "fill_rate_pct":
            metrics["fill_rate_pct"],

        "material_shortage_events":
            metrics["material_shortage_events"],

        "output_blocked_events":
            metrics["output_blocked_events"],

        "completed_transports":
            metrics["completed_transports"],

        "cross_area_transports":
            metrics["cross_area_transports"]

    }


def run_experiments(
    base_config,
    count=20,
    seed=42,
    production_target=1800,
    progress=False
):

    design = generate_experiment_design(
        count=count,
        seed=seed
    )

    records = []

    for parameters in design:

        config = build_experiment_config(
            base_config,
            parameters
        )

        duration = (

            config["simulation"]["operating_days"]

            * config["simulation"]["minutes_per_day"]
        )

        result = run_factory(
            config,
            duration_minutes=duration
        )

        record = create_experiment_record(
            parameters,
            config,
            result,
            production_target
        )

        records.append(record)

        if progress:

            print(
                f"{record['experiment_id']} | "
                f"Production: "
                f"{record['finished_products']} | "
                f"Gap: "
                f"{record['production_gap']}"
            )

    return pd.DataFrame(records)


if __name__ == "__main__":

    project_root = Path(
        __file__
    ).resolve().parents[2]

    base_config = load_factory_config(
        project_root / "config" / "factory.yaml"
    )

    experiment_count = 20

    random_seed = 42

    production_target = 1800

    dataset = run_experiments(

        base_config,

        count=experiment_count,

        seed=random_seed,

        production_target=production_target,

        progress=True
    )

    output_root = (

        project_root

        / "data"

        / "factory"

        / "experiments"

        / "pilot_001"
    )

    output_root.mkdir(
        parents=True,
        exist_ok=True
    )

    dataset.to_csv(

        output_root / "experiment_dataset.csv",

        index=False
    )

    write_json(

        output_root / "base_config.json",

        base_config
    )

    write_json(

        output_root / "experiment_manifest.json",

        {

            "experiment_count": experiment_count,

            "random_seed": random_seed,

            "production_target": production_target,

            "feature_columns": FEATURE_COLUMNS,

            "parameter_grid": PARAMETER_GRID,

            "base_config_hash":
                config_fingerprint(base_config),

            "data_source": "synthetic_simulation"

        }
    )

    print("\nExperiment summary:")

    print(
        dataset[
            [
                "finished_products",

                "production_gap",

                "fill_rate_pct",

                "completed_transports"
            ]
        ].describe().to_string()
    )

    print(
        "\nMissed production targets:",
        dataset["missed_production_target"].sum()
    )

    print(
        "\nUnique configurations:",
        dataset["config_hash"].nunique()
    )

    print(f"\nOutput: {output_root}")