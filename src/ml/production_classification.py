import hashlib
import json

from pathlib import Path

import joblib
import pandas as pd
import sklearn

from sklearn.dummy import DummyClassifier

from sklearn.linear_model import (
    LogisticRegression
)

from sklearn.ensemble import (
    RandomForestClassifier,
    GradientBoostingClassifier
)

from sklearn.pipeline import Pipeline

from sklearn.preprocessing import StandardScaler

from sklearn.model_selection import (
    StratifiedKFold,
    cross_validate
)

from sklearn.metrics import (

    accuracy_score,

    precision_score,

    recall_score,

    f1_score,

    roc_auc_score,

    brier_score_loss,

    confusion_matrix,

    make_scorer
)

from src.experiments.factory_experiments import (
    FEATURE_COLUMNS
)

from src.experiments.analyze_experiments import (
    validate_experiment_dataset
)

from src.ml.production_regression import (
    validate_regression_split
)

from src.pipeline.export_factory_run import (
    write_json
)


TARGET_COLUMN = "missed_production_target"

BASELINE_MODEL = "dummy_prior"


def prepare_classification_data(dataset):

    X = dataset[FEATURE_COLUMNS].copy()

    y = dataset[TARGET_COLUMN].copy()

    if not y.isin([0, 1]).all():

        raise ValueError(
            "Invalid classification labels"
        )

    if y.nunique() != 2:

        raise ValueError(
            "Both target classes are required"
        )

    return X, y


def create_classification_models(seed=42):

    return {

        "dummy_prior": DummyClassifier(

            strategy="prior"
        ),

        "logistic_regression": Pipeline([

            (
                "scaler",

                StandardScaler()
            ),

            (
                "classifier",

                LogisticRegression(

                    max_iter=1000,

                    random_state=seed
                )
            )
        ]),

        "random_forest": RandomForestClassifier(

            n_estimators=200,

            min_samples_leaf=2,

            random_state=seed,

            n_jobs=-1
        ),

        "gradient_boosting": GradientBoostingClassifier(

            n_estimators=150,

            learning_rate=0.05,

            max_depth=2,

            random_state=seed
        )
    }


def classification_metrics(
    actual,
    predicted,
    probabilities
):

    matrix = confusion_matrix(

        actual,

        predicted,

        labels=[0, 1]
    )

    tn, fp, fn, tp = matrix.ravel()

    return {

        "accuracy": float(

            accuracy_score(
                actual,
                predicted
            )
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

        "roc_auc": float(

            roc_auc_score(

                actual,

                probabilities
            )
        ),

        "brier_score": float(

            brier_score_loss(

                actual,

                probabilities
            )
        ),

        "true_negatives": int(tn),

        "false_positives": int(fp),

        "false_negatives": int(fn),

        "true_positives": int(tp)
    }


def evaluate_cross_validation(
    models,
    X,
    y,
    seed=42,
    folds=5
):

    cv = StratifiedKFold(

        n_splits=folds,

        shuffle=True,

        random_state=seed
    )

    scoring = {

        "accuracy": "accuracy",

        "precision": make_scorer(

            precision_score,

            zero_division=0
        ),

        "recall": make_scorer(

            recall_score,

            zero_division=0
        ),

        "f1": make_scorer(

            f1_score,

            zero_division=0
        ),

        "roc_auc": "roc_auc",

        "brier": "neg_brier_score"
    }

    results = []

    for name, model in models.items():

        scores = cross_validate(

            model,

            X,

            y,

            cv=cv,

            scoring=scoring,

            error_score="raise"
        )

        results.append({

            "model": name,

            "cv_accuracy": float(
                scores["test_accuracy"].mean()
            ),

            "cv_precision": float(
                scores["test_precision"].mean()
            ),

            "cv_recall": float(
                scores["test_recall"].mean()
            ),

            "cv_f1": float(
                scores["test_f1"].mean()
            ),

            "cv_f1_std": float(
                scores["test_f1"].std()
            ),

            "cv_roc_auc": float(
                scores["test_roc_auc"].mean()
            ),

            "cv_brier_score": float(
                -scores["test_brier"].mean()
            )
        })

    return sorted(

        results,

        key=lambda row: (

            -row["cv_f1"],

            row["cv_brier_score"]
        )
    )


def select_best_classifier(cv_results):

    return min(

        cv_results,

        key=lambda row: (

            -row["cv_f1"],

            row["cv_brier_score"]
        )

    )["model"]


def positive_probabilities(model, X):

    positive_index = list(
        model.classes_
    ).index(1)

    return model.predict_proba(
        X
    )[:, positive_index]


def train_production_classifier(
    train,
    test,
    seed=42,
    folds=5
):

    validate_regression_split(
        train,
        test
    )

    X_train, y_train = prepare_classification_data(
        train
    )

    X_test, y_test = prepare_classification_data(
        test
    )

    models = create_classification_models(
        seed
    )

    cv_results = evaluate_cross_validation(

        models,

        X_train,

        y_train,

        seed=seed,

        folds=folds
    )

    selected_name = select_best_classifier(
        cv_results
    )

    selected = models[selected_name]

    selected.fit(
        X_train,
        y_train
    )

    predictions = selected.predict(
        X_test
    )

    probabilities = positive_probabilities(

        selected,

        X_test
    )

    baseline = models[BASELINE_MODEL]

    baseline.fit(
        X_train,
        y_train
    )

    baseline_predictions = baseline.predict(
        X_test
    )

    baseline_probabilities = positive_probabilities(

        baseline,

        X_test
    )

    selected_metrics = classification_metrics(

        y_test,

        predictions,

        probabilities
    )

    baseline_metrics = classification_metrics(

        y_test,

        baseline_predictions,

        baseline_probabilities
    )

    prediction_table = test[

        [
            "experiment_id",
            "config_hash",
            *FEATURE_COLUMNS
        ]

    ].copy()

    prediction_table["actual_class"] = (
        y_test.to_numpy()
    )

    prediction_table["predicted_class"] = (
        predictions
    )

    prediction_table["miss_probability"] = (
        probabilities
    )

    prediction_table["baseline_class"] = (
        baseline_predictions
    )

    prediction_table["baseline_probability"] = (
        baseline_probabilities
    )

    report = {

        "selected_model": selected_name,

        "selection_metric": "cv_f1",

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

        selected,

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

        / "production_risk_v1"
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
            dataset_root / "training_manifest.json"
        ).read_text(
            encoding="utf-8"
        )
    )

    model, report, predictions = (

        train_production_classifier(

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

        output_root / "production_risk_model.joblib"
    )

    write_json(

        output_root / "classification_report.json",

        report
    )

    predictions.to_csv(

        output_root / "test_predictions.csv",

        index=False
    )

    print("\nCross-validation results:")

    print(

        pd.DataFrame(
            report["cross_validation"]
        ).to_string(index=False)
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