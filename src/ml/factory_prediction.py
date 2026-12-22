import math

import pandas as pd

from src.simulation.factory_engine import (
    run_factory
)

from src.experiments.factory_experiments import (
    FEATURE_COLUMNS,
    config_fingerprint,
    build_experiment_config
)

from src.ml.production_classification import (
    positive_probabilities
)

from src.ml.stress_test_models import (
    classify_feature_domain,
    validate_model_bundle,
    regression_risk_label
)


PRODUCTION_TARGET = 1800


PARAMETER_LIMITS = {

    "demand_multiplier": (0.65, 1.4),

    "door_cycle_multiplier": (0.7, 1.3),

    "loaded_transport_multiplier": (0.65, 1.5),

    "line_stop_minutes": (0, 960),

    "truck_stop_minutes": (0, 720),

    "saturday_hours": (0, 12)
}


INTEGER_PARAMETERS = {

    "line_stop_minutes",

    "truck_stop_minutes",

    "saturday_hours"
}


def validate_prediction_parameters(parameters):

    validated = {}

    for feature in FEATURE_COLUMNS:

        value = parameters.get(feature)

        if (

            not isinstance(value, (int, float))

            or isinstance(value, bool)

            or not math.isfinite(value)

        ):

            raise ValueError(
                f"Invalid parameter: {feature}"
            )

        minimum, maximum = PARAMETER_LIMITS[
            feature
        ]

        if not minimum <= value <= maximum:

            raise ValueError(
                f"Parameter exceeds supported limits: "
                f"{feature}"
            )

        if feature in INTEGER_PARAMETERS:

            if value % 1 != 0:

                raise ValueError(
                    f"Expected integer: {feature}"
                )

            value = int(value)

        else:

            value = float(value)

        validated[feature] = value

    return validated


def predict_factory_performance(
    base_config,
    parameters,
    regression_bundle,
    classifier_bundle
):

    parameters = validate_prediction_parameters(
        parameters
    )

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

    classifier_model = classifier_bundle[
        "model"
    ]

    X = pd.DataFrame(

        [parameters],

        columns=FEATURE_COLUMNS
    )

    predicted_production = float(

        regression_model.predict(X)[0]
    )

    predicted_class = int(

        classifier_model.predict(X)[0]
    )

    miss_probability = float(

        positive_probabilities(

            classifier_model,

            X

        )[0]
    )

    if (

        not math.isfinite(predicted_production)

        or predicted_production < 0

        or not 0 <= miss_probability <= 1

        or predicted_class not in (0, 1)

    ):

        raise ValueError(
            "Invalid model prediction"
        )

    rounded_production = round(
        predicted_production
    )

    return {

        "parameters": parameters,

        "base_config_hash": base_hash,

        "production_target": PRODUCTION_TARGET,

        "predicted_production":
            predicted_production,

        "rounded_production":
            rounded_production,

        "predicted_production_gap":

            max(

                0,

                PRODUCTION_TARGET - rounded_production
            ),

        "predicted_missed_target":
            predicted_class,

        "miss_probability":
            miss_probability,

        "regression_based_class":

            regression_risk_label(

                predicted_production,

                PRODUCTION_TARGET
            ),

        "feature_domain":

            classify_feature_domain(
                parameters
            )
    }


def compare_with_simulation(
    base_config,
    prediction
):

    if config_fingerprint(base_config) != (

        prediction["base_config_hash"]

    ):

        raise ValueError(
            "Prediction configuration mismatch"
        )

    config = build_experiment_config(

        base_config,

        prediction["parameters"]
    )

    duration = (

        config["simulation"]["operating_days"]

        * config["simulation"]["minutes_per_day"]
    )

    result = run_factory(

        config,

        duration_minutes=duration
    )

    metrics = result["metrics"]

    actual = metrics["finished_products"]

    predicted = prediction[
        "predicted_production"
    ]

    actual_class = int(

        actual < prediction["production_target"]
    )

    return {

        "actual_production": actual,

        "predicted_production": predicted,

        "prediction_error":

            predicted - actual,

        "absolute_error":

            abs(predicted - actual),

        "actual_fill_rate_pct":

            metrics["fill_rate_pct"],

        "actual_missed_target":

            actual_class,

        "correct_classification":

            prediction["predicted_missed_target"]
            == actual_class
    }