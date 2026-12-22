import json

from pathlib import Path

import duckdb
import pandas as pd
import plotly.express as px
import streamlit as st

from src.analytics.factory_diagnostics import (
    diagnose_factory_runs
)

from src.ui.factory_history_data import (
    load_factory_history,
    compare_factory_runs
)

from src.ui.factory_rca_data import (

    load_saved_factory_scenario,

    analyze_saved_factory_scenario
)


PROJECT_ROOT = Path(
    __file__
).resolve().parents[2]


FACTORY_ROOT = (

    PROJECT_ROOT

    / "data"

    / "factory"
)


DATABASE_PATH = (

    FACTORY_ROOT

    / "factory_twin.duckdb"
)


REPORT_PATH = (

    FACTORY_ROOT

    / "quality"

    / "factory_pipeline_report.json"
)


st.title("Root Cause Analysis")

st.caption(

    "Investigate operational deviations and evaluate "
    "potential causes through controlled simulations."
)


if REPORT_PATH.exists():

    pipeline_report = json.loads(

        REPORT_PATH.read_text(
            encoding="utf-8"
        )
    )

    if pipeline_report.get("status") != "success":

        st.warning(

            "The latest data pipeline failed. "
            "Update the warehouse from Factory History."
        )

        st.stop()


if not DATABASE_PATH.exists():

    st.info(

        "Save factory simulations and update "
        "the data warehouse first."
    )

    st.stop()


try:

    with duckdb.connect(

        str(DATABASE_PATH),

        read_only=True

    ) as connection:

        history = load_factory_history(
            connection
        )

except duckdb.Error as error:

    st.error(
        f"Unable to read warehouse: {error}"
    )

    st.stop()


if len(history) < 2:

    st.info(

        "At least two loaded simulations "
        "are required for root cause analysis."
    )

    st.stop()


labels = {

    row.run_id: (

        f"{row.scenario_id} · "

        f"{row.run_id[:8]}"
    )

    for row in history.itertuples()
}


options = history["run_id"].tolist()


reference_runs = history.loc[

    history["scenario_id"] == "reference",

    "run_id"

].tolist()


default_reference = (

    options.index(reference_runs[0])

    if reference_runs

    else 0
)


left, right = st.columns(2)


with left:

    reference_id = st.selectbox(

        "Reference simulation",

        options=options,

        index=default_reference,

        format_func=lambda value: labels[value]
    )


with right:

    alternative_options = [

        run_id

        for run_id in options

        if run_id != reference_id
    ]

    disruption_runs = history.loc[

        history["scenario_id"] == "disruption_test",

        "run_id"

    ].tolist()

    preferred = [

        run_id

        for run_id in disruption_runs

        if run_id in alternative_options
    ]

    default_alternative = (

        alternative_options.index(preferred[0])

        if preferred

        else 0
    )

    alternative_id = st.selectbox(

        "Alternative simulation",

        options=alternative_options,

        index=default_alternative,

        format_func=lambda value: labels[value]
    )


if st.button(

    "Run root cause analysis",

    type="primary"
):

    st.session_state[
        "factory_rca_result"
    ] = None

    try:

        with st.spinner(

            "Investigating deviations and testing "
            "counterfactual scenarios..."

        ):

            with duckdb.connect(

                str(DATABASE_PATH),

                read_only=True

            ) as connection:

                diagnostics = diagnose_factory_runs(

                    connection,

                    reference_id,

                    alternative_id
                )

                scenario = load_saved_factory_scenario(

                    connection,

                    alternative_id
                )

            counterfactual = analyze_saved_factory_scenario(

                scenario
            )

            comparison = compare_factory_runs(

                history,

                reference_id,

                alternative_id
            )

        st.session_state[
            "factory_rca_result"
        ] = {

            "reference_id": reference_id,

            "alternative_id": alternative_id,

            "diagnostics": diagnostics,

            "counterfactual": counterfactual,

            "comparison": comparison
        }

    except Exception as error:

        st.error(

            f"Root cause analysis failed: {error}"
        )


result = st.session_state.get(
    "factory_rca_result"
)


if (

    result is None

    or result["reference_id"] != reference_id

    or result["alternative_id"] != alternative_id

):

    st.info(

        "Select two simulations and "
        "run the root cause analysis."
    )

    st.stop()


report = result["counterfactual"]

diagnostics = result["diagnostics"]

observed = report["observed_outcome"]

joint = report["joint_recovery"]


st.divider()


col1, col2, col3, col4 = st.columns(4)


col1.metric(

    "Observed production",

    f"{observed['finished_products']:,.0f}"
)


col2.metric(

    "Disruptions investigated",

    report["candidates_evaluated"]
)


col3.metric(

    "Potential production recovery",

    f"{joint['production_recovery']:,.0f}"
)


col4.metric(

    "Potential delivery recovery",

    f"{joint['delivery_recovery']:,.0f}"
)


if report["replay_verified"]:

    st.success(

        "Stored simulation successfully reproduced."
    )


overview_tab, diagnostic_tab, cause_tab = st.tabs(

    [

        "KPI deviations",

        "Operational diagnostics",

        "Counterfactual analysis"
    ]
)


with overview_tab:

    st.subheader("Observed scenario differences")

    st.dataframe(

        result["comparison"].round(2),

        hide_index=True,

        width="stretch"
    )

    selected = result["comparison"].loc[

        result["comparison"]["metric"].isin([

            "Finished products",

            "Delivered units",

            "Unfulfilled units"
        ])
    ]

    chart_data = selected.melt(

        id_vars=["metric"],

        value_vars=[
            "reference",
            "alternative"
        ],

        var_name="scenario",

        value_name="units"
    )

    figure = px.bar(

        chart_data,

        x="metric",

        y="units",

        color="scenario",

        barmode="group"
    )

    st.plotly_chart(

        figure,

        width="stretch"
    )


with diagnostic_tab:

    st.subheader("Warehouse diagnostic evidence")

    structured_sections = 0

    for name, section in diagnostics.items():

        if (

            isinstance(section, list)

            and section

            and all(

                isinstance(item, dict)

                for item in section
            )
        ):

            st.markdown(

                f"#### "
                f"{name.replace('truck', 'forklift').replace('_', ' ').title()}"
            )

            frame = pd.json_normalize(
                section
            )

            for column in frame.columns:

                frame[column] = frame[column].map(

                    lambda value:

                    json.dumps(
                        value,
                        ensure_ascii=False
                    )

                    if isinstance(
                        value,
                        (dict, list)
                    )

                    else value
                )

            st.dataframe(
            frame.rename(
             columns=lambda column: column.replace(
            "truck", "forklift"
             )
            ),
            hide_index=True,
            width="stretch"
)

            structured_sections += 1

    with st.expander(

        "Complete warehouse diagnostic report",

        expanded=structured_sections == 0

    ):

        st.json(diagnostics)


with cause_tab:

    st.subheader("Ranked disruption effects")

    candidates = report["ranked_candidates"]

    if candidates:

        causes = pd.DataFrame(
            candidates
        )

        causes["resource_type"] = (
            causes["resource_type"].replace(
            {
                 "truck": "forklift",
                    "truck_stop": "forklift_stop"
            }
        )
    )                    

        display_columns = [

            "candidate_id",

            "resource_type",

            "resource_id",

            "duration_minutes",

            "production_recovery",

            "delivery_recovery",

            "fill_rate_change_pp"
        ]

        st.dataframe(

            causes.reindex(

                columns=display_columns

            ).round(2),

            hide_index=True,

            width="stretch"
        )

        figure = px.bar(

            causes,

            x="production_recovery",

            y="candidate_id",

            color="resource_type",

            orientation="h",

            labels={

                "production_recovery":
                    "Potential recovered production",

                "candidate_id":
                    "Disruption"
            }
        )

        figure.update_yaxes(

            autorange="reversed"
        )

        st.plotly_chart(

            figure,

            width="stretch"
        )

    else:

        st.info(

            "No configured disruptions found. "
            "Review the operational diagnostics "
            "for other potential explanations."
        )

    st.subheader("Combined disruption effects")

    col1, col2, col3 = st.columns(3)

    col1.metric(

        "Observed production",

        f"{observed['finished_products']:,.0f}"
    )

    col2.metric(

        "Without configured disruptions",

        f"{report['without_all_disruptions']['finished_products']:,.0f}"
    )

    col3.metric(

        "Joint production recovery",

        f"{joint['production_recovery']:,.0f}"
    )

    st.caption(

        "Individual disruption effects may interact "
        "and must not automatically be added together. "
        "These results represent controlled "
        "counterfactuals within the synthetic simulation."
    )

    with st.expander(
        "Complete counterfactual report"
    ):

        st.json(report)