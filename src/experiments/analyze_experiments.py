from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px

from src.experiments.factory_experiments import (
    FEATURE_COLUMNS,
    PARAMETER_GRID
)

from src.pipeline.export_factory_run import (
    write_json
)


COUNT_COLUMNS = [

    "production_target",
    "finished_products",
    "production_gap",
    "missed_production_target",

    "ordered_units",
    "delivered_units",
    "unfulfilled_units",

    "material_shortage_events",
    "output_blocked_events",
    "completed_transports",
    "cross_area_transports"
]


REQUIRED_COLUMNS = [

    "experiment_id",
    "config_hash",

    *FEATURE_COLUMNS,

    *COUNT_COLUMNS,

    "fill_rate_pct"
]


def require(condition, message):

    if not condition:

        raise ValueError(message)


def validate_experiment_dataset(dataset):

    require(
        not dataset.empty,

        "Experiment dataset is empty"
    )

    missing_columns = [

        column

        for column in REQUIRED_COLUMNS

        if column not in dataset.columns
    ]

    require(
        not missing_columns,

        f"Missing required columns: {missing_columns}"
    )

    require(

        dataset["experiment_id"].notna().all()

        and dataset["experiment_id"].is_unique,

        "Invalid or duplicate experiment IDs"
    )

    require(

        dataset["config_hash"].notna().all()

        and dataset["config_hash"].is_unique,

        "Invalid or duplicate configuration hashes"
    )

    require(

        dataset["config_hash"].astype(str).str.fullmatch(
            r"[0-9a-f]{64}"
        ).all(),

        "Invalid configuration hash format"
    )

    require(

        not dataset[FEATURE_COLUMNS].duplicated().any(),

        "Duplicate feature combinations"
    )

    for feature, allowed_values in PARAMETER_GRID.items():

        require(

            dataset[feature].isin(
                allowed_values
            ).all(),

            f"Invalid feature values: {feature}"
        )

    for column in COUNT_COLUMNS:

        values = dataset[column]

        require(

            pd.api.types.is_numeric_dtype(values)

            and not pd.api.types.is_bool_dtype(values),

            f"Invalid numeric column: {column}"
        )

        require(

            np.isfinite(values).all(),

            f"Missing or non-finite values: {column}"
        )

        require(

            (values >= 0).all()

            and (values % 1 == 0).all(),

            f"Invalid count values: {column}"
        )

    require(

        (dataset["production_target"] > 0).all(),

        "Invalid production target"
    )

    expected_gap = (

        dataset["production_target"]

        - dataset["finished_products"]

    ).clip(lower=0)

    require(

        dataset["production_gap"].eq(
            expected_gap
        ).all(),

        "Production gap mismatch"
    )

    expected_label = (

        dataset["finished_products"]

        < dataset["production_target"]

    ).astype(int)

    require(

        dataset["missed_production_target"].eq(
            expected_label
        ).all(),

        "Invalid production target label"
    )

    require(

        dataset["ordered_units"].eq(

            dataset["delivered_units"]

            + dataset["unfulfilled_units"]

        ).all(),

        "Customer order reconciliation failed"
    )

    expected_fill_rate = (

        100.0

        * dataset["delivered_units"]

        / dataset["ordered_units"].replace(
            0, np.nan
        )
    )

    require(

        pd.api.types.is_numeric_dtype(
            dataset["fill_rate_pct"]
        ),

        "Invalid fill rate column"
    )

    require(

        np.allclose(

            dataset["fill_rate_pct"],

            expected_fill_rate,

            equal_nan=True,

            atol=1e-6,

            rtol=1e-9
        ),

        "Fill rate mismatch"
    )

    require(

        (

            dataset["cross_area_transports"]

            <= dataset["completed_transports"]

        ).all(),

        "Invalid cross-area transport count"
    )


def numeric_summary(series):

    values = series.dropna()

    if values.empty:

        return {

            "min": None,

            "mean": None,

            "median": None,

            "max": None
        }

    return {

        "min": float(values.min()),

        "mean": float(values.mean()),

        "median": float(values.median()),

        "max": float(values.max())
    }


def analyze_experiment_dataset(dataset):

    validate_experiment_dataset(
        dataset
    )

    missed_targets = int(

        dataset[
            "missed_production_target"
        ].sum()
    )

    achieved_targets = (

        len(dataset) - missed_targets
    )

    feature_coverage = {}

    warnings = []

    for feature in FEATURE_COLUMNS:

        observed = sorted(
            dataset[feature].unique().tolist()
        )

        allowed = PARAMETER_GRID[feature]

        missing = [

            value

            for value in allowed

            if value not in observed
        ]

        feature_coverage[feature] = {

            "observed_values": observed,

            "missing_values": missing,

            "observed_levels": len(observed),

            "possible_levels": len(allowed)
        }

        if missing:

            warnings.append(
                f"Incomplete feature coverage: {feature}"
            )

    if len(dataset) < 100:

        warnings.append(
            "Small pilot dataset; "
            "more experiments are required before "
            "meaningful model evaluation."
        )

    if missed_targets == 0 or achieved_targets == 0:

        warnings.append(
            "Only one production target class is present."
        )

    correlations = (

        dataset[
            FEATURE_COLUMNS
            + ["finished_products"]
        ]

        .corr(method="pearson")

        ["finished_products"]
    )

    feature_correlations = {

        feature: (

            float(correlations[feature])

            if pd.notna(correlations[feature])

            else None
        )

        for feature in FEATURE_COLUMNS
    }

    return {

        "status": "success",

        "experiments": len(dataset),

        "unique_configurations":
            int(dataset["config_hash"].nunique()),

        "achieved_production_targets":
            achieved_targets,

        "missed_production_targets":
            missed_targets,

        "target_miss_rate_pct":
            100.0 * missed_targets / len(dataset),

        "feature_coverage":
            feature_coverage,

        "target_summary": {

            column: numeric_summary(
                dataset[column]
            )

            for column in [

                "finished_products",

                "production_gap",

                "fill_rate_pct",

                "completed_transports",

                "material_shortage_events",

                "output_blocked_events"

            ]
        },

        "pearson_correlations_with_production":
            feature_correlations,

        "warnings": warnings
    }


def create_eda_charts(dataset, output_root):

    output_root = Path(output_root)

    output_root.mkdir(
        parents=True,
        exist_ok=True
    )

    figure = px.scatter(

        dataset,

        x="line_stop_minutes",

        y="finished_products",

        color="saturday_hours",

        hover_data=[
            "experiment_id",
            "demand_multiplier",
            "truck_stop_minutes",
            "door_cycle_multiplier"
        ],

        title="Production versus line disruption",

        labels={
            "line_stop_minutes": "Line stop (minutes)",
            "finished_products": "Finished products",
            "saturday_hours": "Saturday overtime (hours)"
        }
    )

    if dataset["production_target"].nunique() == 1:

        figure.add_hline(

            y=float(
                dataset["production_target"].iloc[0]
            ),

            line_dash="dash",

            annotation_text="Production target"
        )

    figure.write_html(

        output_root / "production_vs_downtime.html"

    )

    distribution = px.histogram(

        dataset,

        x="finished_products",

        nbins=10,

        title="Distribution of weekly production",

        labels={
            "finished_products": "Finished products"
        }
    )

    distribution.write_html(

        output_root / "production_distribution.html"

    )


if __name__ == "__main__":

    import json

    project_root = Path(
        __file__
    ).resolve().parents[2]

    output_root = (

        project_root

        / "data"

        / "factory"

        / "experiments"

        / "pilot_001"
    )

    dataset = pd.read_csv(

        output_root / "experiment_dataset.csv"

    )

    report = analyze_experiment_dataset(
        dataset
    )

    write_json(

        output_root / "experiment_quality_report.json",

        report
    )

    create_eda_charts(
        dataset,
        output_root
    )

    print(

        json.dumps(

            report,

            indent=2
        )
    )

    print(
        f"\nEDA output: {output_root}"
    )