from pathlib import Path

import numpy as np
import pytest

from src.simulation.factory_engine import (
    load_factory_config
)

from src.experiments.factory_experiments import (
    BASELINE_PARAMETERS,
    FEATURE_COLUMNS,
    config_fingerprint
)

from src.ml.factory_prediction import (

    validate_prediction_parameters,

    predict_factory_performance,

    compare_with_simulation
)


class FakeRegression:

    def predict(self, X):

        return np.array([1800.0])


class FakeClassifier:

    classes_ = np.array([0, 1])

    def predict(self, X):

        return np.array([0])

    def predict_proba(self, X):

        return np.array([
            [0.95, 0.05]
        ])


@pytest.fixture
def config():

    project_root = Path(
        __file__
    ).resolve().parents[1]

    return load_factory_config(

        project_root / "config" / "factory.yaml"
    )


@pytest.fixture
def bundles(config):

    base_hash = config_fingerprint(config)

    regression = {

        "model": FakeRegression(),

        "base_config_hash": base_hash,

        "feature_columns": FEATURE_COLUMNS,

        "target": "finished_products"
    }

    classifier = {

        "model": FakeClassifier(),

        "base_config_hash": base_hash,

        "feature_columns": FEATURE_COLUMNS,

        "target": "missed_production_target"
    }

    return regression, classifier


def test_valid_parameters():

    result = validate_prediction_parameters(
        BASELINE_PARAMETERS
    )

    assert result["saturday_hours"] == 0


def test_parameter_outside_limits():

    parameters = {

        **BASELINE_PARAMETERS,

        "saturday_hours": 20
    }

    with pytest.raises(

        ValueError,

        match="Parameter exceeds supported limits"

    ):

        validate_prediction_parameters(
            parameters
        )


def test_invalid_integer_parameter():

    parameters = {

        **BASELINE_PARAMETERS,

        "line_stop_minutes": 120.5
    }

    with pytest.raises(

        ValueError,

        match="Expected integer"

    ):

        validate_prediction_parameters(
            parameters
        )


def test_predicted_production(config, bundles):

    regression, classifier = bundles

    prediction = predict_factory_performance(

        config,

        BASELINE_PARAMETERS,

        regression,

        classifier
    )

    assert prediction["rounded_production"] == 1800

    assert prediction["predicted_production_gap"] == 0

    assert prediction["miss_probability"] == 0.05


def test_interpolation_warning_domain(
    config,
    bundles
):

    regression, classifier = bundles

    parameters = {

        **BASELINE_PARAMETERS,

        "saturday_hours": 6
    }

    prediction = predict_factory_performance(

        config,

        parameters,

        regression,

        classifier
    )

    assert prediction["feature_domain"] == (
        "interpolation"
    )


def test_extrapolation_warning_domain(
    config,
    bundles
):

    regression, classifier = bundles

    parameters = {

        **BASELINE_PARAMETERS,

        "saturday_hours": 12
    }

    prediction = predict_factory_performance(

        config,

        parameters,

        regression,

        classifier
    )

    assert prediction["feature_domain"] == (
        "extrapolation"
    )


def test_model_config_mismatch(
    config,
    bundles
):

    regression, classifier = bundles

    regression["base_config_hash"] = "invalid"

    with pytest.raises(

        ValueError,

        match="Model base configuration mismatch"

    ):

        predict_factory_performance(

            config,

            BASELINE_PARAMETERS,

            regression,

            classifier
        )


def test_simulation_comparison(
    config,
    bundles
):

    regression, classifier = bundles

    prediction = predict_factory_performance(

        config,

        BASELINE_PARAMETERS,

        regression,

        classifier
    )

    comparison = compare_with_simulation(

        config,

        prediction
    )

    assert comparison["actual_production"] == 1800

    assert comparison["absolute_error"] == 0

    assert comparison["correct_classification"]