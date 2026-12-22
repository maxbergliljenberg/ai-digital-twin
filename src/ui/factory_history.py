import json

from pathlib import Path

import duckdb
import pandas as pd
import plotly.express as px
import streamlit as st

from src.pipeline.run_factory_pipeline import (
    run_factory_pipeline
)

from src.ui.factory_history_data import (
    load_factory_history,
    load_factory_run_details,
    compare_factory_runs
)

from src.ui.demo_mode import public_demo_enabled

PROJECT_ROOT = Path(
    __file__
).resolve().parents[2]

DATABASE_PATH = (
    PROJECT_ROOT
    / "data"
    / "factory"
    / "factory_twin.duckdb"
)

REPORT_PATH = (
    PROJECT_ROOT
    / "data"
    / "factory"
    / "quality"
    / "factory_pipeline_report.json"
)


st.title("Factory History")

st.caption(
    "Explore and compare saved factory simulations."
)


if public_demo_enabled():

    st.info(
        "Public demo mode: the shared data "
        "warehouse is read-only."
    )

elif st.button(
    "Update data warehouse",
    type="primary"
):

    try:

        with st.spinner(
            "Processing saved factory simulations..."
        ):

            report = run_factory_pipeline(
                PROJECT_ROOT
            )

        raw = report["stages"]["raw_loading"]

        st.success(
            f"Warehouse updated. "
            f"{raw['loaded_runs']} new runs loaded. "
            f"{raw['skipped_runs']} existing runs skipped."
        )

    except Exception as error:

        st.error(
            f"Pipeline failed: {error}"
        )

        st.stop()


if REPORT_PATH.exists():

    pipeline_report = json.loads(
        REPORT_PATH.read_text(
            encoding="utf-8"
        )
    )

    if pipeline_report.get("status") != "success":

        st.warning(
            "The latest pipeline execution failed. "
            "Update the warehouse before viewing results."
        )

        st.stop()

    st.caption(
        "Latest successful pipeline: "
        + pipeline_report.get(
            "completed_at_utc",
            "Unknown"
        )
    )


if not DATABASE_PATH.exists():

    st.info(
        "Save a factory simulation and "
        "update the data warehouse."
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


if history.empty:

    st.info(
        "No saved simulations available."
    )

    st.stop()


st.subheader("Saved simulations")

st.dataframe(

    history[
        [
            "scenario_id",
            "created_at_utc",
            "finished_products",
            "delivered_units",
            "fill_rate_pct",
            "completed_transports"
        ]
    ],

    hide_index=True,

    width="stretch"
)


labels = {

    row.run_id: (
        f"{row.scenario_id} · "
        f"{row.run_id[:8]}"
    )

    for row in history.itertuples()
}


run_options = history[
    "run_id"
].tolist()


left, right = st.columns(2)


with left:

    reference_id = st.selectbox(

        "Reference simulation",

        options=run_options,

        format_func=lambda value: labels[value]
    )


with right:

    alternative_options = [

        run_id

        for run_id in run_options

        if run_id != reference_id
    ]

    alternative_id = None

    if alternative_options:

        alternative_id = st.selectbox(

            "Alternative simulation",

            options=alternative_options,

            format_func=lambda value: labels[value]
        )

    else:

        st.info(
            "Save another simulation to compare scenarios."
        )


selected = history.loc[
    history["run_id"] == reference_id
].iloc[0]


st.divider()

st.subheader("Reference performance")


col1, col2, col3, col4 = st.columns(4)


col1.metric(

    "Finished products",

    f"{selected['finished_products']:,.0f}"
)


col2.metric(

    "Completed transports",

    f"{selected['completed_transports']:,.0f}"
)


fill_rate = selected["fill_rate_pct"]


col3.metric(

    "Fill rate",

    f"{fill_rate:.2f}%"

    if pd.notna(fill_rate)

    else "N/A"
)


col4.metric(

    "Unfulfilled units",

    f"{selected['unfulfilled_units']:,.0f}"
)


with duckdb.connect(
    str(DATABASE_PATH),
    read_only=True
) as connection:

    reference_details = load_factory_run_details(
        connection,
        reference_id
    )

    alternative_details = None

    if alternative_id is not None:

        alternative_details = load_factory_run_details(
            connection,
            alternative_id
        )


if alternative_id is not None:

    st.subheader("Scenario comparison")

    comparison = compare_factory_runs(
        history,
        reference_id,
        alternative_id
    )

    st.dataframe(
        comparison.round(2),

        hide_index=True,

        width="stretch"
    )

    reference_duration = selected[
        "duration_minutes"
    ]

    alternative_duration = history.loc[
        history["run_id"] == alternative_id,
        "duration_minutes"
    ].iloc[0]

    if reference_duration != alternative_duration:

        st.warning(
            "The simulations have different durations. "
            "Absolute production and transport volumes "
            "may not be directly comparable."
        )


st.divider()

st.subheader("Daily finished production")


reference_daily = (

    reference_details["daily"]

    .groupby(
        "simulation_day",
        as_index=False
    )["finished_products"]

    .sum()
)

reference_daily["scenario"] = labels[
    reference_id
]

chart_data = reference_daily


if alternative_details is not None:

    alternative_daily = (

        alternative_details["daily"]

        .groupby(
            "simulation_day",
            as_index=False
        )["finished_products"]

        .sum()
    )

    alternative_daily["scenario"] = labels[
        alternative_id
    ]

    chart_data = pd.concat(

        [
            reference_daily,
            alternative_daily
        ],

        ignore_index=True
    )


figure = px.bar(

    chart_data,

    x="simulation_day",

    y="finished_products",

    color="scenario",

    barmode="group",

    labels={
        "simulation_day": "Day",
        "finished_products": "Finished products",
        "scenario": "Simulation"
    }
)

figure.update_xaxes(dtick=1)

st.plotly_chart(
    figure,
    width="stretch"
)


production_tab, truck_tab, job_tab = st.tabs(
    [
        "Production lines",
        "Forklift performance",
        "Transport jobs"
    ]
)


with production_tab:

    st.dataframe(

        reference_details["daily"].drop(
            columns=["run_id"]
        ),

        hide_index=True,

        width="stretch"
    )


with truck_tab:

    trucks = reference_details["trucks"]

    figure = px.bar(

        trucks,

        x="truck_id",

        y="completed_jobs",

        color="truck_id",

        labels={
            "truck_id": "Forklift",
            "completed_jobs": "Completed jobs"
        }
    )

    figure.update_layout(
        showlegend=False
    )

    st.plotly_chart(
        figure,
        width="stretch"
    )

    st.dataframe(
        trucks.drop(columns=["run_id"]).rename(
            columns=lambda column: column.replace(
                "truck", "forklift"
            )
        ),
        hide_index=True,
        width="stretch"
    )


with job_tab:

    st.dataframe(

        reference_details["jobs"].rename(
    columns=lambda column: column.replace(
        "truck", "forklift"
    )
),

        hide_index=True,

        width="stretch"
    )