import pandas as pd
import pytest

from src.experiments.factory_experiments import (
    BASELINE_PARAMETERS
)

from src.experiments.analyze_experiments import (
    analyze_experiment_dataset,
    validate_experiment_dataset
)


@pytest.fixture
def dataset():

    reference = {

        **BASELINE_PARAMETERS,

        "experiment_id": "EXP_0001",

        "config_hash": "a" * 64,

        "production_target": 1800,

        "finished_products": 1800,

        "production_gap": 0,

        "missed_production_target": 0,

        "ordered_units": 1800,

        "delivered_units": 1800,

        "unfulfilled_units": 0,

        "fill_rate_pct": 100.0,

        "material_shortage_events": 0,

        "output_blocked_events": 594,

        "completed_transports": 1092,

        "cross_area_transports": 172
    }

    alternative = reference.copy()

    alternative.update({

        "experiment_id": "EXP_0002",

        "config_hash": "b" * 64,

        "line_stop_minutes": 480,

        "finished_products": 1724,

        "production_gap": 76,

        "missed_production_target": 1,

        "delivered_units": 1744,

        "unfulfilled_units": 56,

        "fill_rate_pct": 96.8888888889

    })

    return pd.DataFrame(
        [reference, alternative]
    )


def test_valid_experiment_dataset(dataset):

    report = analyze_experiment_dataset(
        dataset
    )

    assert report["status"] == "success"

    assert report["experiments"] == 2

    assert report["missed_production_targets"] == 1

    assert report["target_miss_rate_pct"] == 50.0


def test_duplicate_configuration(dataset):

    dataset.loc[1, "config_hash"] = "a" * 64

    with pytest.raises(
        ValueError,

        match="duplicate configuration hashes"
    ):

        validate_experiment_dataset(dataset)


def test_duplicate_features(dataset):

    dataset.loc[1, "line_stop_minutes"] = 0

    with pytest.raises(
        ValueError,

        match="Duplicate feature combinations"
    ):

        validate_experiment_dataset(dataset)


def test_invalid_production_gap(dataset):

    dataset.loc[1, "production_gap"] = 100

    with pytest.raises(
        ValueError,

        match="Production gap mismatch"
    ):

        validate_experiment_dataset(dataset)


def test_invalid_target_label(dataset):

    dataset.loc[1, "missed_production_target"] = 0

    with pytest.raises(
        ValueError,

        match="Invalid production target label"
    ):

        validate_experiment_dataset(dataset)


def test_invalid_customer_order(dataset):

    dataset.loc[1, "unfulfilled_units"] = 0

    with pytest.raises(
        ValueError,

        match="Customer order reconciliation failed"
    ):

        validate_experiment_dataset(dataset)


def test_invalid_fill_rate(dataset):

    dataset.loc[1, "fill_rate_pct"] = 75.0

    with pytest.raises(
        ValueError,

        match="Fill rate mismatch"
    ):

        validate_experiment_dataset(dataset)


def test_invalid_feature_value(dataset):

    dataset.loc[1, "line_stop_minutes"] = 9999

    with pytest.raises(
        ValueError,

        match="Invalid feature values"
    ):

        validate_experiment_dataset(dataset)