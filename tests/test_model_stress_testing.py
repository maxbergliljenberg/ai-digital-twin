import pandas as pd
import pytest

from src.experiments.factory_experiments import (

    BASELINE_PARAMETERS,

    FEATURE_COLUMNS,

    generate_experiment_design
)

from src.ml.stress_test_models import (

    classify_feature_domain,

    generate_stress_design,

    regression_risk_label,

    stress_classification_metrics,

    validate_model_bundle
)


@pytest.fixture
def previous_data():

    return pd.DataFrame(

        generate_experiment_design(

            count=300,

            seed=42
        )
    )


def test_stress_design_count(previous_data):

    design = generate_stress_design(
        previous_data
    )

    assert len(design) == 48

    counts = pd.DataFrame(
        design
    )["stress_type"].value_counts()

    assert counts["unseen_grid"] == 24

    assert counts["interpolation"] == 12

    assert counts["extrapolation"] == 12


def test_stress_design_no_overlap(previous_data):

    design = generate_stress_design(
        previous_data
    )

    combined = pd.concat(

        [

            previous_data,

            pd.DataFrame(design)
        ],

        ignore_index=True
    )

    assert not combined[
        FEATURE_COLUMNS
    ].duplicated().any()


def test_interpolation_domain():

    parameters = {

        **BASELINE_PARAMETERS,

        "saturday_hours": 6
    }

    assert classify_feature_domain(
        parameters
    ) == "interpolation"


def test_extrapolation_domain():

    parameters = {

        **BASELINE_PARAMETERS,

        "line_stop_minutes": 960
    }

    assert classify_feature_domain(
        parameters
    ) == "extrapolation"


def test_regression_risk_threshold():

    assert regression_risk_label(
        1724,
        1800
    ) == 1

    assert regression_risk_label(
        1814,
        1800
    ) == 0

    assert regression_risk_label(
        1799.99,
        1800
    ) == 0


def test_single_class_stress_metrics():

    metrics = stress_classification_metrics(

        [1, 1, 1],

        [1, 0, 1]
    )

    assert metrics["false_negatives"] == 1

    assert metrics["recall"] == pytest.approx(
        2 / 3
    )


def test_invalid_model_configuration():

    bundle = {

        "base_config_hash": "original",

        "feature_columns": FEATURE_COLUMNS,

        "target": "finished_products"
    }

    with pytest.raises(

        ValueError,

        match="Model base configuration mismatch"

    ):

        validate_model_bundle(

            bundle,

            "invalid",

            "finished_products"
        )