import itertools
import json
import math
import random

from pathlib import Path

import joblib
import pandas as pd

from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    brier_score_loss,
    confusion_matrix
)

from src.simulation.factory_engine import (
    run_factory
)

from src.experiments.factory_experiments import (
    FEATURE_COLUMNS,
    PARAMETER_GRID,
    BASELINE_PARAMETERS,
    generate_experiment_design,
    build_experiment_config,
    config_fingerprint,
    create_experiment_record
)

from src.ml.production_regression import (
    regression_metrics
)

from src.ml.production_classification import (
    positive_probabilities
)

from src.pipeline.export_factory_run import (
    write_json
)


INTERPOLATION_GRID = {

    "demand_multiplier": [0.9, 1.1],

    "door_cycle_multiplier": [0.925, 1.075],

    "loaded_transport_multiplier": [0.9, 1.1],

    "line_stop_minutes": [60, 180, 360, 600],

    "truck_stop_minutes": [60, 180, 360],

    "saturday_hours": [2, 6]
}


EXTRAPOLATION_CASES = [

    {"demand_multiplier": 1.4},

    {"demand_multiplier": 0.65},

    {"door_cycle_multiplier": 1.3},

    {"door_cycle_multiplier": 0.7},

    {"loaded_transport_multiplier": 1.5},

    {"loaded_transport_multiplier": 0.65},

    {"line_stop_minutes": 960},

    {"truck_stop_minutes": 720},

    {"saturday_hours": 12},

    {
        "line_stop_minutes": 960,
        "saturday_hours": 12
    },

    {
        "door_cycle_multiplier": 1.3,
        "line_stop_minutes": 960,
        "saturday_hours": 8
    },

    {
        "demand_multiplier": 1.4,
        "loaded_transport_multiplier": 1.5,
        "truck_stop_minutes": 720
    }
]


def classify_feature_domain(parameters):

    outside_grid = False

    for feature in FEATURE_COLUMNS:

        value = parameters[feature]

        levels = PARAMETER_GRID[feature]

        if value < min(levels) or value > max(levels):

            return "extrapolation"

        if value not in levels:

            outside_grid = True

    if outside_grid:

        return "interpolation"

    return "unseen_grid"


def generate_stress_design(
    previous_data,
    seed=2028
):

    previous_combinations = {

        tuple(
            row[feature]

            for feature in FEATURE_COLUMNS
        )

        for row in previous_data.to_dict(
            orient="records"
        )
    }

    grid_size = math.prod(

        len(values)

        for values in PARAMETER_GRID.values()
    )

    full_design = generate_experiment_design(

        count=grid_size,

        seed=seed
    )

    unseen = [

        parameters

        for parameters in full_design

        if tuple(

            parameters[feature]

            for feature in FEATURE_COLUMNS

        ) not in previous_combinations
    ]

    if len(unseen) < 24:

        raise ValueError(
            "Insufficient unseen grid combinations"
        )

    design = unseen[:24]

    rng = random.Random(seed)

    interpolation_combinations = list(

        itertools.product(

            *[
                INTERPOLATION_GRID[feature]

                for feature in FEATURE_COLUMNS
            ]
        )
    )

    for combination in rng.sample(

        interpolation_combinations,

        12

    ):

        design.append(

            dict(
                zip(
                    FEATURE_COLUMNS,

                    combination
                )
            )
        )

    for changes in EXTRAPOLATION_CASES:

        design.append({

            **BASELINE_PARAMETERS,

            **changes
        })

    for index, parameters in enumerate(

        design,

        start=1

    ):

        parameters["experiment_id"] = (
            f"STRESS_{index:03d}"
        )

        parameters["stress_type"] = (
            classify_feature_domain(parameters)
        )

    return design


def regression_risk_label(
    predicted_production,
    production_target
):

    return int(

        round(predicted_production)

        < production_target
    )


def stress_classification_metrics(
    actual,
    predicted,
    probabilities=None
):

    tn, fp, fn, tp = confusion_matrix(

        actual,

        predicted,

        labels=[0, 1]

    ).ravel()

    metrics = {

        "accuracy": float(
            accuracy_score(actual, predicted)
        ),

        "precision": float(

            precision_score(

                actual,

                predicted,

                zero_division=0
            )
        ),

        "recall": float(

            recall_score(

                actual,

                predicted,

                zero_division=0
            )
        ),

        "f1": float(

            f1_score(

                actual,

                predicted,

                zero_division=0
            )
        ),

        "false_positives": int(fp),

        "false_negatives": int(fn),

        "true_positives": int(tp),

        "true_negatives": int(tn)
    }

    if probabilities is not None:

        metrics["brier_score"] = float(

            brier_score_loss(

                actual,

                probabilities
            )
        )

    return metrics


def validate_model_bundle(
    bundle,
    base_hash,
    expected_target
):

    if bundle["base_config_hash"] != base_hash:

        raise ValueError(
            "Model base configuration mismatch"
        )

    if bundle["feature_columns"] != FEATURE_COLUMNS:

        raise ValueError(
            "Model feature contract mismatch"
        )

    if bundle["target"] != expected_target:

        raise ValueError(
            "Model target mismatch"
        )


def run_stress_tests(
    base_config,
    previous_data,
    regression_bundle,
    classifier_bundle,
    production_target=1800
):

    base_hash = config_fingerprint(
        base_config
    )

    validate_model_bundle(

        regression_bundle,

        base_hash,

        "finished_products"
    )

    validate_model_bundle(

        classifier_bundle,

        base_hash,

        "missed_production_target"
    )

    regression_model = regression_bundle[
        "model"
    ]

    classification_model = classifier_bundle[
        "model"
    ]

    design = generate_stress_design(
        previous_data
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

        print(

            f"{record['experiment_id']} | "

            f"{record['stress_type']} | "

            f"Actual production: "

            f"{record['finished_products']}"
        )

    dataset = pd.DataFrame(records)

    if not dataset["config_hash"].is_unique:

        raise ValueError(
            "Duplicate stress configurations"
        )

    if set(dataset["config_hash"]).intersection(

        set(previous_data["config_hash"])

    ):

        raise ValueError(
            "Stress dataset overlaps previous experiments"
        )

    X = dataset[FEATURE_COLUMNS]

    dataset["predicted_production"] = (

        regression_model.predict(X)
    )

    dataset["absolute_error"] = (

        dataset["finished_products"]

        - dataset["predicted_production"]

    ).abs()

    dataset["predicted_missed_target"] = (

        classification_model.predict(X)
    )

    dataset["miss_probability"] = (

        positive_probabilities(

            classification_model,

            X
        )
    )

    dataset["regression_based_class"] = [

        regression_risk_label(

            prediction,

            production_target
        )

        for prediction in dataset[
            "predicted_production"
        ]
    ]

    return dataset


def summarize_stress_tests(dataset):

    report = {}

    for stress_type, group in dataset.groupby(
        "stress_type"
    ):

        actual_class = group[
            "missed_production_target"
        ]

        regression_result = regression_metrics(

            group["finished_products"],

            group["predicted_production"]
        )

        if group["finished_products"].nunique() < 2:

            regression_result["r2"] = None

        report[stress_type] = {

            "experiments": len(group),

            "regression":

                regression_result,

            "direct_classifier":

                stress_classification_metrics(

                    actual_class,

                    group["predicted_missed_target"],

                    group["miss_probability"]
                ),

            "regression_based_classifier":

                stress_classification_metrics(

                    actual_class,

                    group["regression_based_class"]
                )
        }

    return report


if __name__ == "__main__":

    project_root = Path(
        __file__
    ).resolve().parents[2]

    factory_root = (

        project_root / "data" / "factory"
    )

    training_root = (

        factory_root

        / "experiments"

        / "training_001"
    )

    model_root = factory_root / "models"

    base_config = json.loads(

        (
            training_root / "base_config.json"
        ).read_text(
            encoding="utf-8"
        )
    )

    previous_data = pd.read_csv(

        training_root / "experiment_dataset.csv"
    )

    regression_bundle = joblib.load(

        model_root

        / "production_regression_v1"

        / "production_model.joblib"
    )

    classifier_bundle = joblib.load(

        model_root

        / "production_risk_v1"

        / "production_risk_model.joblib"
    )

    dataset = run_stress_tests(

        base_config,

        previous_data,

        regression_bundle,

        classifier_bundle
    )

    report = summarize_stress_tests(
        dataset
    )

    output_root = (

        model_root / "stress_test_v1"
    )

    output_root.mkdir(

        parents=True,

        exist_ok=True
    )

    dataset.to_csv(

        output_root / "stress_predictions.csv",

        index=False
    )

    write_json(

        output_root / "stress_test_report.json",

        report
    )

    print("\nStress test results:")

    print(
        json.dumps(
            report,
            indent=2
        )
    )

    print(f"\nOutput: {output_root}")