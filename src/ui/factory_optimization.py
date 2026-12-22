import json

from pathlib import Path

import duckdb
import pandas as pd
import plotly.express as px
import streamlit as st
import yaml

from src.ui.factory_history_data import (
    load_factory_history
)

from src.ui.factory_optimization_data import (

    load_optimization_scenario,

    optimize_saved_scenario
)

from src.ui.demo_mode import public_demo_enabled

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


st.title("Optimization")

st.caption(

    "Evaluate overtime strategies and identify "
    "the lowest-cost feasible production recovery plan."
)


if REPORT_PATH.exists():

    pipeline_report = json.loads(

        REPORT_PATH.read_text(
            encoding="utf-8"
        )
    )

    if pipeline_report.get("status") != "success":

        st.warning(

            "Update the data warehouse "
            "before running optimization."
        )

        st.stop()


if not DATABASE_PATH.exists():

    st.info(

        "Save a factory simulation and "
        "update the data warehouse first."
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


labels = {

    row.run_id: (

        f"{row.scenario_id} · "

        f"{row.run_id[:8]}"
    )

    for row in history.itertuples()
}


options = history["run_id"].tolist()


disruption_runs = history.loc[

    history["scenario_id"] == "disruption_test",

    "run_id"

].tolist()


default_index = (

    options.index(disruption_runs[0])

    if disruption_runs

    else 0
)


selected_run = st.selectbox(

    "Simulation to optimize",

    options=options,

    index=default_index,

    format_func=lambda value: labels[value]
)


try:

    with duckdb.connect(

        str(DATABASE_PATH),

        read_only=True

    ) as connection:

        scenario = load_optimization_scenario(

            connection,

            selected_run
        )

except Exception as error:

    st.error(str(error))

    st.stop()


config = scenario["config"]

metrics = scenario["stored_result"]["metrics"]


line_options = [

    line["line_id"]

    for line in config["production_lines"]

    if line["role"] == "component"
]


if not line_options:

    st.warning(

        "No component production lines available."
    )

    st.stop()


affected_lines = [

    stop["line_id"]

    for stop in config.get(

        "disruptions",

        {}

    ).get(

        "line_stops",

        []
    )

    if stop["line_id"] in line_options
]


default_line = (

    line_options.index(affected_lines[0])

    if affected_lines

    else 0
)


st.subheader("Saved scenario")


col1, col2, col3 = st.columns(3)


col1.metric(

    "Finished products",

    f"{metrics['finished_products']:,.0f}"
)


fill_rate = metrics["fill_rate_pct"]


col2.metric(

    "Fill rate",

    f"{fill_rate:.2f}%"

    if fill_rate is not None

    else "N/A"
)


col3.metric(

    "Unfulfilled units",

    f"{metrics['unfulfilled_units']:,.0f}"
)


st.divider()

st.subheader("Optimization constraints")


st.caption(

    "Existing overtime is cleared before optimization. "
    "The configured disruptions and other factory "
    "conditions are preserved."
)


default_target = max(

    1,

    int(

        metrics["ordered_units"]

        or metrics["finished_products"]
    )
)


with st.form(
    "factory_overtime_optimization"
):

    affected_line = st.selectbox(

        "Affected production line",

        options=line_options,

        index=default_line
    )

    production_target = st.number_input(

        "Production target",

        min_value=1,

        value=default_target,

        step=1
    )

    max_hours = st.number_input(

        "Maximum Saturday overtime (hours)",

        min_value=0,

        max_value=8 if public_demo_enabled() else 24,

        value=8,

        step=1
    )

    enforce_fill_rate = st.checkbox(

        "Require minimum fill rate",

        value=False
    )

    minimum_fill_rate = st.number_input(

        "Minimum fill rate (%)",

        min_value=0.0,

        max_value=100.0,

        value=95.0,

        step=0.5
    )

    submitted = st.form_submit_button(

        "Optimize overtime",

        type="primary"
    )


if submitted and public_demo_enabled() and max_hours > 8:

    st.warning(
        "Public demo: maximum 8 hours of Saturday overtime."
    )

elif submitted:

    st.session_state[
        "factory_optimization_result"
    ] = None

    try:

        with st.spinner(

            "Evaluating overtime strategies "
            "with the simulation engine..."

        ):

            result = optimize_saved_scenario(

                scenario,

                affected_line=affected_line,

                production_target=production_target,

                max_saturday_hours=max_hours,

                minimum_fill_rate_pct=(

                    minimum_fill_rate

                    if enforce_fill_rate

                    else None
                )
            )

        st.session_state[
            "factory_optimization_result"
        ] = {

            "run_id": selected_run,

            "production_target":
                production_target,

            "affected_line":
                affected_line,

            "optimization": result
        }

    except Exception as error:

        st.error(

            f"Optimization failed: {error}"
        )


stored = st.session_state.get(
    "factory_optimization_result"
)


if (

    stored is None

    or stored["run_id"] != selected_run

):

    st.info(

        "Select the optimization constraints "
        "and run the optimizer."
    )

    st.stop()


result = stored["optimization"]

comparison = result["comparison"].copy()

comparison["strategy_id"] = (
    comparison["strategy_id"].str.replace(
        "truck", "forklift", regex=False
    )
)

best = result["best_candidate"]


st.divider()

st.subheader("Recommended strategy")


st.caption(

    f"Target: {stored['production_target']:,} products | "

    f"Affected line: {stored['affected_line']}"
)


if best is None:

    st.warning(

        "No evaluated strategy satisfies "
        "all selected constraints."
    )

else:

    st.success(

        f"Best feasible evaluated strategy: "

        f"{best['strategy_id'].replace('truck', 'forklift')}"
    )

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(

        "Saturday overtime",

        f"{best['saturday_hours']} h"
    )

    col2.metric(

        "Finished products",

        f"{best['finished_products']:,.0f}"
    )

    col3.metric(

        "Production surplus",

        f"{best['production_surplus']:,.0f}"
    )

    if best["production_surplus"] > 0:

        st.caption(
        "The production target is a minimum requirement, "
        "not a production limit. Overtime is evaluated "
        "in one-hour increments, which means the lowest-cost "
        "feasible strategy may produce more units than required."
        )

    best_fill_rate = best["fill_rate_pct"]

    col4.metric(

        "Fill rate",

        f"{best_fill_rate:.2f}%"

        if best_fill_rate is not None

        else "N/A"
    )

    col1, col2, col3 = st.columns(3)

    col1.metric(

        "Overtime premium",

        f"{best['total_overtime_cost']:,.0f}"
    )

    col2.metric(

        "Incremental activity cost",

        f"{best['incremental_activity_cost']:,.0f}"
    )

    col3.metric(

        "Total activity cost",

        f"{best['total_activity_cost']:,.0f}"
    )

    st.caption(

        "Costs use the synthetic economic assumptions "
        "saved with the selected simulation."
    )


st.subheader("Production recovery")

figure = px.line(

    comparison,

    x="saturday_hours",

    y="finished_products",

    color="strategy_id",

    markers=True,

    labels={

        "saturday_hours": "Saturday overtime (hours)",

        "finished_products": "Finished products",

        "strategy_id": "Strategy"
    }
)


figure.add_hline(

    y=stored["production_target"],

    line_dash="dash",

    annotation_text="Production target"
)


st.plotly_chart(

    figure,

    width="stretch"
)


st.subheader("Economic comparison")


figure = px.scatter(

    comparison,

    x="total_activity_cost",

    y="finished_products",

    color="feasible",

    symbol="strategy_id",

    hover_data=[

        "saturday_hours",

        "total_overtime_cost",

        "fill_rate_pct"
    ],

    labels={

        "total_activity_cost": "Total activity cost",

        "finished_products": "Finished products",

        "feasible": "Meets constraints"
    }
)


figure.add_hline(

    y=stored["production_target"],

    line_dash="dash"
)


st.plotly_chart(

    figure,

    width="stretch"
)


st.subheader("All evaluated strategies")


st.dataframe(
    comparison.sort_values(
        ["feasible", "total_activity_cost"],
        ascending=[False, True]
    ).round(2).rename(
        columns=lambda column: column.replace(
            "truck", "forklift"
        )
    ),
    hide_index=True,
    width="stretch"
)


if result["best_config"] is not None:

    st.subheader("Export optimized configuration")

    st.download_button(

        "Download optimized factory YAML",

        data=yaml.safe_dump(

            result["best_config"],

            sort_keys=False
        ),

        file_name="optimized_factory.yaml",

        mime="text/yaml"
    )

    st.caption(

        "The original saved simulation and Factory "
        "Builder configuration are not modified."
    )


st.caption(

    "The recommendation is the lowest-cost feasible "
    "alternative among the tested strategies, "
    "not a guaranteed global optimum."
)