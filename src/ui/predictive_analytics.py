import json

from pathlib import Path

import joblib
import pandas as pd
import plotly.express as px
import sklearn
import streamlit as st

from src.ml.factory_prediction import (
    predict_factory_performance,
    compare_with_simulation
)


PROJECT_ROOT = Path(
    __file__
).resolve().parents[2]


FACTORY_ROOT = (

    PROJECT_ROOT

    / "data"

    / "factory"
)


MODEL_ROOT = FACTORY_ROOT / "models"


REGRESSION_PATH = (

    MODEL_ROOT

    / "production_regression_v1"

    / "production_model.joblib"
)


CLASSIFIER_PATH = (

    MODEL_ROOT

    / "production_risk_v1"

    / "production_risk_model.joblib"
)


BASE_CONFIG_PATH = (

    FACTORY_ROOT

    / "experiments"

    / "training_001"

    / "base_config.json"
)


STRESS_REPORT_PATH = (

    MODEL_ROOT

    / "stress_test_v1"

    / "stress_test_report.json"
)


st.title("Predictive Analytics")

st.caption(

    "Machine learning predictions for "
    "the reference factory."
)


st.info(

    "These models were trained on the original "
    "reference factory. They do not automatically "
    "generalize to custom Factory Builder configurations."
)

with st.expander("Why the door line and forklift TRUCK_02?"):

    st.markdown("""
    The machine learning models were developed using
    300 unique simulation experiments based on the
    reference factory.

    The dataset was divided into 240 training observations
    and 60 test observations.

    The experiments varied six parameters:

    - Customer demand.
    - Door production cycle time (LINE_02).
    - Loaded transport time.
    - Production downtime on LINE_02.
    - Forklift downtime for TRUCK_02.
    - Saturday overtime.

    LINE_02 was selected because it was central to
    the project's original disruption scenario.

    Although the experiments focus on specific resources,
    the models predict total factory production and
    the risk of missing the production target.

    Changes to other production lines or forklifts
    are outside the models' training scope.

    Use Scenario Simulator to investigate changes
    that are not supported by these models.

    Extending the prediction capabilities would require
    additional simulation experiments, model training
    and validation.
    """)

required_files = [

    REGRESSION_PATH,

    CLASSIFIER_PATH,

    BASE_CONFIG_PATH
]


if not all(
    path.exists()

    for path in required_files
):

    st.warning(

        "Train the production regression and "
        "classification models before using this page."
    )

    st.stop()


base_config = json.loads(

    BASE_CONFIG_PATH.read_text(
        encoding="utf-8"
    )
)


st.subheader("Scenario parameters")


with st.form("ml_prediction_form"):

    left, right = st.columns(2)

    with left:

        demand_pct = st.number_input(

            "Demand (%)",

            min_value=65.0,

            max_value=140.0,

            value=100.0,

            step=5.0
        )

        cycle_pct = st.number_input(

            "Door line cycle time (%)",

            min_value=70.0,

            max_value=130.0,

            value=100.0,

            step=2.5
        )

        transport_pct = st.number_input(

            "Loaded transport time (%)",

            min_value=65.0,

            max_value=150.0,

            value=100.0,

            step=5.0
        )

    with right:

        line_stop = st.number_input(

            "LINE_02 downtime (minutes)",

            min_value=0,

            max_value=960,

            value=0,

            step=60
        )

        truck_stop = st.number_input(

            "Forklift downtime — TRUCK_02 (minutes)",

            min_value=0,

            max_value=720,

            value=0,

            step=60
        )

        saturday_hours = st.number_input(

            "Saturday overtime (hours)",

            min_value=0,

            max_value=12,

            value=0,

            step=1
        )

    generate_prediction = st.form_submit_button(

        "Generate prediction",

        type="primary"
    )


if generate_prediction:

    st.session_state[
        "factory_ml_prediction"
    ] = None

    st.session_state[
        "factory_ml_actual"
    ] = None

    parameters = {

        "demand_multiplier":
            demand_pct / 100,

        "door_cycle_multiplier":
            cycle_pct / 100,

        "loaded_transport_multiplier":
            transport_pct / 100,

        "line_stop_minutes":
            line_stop,

        "truck_stop_minutes":
            truck_stop,

        "saturday_hours":
            saturday_hours
    }

    try:

        regression_bundle = joblib.load(
            REGRESSION_PATH
        )

        classifier_bundle = joblib.load(
            CLASSIFIER_PATH
        )

        for bundle in [

            regression_bundle,

            classifier_bundle
        ]:

            if bundle["sklearn_version"] != (
                sklearn.__version__
            ):

                raise ValueError(

                    "Scikit-learn version mismatch. "
                    "Retrain the models."
                )

        prediction = predict_factory_performance(

            base_config,

            parameters,

            regression_bundle,

            classifier_bundle
        )

        st.session_state[
            "factory_ml_prediction"
        ] = prediction

    except Exception as error:

        st.error(

            f"Prediction failed: {error}"
        )


prediction = st.session_state.get(
    "factory_ml_prediction"
)


if prediction is None:

    st.stop()


st.divider()

st.subheader("Production forecast")


domain = prediction["feature_domain"]


if domain == "unseen_grid":

    st.success(

        "Parameters use levels represented "
        "in the training design."
    )

elif domain == "interpolation":

    st.warning(

        "Interpolation: one or more parameter values "
        "were not individual levels in the training design."
    )

else:

    st.warning(

        "Extrapolation: parameters are outside "
        "the training ranges. Verify the prediction "
        "with the simulation before making decisions."
    )


col1, col2, col3, col4 = st.columns(4)


col1.metric(

    "Predicted production",

    f"{prediction['rounded_production']:,.0f}"
)


col2.metric(

    "Production target",

    f"{prediction['production_target']:,.0f}"
)


col3.metric(

    "Predicted gap",

    f"{prediction['predicted_production_gap']:,.0f}"
)


col4.metric(

    "Model risk score",

    f"{100 * prediction['miss_probability']:.1f}%"
)


if prediction["predicted_missed_target"]:

    st.warning(

        "Classification: production target at risk."
    )

else:

    st.success(

        "Classification: production target achieved."
    )


st.caption(

    "The risk score is an uncalibrated model "
    "probability for the synthetic scenario, "
    "not a verified real-world risk estimate."
)


if (

    prediction["predicted_missed_target"]

    != prediction["regression_based_class"]

):

    st.warning(

        "The regression and classification models "
        "disagree about the production target."
    )


if STRESS_REPORT_PATH.exists():

    stress_report = json.loads(

        STRESS_REPORT_PATH.read_text(
            encoding="utf-8"
        )
    )

    benchmark = stress_report.get(
        domain,
        {}
    )

    if benchmark:

        st.metric(

            "Stress-test MAE for this domain",

            f"{benchmark['regression']['mae']:.2f}"
        )

        st.caption(

            f"Based on "

            f"{benchmark['experiments']} stress experiments. "

            "This is an observed average error, "

            "not a confidence interval or maximum error."
        )


st.subheader("Validate against simulation")


if st.button(
    "Run full simulation"
):

    st.session_state[
        "factory_ml_actual"
    ] = None

    try:

        with st.spinner(

            "Simulating reference factory..."

        ):

            actual = compare_with_simulation(

                base_config,

                prediction
            )

        st.session_state[
            "factory_ml_actual"
        ] = actual

    except Exception as error:

        st.error(
            f"Simulation failed: {error}"
        )


actual = st.session_state.get(
    "factory_ml_actual"
)


if actual is not None:

    col1, col2, col3 = st.columns(3)

    col1.metric(

        "Actual production",

        f"{actual['actual_production']:,.0f}"
    )

    col2.metric(

        "Absolute prediction error",

        f"{actual['absolute_error']:.2f}"
    )

    fill_rate = actual[
        "actual_fill_rate_pct"
    ]

    col3.metric(

        "Actual fill rate",

        f"{fill_rate:.2f}%"

        if fill_rate is not None

        else "N/A"
    )

    comparison = pd.DataFrame({

        "Result": [

            "ML prediction",

            "Simulation",

            "Production target"
        ],

        "Finished products": [

            actual["predicted_production"],

            actual["actual_production"],

            prediction["production_target"]
        ]
    })

    figure = px.bar(

        comparison,

        x="Result",

        y="Finished products",

        color="Result"
    )

    figure.update_layout(
        showlegend=False
    )

    st.plotly_chart(

        figure,

        width="stretch"
    )

    if actual["correct_classification"]:

        st.success(
            "Classification verified against simulation."
        )

    else:

        st.error(
            "Classification did not match simulation."
        )


with st.expander("Prediction parameters"):

    st.json(
        prediction["parameters"]
    )