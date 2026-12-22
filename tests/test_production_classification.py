import pandas as pd
import pytest

from sklearn.model_selection import (
    train_test_split
)

from src.experiments.factory_experiments import (
    FEATURE_COLUMNS,
    generate_experiment_design
)

from src.ml.production_classification import (
    prepare_classification_data,
    classification_metrics,
    select_best_classifier,
    create_classification_models,
    train_production_classifier
)


@pytest.fixture
def dataset():

    data = pd.DataFrame(

        generate_experiment_design(
            count=40,
            seed=42
        )
    )

    data["config_hash"] = [

        f"config_{i}"

        for i in range(len(data))
    ]

    data["missed_production_target"] = (

        data["line_stop_minutes"] >= 240

    ).astype(int)

    data["finished_products"] = 1800

    return data


def test_classification_features(dataset):

    X, y = prepare_classification_data(
        dataset
    )

    assert list(X.columns) == FEATURE_COLUMNS

    assert "finished_products" not in X.columns

    assert "missed_production_target" not in X.columns

    assert len(X) == len(y)


def test_perfect_classification():

    metrics = classification_metrics(

        [0, 0, 1, 1],

        [0, 0, 1, 1],

        [0.0, 0.0, 1.0, 1.0]
    )

    assert metrics["accuracy"] == 1.0

    assert metrics["f1"] == 1.0

    assert metrics["brier_score"] == 0.0


def test_confusion_matrix():

    metrics = classification_metrics(

        [0, 0, 1, 1],

        [0, 1, 0, 1],

        [0.1, 0.8, 0.2, 0.9]
    )

    assert metrics["true_negatives"] == 1

    assert metrics["false_positives"] == 1

    assert metrics["false_negatives"] == 1

    assert metrics["true_positives"] == 1

    assert metrics["recall"] == 0.5


def test_single_class_rejected(dataset):

    dataset["missed_production_target"] = 0

    with pytest.raises(

        ValueError,

        match="Both target classes are required"

    ):

        prepare_classification_data(
            dataset
        )


def test_best_classifier_selection():

    results = [

        {

            "model": "baseline",

            "cv_f1": 0.0,

            "cv_brier_score": 0.25
        },

        {

            "model": "forest",

            "cv_f1": 0.97,

            "cv_brier_score": 0.03
        },

        {

            "model": "boosting",

            "cv_f1": 0.95,

            "cv_brier_score": 0.02
        }
    ]

    assert select_best_classifier(
        results
    ) == "forest"


def test_classifier_candidates():

    models = create_classification_models()

    assert set(models) == {

        "dummy_prior",

        "logistic_regression",

        "random_forest",

        "gradient_boosting"
    }


def test_complete_classification_training(
    dataset
):

    train, test = train_test_split(

        dataset,

        test_size=0.25,

        random_state=42,

        stratify=dataset[
            "missed_production_target"
        ]
    )

    model, report, predictions = (

        train_production_classifier(

            train,

            test,

            folds=3
        )
    )

    assert len(predictions) == 10

    assert report["training_rows"] == 30

    assert report["test_rows"] == 10

    assert predictions[
        "miss_probability"
    ].between(0, 1).all()