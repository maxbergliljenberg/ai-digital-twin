import numpy as np
import pandas as pd
import pytest

from src.experiments.factory_experiments import (
    FEATURE_COLUMNS,
    generate_experiment_design
)

from src.ml.production_regression import (
    prepare_regression_data,
    validate_regression_split,
    regression_metrics,
    select_best_model,
    create_regression_models,
    train_production_regression
)


@pytest.fixture
def dataset():

    data = pd.DataFrame(

        generate_experiment_design(
            count=30,
            seed=42
        )
    )

    data["config_hash"] = [

        f"config_{i}"

        for i in range(len(data))
    ]

    data["finished_products"] = (

        1800

        - 0.1 * data["line_stop_minutes"]

        - 0.02 * data["truck_stop_minutes"]

        + 10 * data["saturday_hours"]
    )

    data["production_gap"] = 0

    return data


def test_regression_features(dataset):

    X, y = prepare_regression_data(
        dataset
    )

    assert list(X.columns) == (
        FEATURE_COLUMNS
    )

    assert "finished_products" not in X.columns

    assert "production_gap" not in X.columns

    assert len(X) == len(y)


def test_regression_metrics():

    metrics = regression_metrics(

        [100, 110],

        [99, 112]
    )

    assert metrics["mae"] == 1.5

    assert metrics["rmse"] == pytest.approx(
        np.sqrt(2.5)
    )

    assert metrics["r2"] == pytest.approx(
        0.9
    )


def test_best_model_selection():

    results = [

        {
            "model": "baseline",
            "cv_mae": 50
        },

        {
            "model": "linear",
            "cv_mae": 20
        },

        {
            "model": "forest",
            "cv_mae": 10
        }
    ]

    assert select_best_model(
        results
    ) == "forest"


def test_overlapping_configurations(dataset):

    train = dataset.iloc[:20]

    test = dataset.iloc[10:]

    with pytest.raises(

        ValueError,

        match="Configuration overlap"

    ):

        validate_regression_split(

            train,

            test
        )


def test_feature_overlap(dataset):

    train = dataset.iloc[:20].copy()

    test = train.iloc[:1].copy()

    test["config_hash"] = "new_hash"

    with pytest.raises(

        ValueError,

        match="Feature overlap"

    ):

        validate_regression_split(

            train,

            test
        )


def test_regression_model_candidates():

    models = create_regression_models()

    assert set(models) == {

        "dummy_median",

        "linear_regression",

        "random_forest",

        "gradient_boosting"
    }


def test_complete_regression_training(dataset):

    train = dataset.iloc[:24]

    test = dataset.iloc[24:]

    model, report, predictions = (

        train_production_regression(

            train,

            test,

            folds=3
        )
    )

    assert report["training_rows"] == 24

    assert report["test_rows"] == 6

    assert len(predictions) == 6

    assert report["selected_model"] in (
        create_regression_models()
    )

    assert report[
        "selected_test_metrics"
    ]["mae"] >= 0