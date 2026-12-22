from copy import deepcopy
from math import ceil
from pathlib import Path
from uuid import uuid4

import duckdb
import pandas as pd
import plotly.express as px
import streamlit as st

from src.simulation.factory_engine import run_factory
from src.simulation.factory_scenarios import apply_overtime
from src.ui.factory_rca_data import load_saved_factory_scenario


PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATABASE_PATH = (
    PROJECT_ROOT
    / "data"
    / "factory"
    / "factory_twin.duckdb"
)


def daily_finished_production(result, minutes_per_day):

    number_of_days = ceil(
        result["duration_minutes"] / minutes_per_day
    )

    production = {
        day: 0
        for day in range(1, number_of_days + 1)
    }

    for event in result["events"]:

        if (
            event["event_type"] == "production_completed"
            and event.get("is_final_line", False)
        ):

            day = max(
                1,
                ceil(
                    event["time_minutes"] / minutes_per_day
                )
            )

            production[day] += event["quantity"]

    return pd.DataFrame({
        "day": list(production.keys()),
        "finished_products": list(production.values())
    })


st.title("Scenario Simulator")

st.caption(
    "Compare alternative factory configurations "
    "without modifying saved simulations."
)


if not DATABASE_PATH.exists():

    st.info("No factory data warehouse available.")
    st.stop()


with duckdb.connect(
    str(DATABASE_PATH),
    read_only=True
) as connection:

    scenarios = connection.execute(
        """
        SELECT
            run_id,
            scenario_id,
            created_at_utc

        FROM factory_warehouse.dim_run

        ORDER BY created_at_utc DESC
        """
    ).df()

    if scenarios.empty:

        st.info("No saved factory simulations available.")
        st.stop()

    labels = {
        row.run_id: (
            f"{row.scenario_id} · "
            f"{row.run_id[:8]}"
        )
        for row in scenarios.itertuples()
    }

    options = scenarios["run_id"].tolist()

    reference_runs = scenarios.loc[
        scenarios["scenario_id"] == "reference",
        "run_id"
    ].tolist()

    default_index = (
        options.index(reference_runs[0])
        if reference_runs else 0
    )

    selected_run = st.selectbox(
        "Select base factory simulation",
        options=options,
        index=default_index,
        format_func=lambda value: labels[value],
        key="scenario_factory_run"
    )

    saved = load_saved_factory_scenario(
        connection,
        selected_run
    )


base_config = deepcopy(saved["config"])

duration = int(saved["duration_minutes"])

alternative_config = deepcopy(base_config)

lines = alternative_config["production_lines"]

trucks = alternative_config["trucks"]

line_ids = [
    line["line_id"]
    for line in lines
]

truck_ids = [
    truck["truck_id"]
    for truck in trucks
]


st.divider()

st.subheader("Production parameters")

selected_line = st.selectbox(
    "Production line",
    options=line_ids,
    key=f"scenario_line_{selected_run}"
)

line = next(
    line for line in lines
    if line["line_id"] == selected_line
)

line["cycle_time_seconds"] = st.number_input(
    "Cycle time (seconds)",
    min_value=0.1,
    value=float(line["cycle_time_seconds"]),
    step=1.0,
    key=f"cycle_{selected_run}_{selected_line}"
)


st.subheader("Input material buffers")

input_locations = list(dict.fromkeys(
    item["location_id"]
    for item in line["inputs"]
))

if input_locations:

    selected_location = st.selectbox(
        "Input material location",
        options=input_locations,
        key=f"input_{selected_run}_{selected_line}"
    )

    location = alternative_config[
        "locations"
    ][selected_location]

    st.write(
        f"Material: {location['material_id']}"
    )

    st.write(
        f"Initial inventory: {location['initial_units']}"
    )

    change_capacity = st.checkbox(
        "Change input buffer capacity",
        key=f"buffer_{selected_run}_{selected_location}"
    )

    if change_capacity:

        minimum_capacity = max(
            1,
            int(location["initial_units"])
        )

        current_capacity = location["capacity_units"]

        default_capacity = (
            max(minimum_capacity, int(current_capacity))
            if current_capacity is not None
            else minimum_capacity
        )

        location["capacity_units"] = st.number_input(
            "Buffer capacity (units)",
            min_value=minimum_capacity,
            value=default_capacity,
            step=1,
            key=f"capacity_{selected_run}_{selected_location}"
        )

    else:

        st.write(
            "Current capacity:",
            location["capacity_units"]
            if location["capacity_units"] is not None
            else "Unlimited"
        )

else:

    st.info("This line has no configured input locations.")


st.divider()

st.subheader("Production disruption")

st.caption(
    "Time is measured in minutes from simulation start. "
    "In the standard weekly factory, 1440 represents "
    "Tuesday at 00:00."
)

line_stop_start = st.number_input(
    "Production stop start (minutes)",
    min_value=0,
    max_value=duration - 1,
    value=min(1440, duration - 1),
    step=60,
    key=f"line_start_{selected_run}_{selected_line}"
)

line_stop_duration = st.number_input(
    "Production stop duration (minutes)",
    min_value=0,
    max_value=duration - line_stop_start,
    value=0,
    step=60,
    key=f"line_duration_{selected_run}_{selected_line}"
)

disruptions = alternative_config.setdefault(
    "disruptions",
    {}
)

if line_stop_duration > 0:

    disruptions.setdefault(
        "line_stops",
        []
    ).append({
        "disruption_id": f"LINE_STOP_{uuid4().hex[:8]}",
        "line_id": selected_line,
        "start_minutes": line_stop_start,
        "duration_minutes": line_stop_duration
    })


st.divider()

st.subheader("Transport disruption")

if truck_ids:

    selected_truck = st.selectbox(
        "Forklift",
        options=truck_ids,
        key=f"scenario_truck_{selected_run}"
    )

    truck_stop_start = st.number_input(
        "Forklift stop start (minutes)",
        min_value=0,
        max_value=duration - 1,
        value=min(2880, duration - 1),
        step=60,
        key=f"truck_start_{selected_run}"
    )

    truck_stop_duration = st.number_input(
        "Truck stop duration (minutes)",
        min_value=0,
        max_value=duration - truck_stop_start,
        value=0,
        step=60,
        key=f"truck_duration_{selected_run}"
    )

    if truck_stop_duration > 0:

        disruptions.setdefault(
            "truck_stops",
            []
        ).append({
            "disruption_id": f"TRUCK_STOP_{uuid4().hex[:8]}",
            "truck_id": selected_truck,
            "start_minutes": truck_stop_start,
            "duration_minutes": truck_stop_duration
        })

else:

    st.info("No Forklift configured.")


st.divider()

st.subheader("Weekend overtime")

change_overtime = st.checkbox(
    "Replace existing weekend overtime",
    key=f"scenario_overtime_{selected_run}"
)

if change_overtime:

    overtime_lines = st.multiselect(
        "Production lines working overtime",
        options=line_ids,
        default=line_ids
    )

    overtime_trucks = st.multiselect(
        "Forklift working overtime",
        options=truck_ids,
        default=truck_ids
    )

    col1, col2 = st.columns(2)

    saturday_hours = col1.slider(
        "Saturday hours",
        min_value=0,
        max_value=24,
        value=0
    )

    sunday_hours = col2.slider(
        "Sunday hours",
        min_value=0,
        max_value=24,
        value=0
    )


st.divider()

if st.button(
    "Run scenario comparison",
    type="primary"
):

    try:

        if change_overtime:

            for resource in lines + trucks:

                resource["overtime"] = {
                    "saturday_hours": 0,
                    "sunday_hours": 0
                }

            alternative_config = apply_overtime(
                alternative_config,
                line_ids=overtime_lines,
                truck_ids=overtime_trucks,
                saturday_hours=saturday_hours,
                sunday_hours=sunday_hours
            )

        with st.spinner("Running factory simulations..."):

            reference = run_factory(
                base_config,
                duration_minutes=duration
            )

            alternative = run_factory(
                alternative_config,
                duration_minutes=duration
            )

    except ValueError as error:

        st.error(f"Invalid scenario: {error}")
        st.stop()

    reference_metrics = reference["metrics"]

    alternative_metrics = alternative["metrics"]

    st.subheader("Scenario results")

    production_difference = (
        alternative_metrics["finished_products"]
        - reference_metrics["finished_products"]
    )

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Reference production",
        f"{reference_metrics['finished_products']:,.0f}"
    )

    col2.metric(
        "Alternative production",
        f"{alternative_metrics['finished_products']:,.0f}",
        delta=f"{production_difference:+,.0f}"
    )

    fill_rate = alternative_metrics["fill_rate_pct"]

    col3.metric(
        "Alternative fill rate",
        f"{fill_rate:.2f}%"
        if fill_rate is not None
        else "N/A"
    )

    metric_definitions = [
        ("Finished products", "finished_products", "Units"),
        ("Delivered units", "delivered_units", "Units"),
        ("Unfulfilled units", "unfulfilled_units", "Units"),
        ("Fill rate", "fill_rate_pct", "Percentage points"),
        (
            "Completed transports",
            "completed_transports",
            "Jobs"
        ),
        (
            "Cross-area transports",
            "cross_area_transports",
            "Jobs"
        ),
        (
            "Material shortage events",
            "material_shortage_events",
            "Events"
        ),
        (
            "Output blocked events",
            "output_blocked_events",
            "Events"
        )
    ]

    rows = []

    for label, key, unit in metric_definitions:

        before = reference_metrics[key]
        after = alternative_metrics[key]

        difference = (
            round(after - before, 2)
            if before is not None and after is not None
            else None
        )

        rows.append({
            "Metric": label,
            "Reference": (
                round(before, 2)
                if before is not None else None
            ),
            "Alternative": (
                round(after, 2)
                if after is not None else None
            ),
            "Difference": difference,
            "Difference unit": unit
        })

    comparison = pd.DataFrame(rows)

    st.dataframe(
        comparison,
        hide_index=True,
        width="stretch"
    )

    st.subheader("Cumulative finished production")

    minutes_per_day = base_config[
        "simulation"
    ]["minutes_per_day"]

    reference_daily = daily_finished_production(
        reference,
        minutes_per_day
    )

    alternative_daily = daily_finished_production(
        alternative,
        minutes_per_day
    )

    if (
        reference_daily["finished_products"].sum()
        != reference_metrics["finished_products"]
        or alternative_daily["finished_products"].sum()
        != alternative_metrics["finished_products"]
    ):

        st.warning(
            "Daily production could not be reconciled "
            "with the simulation totals."
        )

    else:

        reference_daily["scenario"] = "Reference"

        alternative_daily["scenario"] = "Alternative"

        daily = pd.concat(
            [reference_daily, alternative_daily],
            ignore_index=True
        )

        daily["cumulative_production"] = (
            daily.groupby("scenario")[
                "finished_products"
            ].cumsum()
        )

        figure = px.line(
            daily,
            x="day",
            y="cumulative_production",
            color="scenario",
            markers=True,
            color_discrete_map={
                "Reference": "#8BAFBF",
                "Alternative": "#A9EAD2"
            },
            labels={
                "day": "Simulation day",
                "cumulative_production": "Finished products",
                "scenario": "Scenario"
            }
        )

        figure.update_xaxes(dtick=1)

        st.plotly_chart(
            figure,
            width="stretch"
        )

    st.caption(
        "Both scenarios were simulated independently. "
        "No saved configuration or database was modified."
    )