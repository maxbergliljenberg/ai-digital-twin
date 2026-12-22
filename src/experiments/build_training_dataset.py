import json
import math

from pathlib import Path

import pandas as pd

from sklearn.model_selection import (
    train_test_split
)

from src.simulation.factory_engine import (
    run_factory
)

from src.experiments.factory_experiments import (
    FEATURE_COLUMNS,
    PARAMETER_GRID,
    generate_experiment_design,
    build_experiment_config,
    config_fingerprint,
    create_experiment_record
)

from src.experiments.analyze_experiments import (
    validate_experiment_dataset,
    analyze_experiment_dataset
)

from src.pipeline.export_factory_run import (
    write_json
)


def generate_extended_design(
    pilot,
    total_count=300,
    seed=2027
):

    grid_size = math.prod(

        len(values)

        for values in PARAMETER_GRID.values()
    )

    if not len(pilot) <= total_count <= grid_size:

        raise ValueError(
            "Invalid total experiment count"
        )

    existing = {

        tuple(
            row[feature]

            for feature in FEATURE_COLUMNS
        )

        for row in pilot.to_dict(
            orient="records"
        )
    }

    full_design = generate_experiment_design(

        count=grid_size,

        seed=seed
    )

    candidates = [

        parameters

        for parameters in full_design

        if tuple(

            parameters[feature]

            for feature in FEATURE_COLUMNS

        ) not in existing
    ]

    required = total_count - len(pilot)

    selected = candidates[:required]

    if len(selected) != required:

        raise ValueError(
            "Insufficient unique experiments"
        )

    for index, parameters in enumerate(

        selected,

        start=1

    ):

        parameters["experiment_id"] = (
            f"EXT_{index:04d}"
        )

    return selected


def verify_pilot_configurations(
    base_config,
    pilot
):

    for row in pilot.to_dict(
        orient="records"
    ):

        config = build_experiment_config(

            base_config,

            row
        )

        actual_hash = config_fingerprint(
            config
        )

        if actual_hash != row["config_hash"]:

            raise ValueError(

                "Pilot configuration mismatch: "

                + row["experiment_id"]
            )


def extend_experiment_dataset(
    base_config,
    pilot,
    total_count=300,
    seed=2027,
    production_target=1800,
    progress=False
):

    validate_experiment_dataset(
        pilot
    )

    verify_pilot_configurations(

        base_config,

        pilot
    )

    if not pilot["production_target"].eq(
        production_target
    ).all():

        raise ValueError(
            "Pilot production target mismatch"
        )

    design = generate_extended_design(

        pilot,

        total_count=total_count,

        seed=seed
    )

    records = []

    for index, parameters in enumerate(

        design,

        start=1

    ):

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

        if progress and (

            index % 10 == 0

            or index == len(design)

        ):

            print(

                f"Completed {index}/{len(design)} "

                f"new experiments"
            )

    if records:

        dataset = pd.concat(

            [

                pilot,

                pd.DataFrame(records)

            ],

            ignore_index=True
        )

    else:

        dataset = pilot.copy()

    validate_experiment_dataset(
        dataset
    )

    return dataset


def split_experiment_dataset(
    dataset,
    pilot_ids,
    seed=42
):

    pilot_ids = set(pilot_ids)

    known_experiments = (

        dataset["experiment_id"].isin(
            pilot_ids
        )
    )

    pilot_rows = dataset.loc[
        known_experiments
    ]

    eligible_rows = dataset.loc[
        ~known_experiments
    ]

    test_count = len(dataset) // 5

    if not 0 < test_count < len(eligible_rows):

        raise ValueError(
            "Insufficient independent test experiments"
        )

    if eligible_rows[
        "missed_production_target"
    ].nunique() < 2:

        raise ValueError(
            "Test candidates require both target classes"
        )

    train_new, test = train_test_split(

        eligible_rows,

        test_size=test_count,

        random_state=seed,

        stratify=eligible_rows[
            "missed_production_target"
        ]
    )

    train = pd.concat(

        [

            pilot_rows,

            train_new

        ],

        ignore_index=True
    )

    test = test.reset_index(
        drop=True
    )

    train_hashes = set(
        train["config_hash"]
    )

    test_hashes = set(
        test["config_hash"]
    )

    if train_hashes.intersection(
        test_hashes
    ):

        raise ValueError(
            "Training and test configurations overlap"
        )

    if not pilot_ids.issubset(

        set(train["experiment_id"])

    ):

        raise ValueError(
            "Pilot experiments missing from training data"
        )

    return train, test


if __name__ == "__main__":

    project_root = Path(
        __file__
    ).resolve().parents[2]

    experiments_root = (

        project_root

        / "data"

        / "factory"

        / "experiments"
    )

    pilot_root = (

        experiments_root / "pilot_001"
    )

    output_root = (

        experiments_root / "training_001"
    )

    pilot = pd.read_csv(

        pilot_root / "experiment_dataset.csv"
    )

    base_config = json.loads(

        (pilot_root / "base_config.json").read_text(
            encoding="utf-8"
        )
    )

    pilot_manifest = json.loads(

        (pilot_root / "experiment_manifest.json").read_text(
            encoding="utf-8"
        )
    )

    if config_fingerprint(base_config) != (
        pilot_manifest["base_config_hash"]
    ):

        raise ValueError(
            "Pilot base configuration has been modified"
        )

    dataset = extend_experiment_dataset(

        base_config,

        pilot,

        total_count=300,

        seed=2027,

        production_target=1800,

        progress=True
    )

    train, test = split_experiment_dataset(

        dataset,

        pilot_ids=pilot["experiment_id"].tolist(),

        seed=42
    )

    output_root.mkdir(

        parents=True,

        exist_ok=True
    )

    dataset.to_csv(

        output_root / "experiment_dataset.csv",

        index=False
    )

    train.to_csv(

        output_root / "training_data.csv",

        index=False
    )

    test.to_csv(

        output_root / "test_data.csv",

        index=False
    )

    write_json(

        output_root / "base_config.json",

        base_config
    )

    write_json(

        output_root / "experiment_quality_report.json",

        analyze_experiment_dataset(dataset)
    )

    manifest = {

        "total_experiments": len(dataset),

        "pilot_experiments": len(pilot),

        "new_experiments": len(dataset) - len(pilot),

        "training_rows": len(train),

        "test_rows": len(test),

        "training_missed_targets": int(

            train["missed_production_target"].sum()
        ),

        "test_missed_targets": int(

            test["missed_production_target"].sum()
        ),

        "design_seed": 2027,

        "split_seed": 42,

        "feature_columns": FEATURE_COLUMNS,

        "base_config_hash":
            config_fingerprint(base_config),

        "pilot_experiment_ids":
            pilot["experiment_id"].tolist(),

        "regression_target": "finished_products",

        "classification_target":
            "missed_production_target"
    }

    write_json(

        output_root / "training_manifest.json",

        manifest
    )

    print("\nTraining dataset summary:")

    print(
        json.dumps(
            manifest,
            indent=2
        )
    )

    print(f"\nOutput: {output_root}")