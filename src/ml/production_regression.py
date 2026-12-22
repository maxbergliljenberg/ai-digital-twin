import hashlib
import json

from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn

from sklearn.dummy import DummyRegressor

from sklearn.linear_model import (
    LinearRegression
)

from sklearn.ensemble import (
    RandomForestRegressor,
    GradientBoostingRegressor
)

from sklearn.model_selection import (
    KFold,
    cross_validate
)

from sklearn.metrics import (
    mean_absolute_error,
    mean_squared_error,
    r2_score
)

from src.experiments.factory_experiments import (
    FEATURE_COLUMNS
)

from src.experiments.analyze_experiments import (
    validate_experiment_dataset
)

from src.pipeline.export_factory_run import (
    write_json
)


TARGET_COLUMN = "finished_products"

BASELINE_MODEL = "dummy_median"


def prepare_regression_data(dataset):

    X = dataset[FEATURE_COLUMNS].copy()

    y = dataset[TARGET_COLUMN].copy()

    if not np.isfinite(
        X.to_numpy(dtype=float)
    ).all():

        raise ValueError(
            "Invalid regression features"
        )

    if not np.isfinite(
        y.to_numpy(dtype=float)
    ).all():

        raise ValueError(
            "Invalid regression target"
        )

    return X, y


def validate_regression_split(train, test):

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
            "Configuration overlap between train and test"
        )

    train_features = set(

        train[FEATURE_COLUMNS].itertuples(

            index=False,

            name=None
        )
    )

    test_features = set(

        test[FEATURE_COLUMNS].itertuples(

            index=False,

            name=None
        )
    )

    if train_features.intersection(
        test_features
    ):

        raise ValueError(
            "Feature overlap between train and test"
        )


def create_regression_models(seed=42):

    return {

        "dummy_median": DummyRegressor(

            strategy="median"
        ),

        "linear_regression": LinearRegression(),

        "random_forest": RandomForestRegressor(

            n_estimators=200,

            min_samples_leaf=2,

            random_state=seed,

            n_jobs=-1
        ),

        "gradient_boosting": GradientBoostingRegressor(

            n_estimators=150,

            learning_rate=0.05,

            max_depth=2,

            random_state=seed
        )
    }


def regression_metrics(actual, predicted):

    return {

        "mae": float(

            mean_absolute_error(
                actual,
                predicted
            )
        ),

        "rmse": float(

            np.sqrt(

                mean_squared_error(
                    actual,
                    predicted
                )
            )
        ),

        "r2": float(

            r2_score(
                actual,
                predicted
            )
        )
    }


def evaluate_cross_validation(
    models,
    X,
    y,
    seed=42,
    folds=5
):

    cv = KFold(

        n_splits=folds,

        shuffle=True,

        random_state=seed
    )

    results = []

    for name, model in models.items():

        scores = cross_validate(

            model,

            X,

            y,

            cv=cv,

            scoring={

                "mae":
                    "neg_mean_absolute_error",

                "rmse":
                    "neg_root_mean_squared_error",

                "r2":
                    "r2"
            },

            error_score="raise"
        )

        results.append({

            "model": name,

            "cv_mae": float(
                -scores["test_mae"].mean()
            ),

            "cv_mae_std": float(
                scores["test_mae"].std()
            ),

            "cv_rmse": float(
                -scores["test_rmse"].mean()
            ),

            "cv_r2": float(
                scores["test_r2"].mean()
            )

        })

    return sorted(

        results,

        key=lambda row: row["cv_mae"]
    )


def select_best_model(cv_results):

    return min(

        cv_results,

        key=lambda row: row["cv_mae"]

    )["model"]


def train_production_regression(
    train,
    test,
    seed=42,
    folds=5
):

    validate_regression_split(
        train,
        test
    )

    X_train, y_train = prepare_regression_data(
        train
    )

    X_test, y_test = prepare_regression_data(
        test
    )

    models = create_regression_models(
        seed
    )

    cv_results = evaluate_cross_validation(

        models,

        X_train,

        y_train,

        seed=seed,

        folds=folds
    )

    selected_name = select_best_model(
        cv_results
    )

    selected_model = models[
        selected_name
    ]

    selected_model.fit(
        X_train,
        y_train
    )

    predictions = selected_model.predict(
        X_test
    )

    baseline = models[
        BASELINE_MODEL
    ]

    baseline.fit(
        X_train,
        y_train
    )

    baseline_predictions = baseline.predict(
        X_test
    )

    selected_metrics = regression_metrics(

        y_test,

        predictions
    )

    baseline_metrics = regression_metrics(

        y_test,

        baseline_predictions
    )

    prediction_table = test[
        [
            "experiment_id",
            "config_hash",
            *FEATURE_COLUMNS
        ]
    ].copy()

    prediction_table["actual_production"] = (
        y_test.to_numpy()
    )

    prediction_table["predicted_production"] = (
        predictions
    )

    prediction_table["baseline_prediction"] = (
        baseline_predictions
    )

    prediction_table["prediction_error"] = (

        predictions

        - y_test.to_numpy()
    )

    prediction_table["absolute_error"] = (

        prediction_table["prediction_error"].abs()
    )

    report = {

        "selected_model": selected_name,

        "selection_metric": "cv_mae",

        "target": TARGET_COLUMN,

        "features": FEATURE_COLUMNS,

        "training_rows": len(train),

        "test_rows": len(test),

        "random_seed": seed,

        "cv_folds": folds,

        "cross_validation": cv_results,

        "selected_test_metrics":
            selected_metrics,

        "baseline_test_metrics":
            baseline_metrics
    }

    return (

        selected_model,

        report,

        prediction_table
    )


if __name__ == "__main__":

    project_root = Path(
        __file__
    ).resolve().parents[2]

    dataset_root = (

        project_root

        / "data"

        / "factory"

        / "experiments"

        / "training_001"
    )

    output_root = (

        project_root

        / "data"

        / "factory"

        / "models"

        / "production_regression_v1"
    )

    train_path = (
        dataset_root / "training_data.csv"
    )

    test_path = (
        dataset_root / "test_data.csv"
    )

    train = pd.read_csv(train_path)

    test = pd.read_csv(test_path)

    validate_experiment_dataset(train)

    validate_experiment_dataset(test)

    manifest = json.loads(

        (
            dataset_root
            / "training_manifest.json"
        ).read_text(
            encoding="utf-8"
        )
    )

    model, report, predictions = (

        train_production_regression(

            train,

            test,

            seed=42,

            folds=5
        )
    )

    output_root.mkdir(

        parents=True,

        exist_ok=True
    )

    report["base_config_hash"] = (
        manifest["base_config_hash"]
    )

    report["sklearn_version"] = (
        sklearn.__version__
    )

    report["training_data_hash"] = (

        hashlib.sha256(
            train_path.read_bytes()
        ).hexdigest()
    )

    report["test_data_hash"] = (

        hashlib.sha256(
            test_path.read_bytes()
        ).hexdigest()
    )

    joblib.dump(

        {
            "model": model,

            "model_name":
                report["selected_model"],

            "feature_columns":
                FEATURE_COLUMNS,

            "target":
                TARGET_COLUMN,

            "base_config_hash":
                manifest["base_config_hash"],

            "sklearn_version":
                sklearn.__version__
        },

        output_root / "production_model.joblib"
    )

    write_json(

        output_root / "regression_report.json",

        report
    )

    predictions.to_csv(

        output_root / "test_predictions.csv",

        index=False
    )

    comparison = pd.DataFrame(
        report["cross_validation"]
    )

    print("\nCross-validation results:")

    print(
        comparison.to_string(index=False)
    )

    print(
        "\nSelected model:",

        report["selected_model"]
    )

    print("\nSelected model test metrics:")

    print(

        json.dumps(

            report["selected_test_metrics"],

            indent=2
        )
    )

    print("\nBaseline test metrics:")

    print(

        json.dumps(

            report["baseline_test_metrics"],

            indent=2
        )
    )

    print(f"\nModel output: {output_root}")