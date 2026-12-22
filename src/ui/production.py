from pathlib import Path

import duckdb
import plotly.express as px
import streamlit as st


PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATABASE_PATH = (
    PROJECT_ROOT
    / "data"
    / "factory"
    / "factory_twin.duckdb"
)

PRIMARY_COLOR = "#A9EAD2"
SECONDARY_COLOR = "#8BAFBF"
WARNING_COLOR = "#D2B47C"
ERROR_COLOR = "#E49D9A"


st.title("Production Analytics")

st.caption(
    "Analyse production performance, material shortages "
    "and output blockages for individual production lines."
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

    scenario_labels = {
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
        "Select saved factory simulation",
        options=options,
        index=default_index,
        format_func=lambda value: scenario_labels[value],
        key="production_factory_run"
    )

    lines = connection.execute(
        """
        SELECT
            d.line_id,
            d.line_name,
            d.role,
            l.cycle_time_seconds,

            SUM(d.produced_units)
                AS produced_units,

            SUM(d.finished_products)
                AS finished_products,

            SUM(d.material_shortage_events)
                AS material_shortage_events,

            SUM(d.output_blocked_events)
                AS output_blocked_events

        FROM factory_analytics.daily_line_production AS d

        JOIN factory_warehouse.dim_line AS l
            ON d.run_id = l.run_id
            AND d.line_id = l.line_id

        WHERE d.run_id = ?

        GROUP BY
            d.line_id,
            d.line_name,
            d.role,
            l.cycle_time_seconds

        ORDER BY d.line_id
        """,
        [selected_run]
    ).df()

    if lines.empty:

        st.warning("No production lines available.")
        st.stop()

    line_labels = {
        row.line_id: (
            f"{row.line_id} · {row.line_name}"
        )
        for row in lines.itertuples()
    }

    line_options = lines["line_id"].tolist()

    assembly_lines = lines.loc[
        lines["role"] == "assembly",
        "line_id"
    ].tolist()

    default_line = (
        line_options.index(assembly_lines[0])
        if assembly_lines else 0
    )

    selected_line = st.selectbox(
        "Select production line",
        options=line_options,
        index=default_line,
        format_func=lambda value: line_labels[value],
        key="production_selected_line"
    )

    line_kpis = lines.loc[
        lines["line_id"] == selected_line
    ].iloc[0]

    daily = connection.execute(
        """
        SELECT
            simulation_day,
            day_name,
            is_weekend,
            produced_units,
            finished_products,
            material_shortage_events,
            output_blocked_events

        FROM factory_analytics.daily_line_production

        WHERE run_id = ?
            AND line_id = ?

        ORDER BY simulation_day
        """,
        [selected_run, selected_line]
    ).df()


daily["day_label"] = (
    "Day "
    + daily["simulation_day"].astype(str)
    + " · "
    + daily["day_name"]
)

daily["day_type"] = daily["is_weekend"].map({
    False: "Weekday",
    True: "Weekend"
})


st.divider()

st.subheader(
    f"{selected_line} – {line_kpis['line_name']}"
)

st.caption(
    f"Production role: {line_kpis['role']}"
)

col1, col2, col3, col4 = st.columns(4)

col1.metric(
    "Produced units",
    f"{line_kpis['produced_units']:,.0f}"
)

col2.metric(
    "Cycle time",
    f"{line_kpis['cycle_time_seconds']:,.1f} s"
)

col3.metric(
    "Material shortage events",
    f"{line_kpis['material_shortage_events']:,.0f}"
)

col4.metric(
    "Output blocked events",
    f"{line_kpis['output_blocked_events']:,.0f}"
)


st.divider()

st.subheader("Daily production")

figure = px.bar(
    daily,
    x="day_label",
    y="produced_units",
    color="day_type",
    color_discrete_map={
        "Weekday": PRIMARY_COLOR,
        "Weekend": SECONDARY_COLOR
    },
    labels={
        "day_label": "Day",
        "produced_units": "Produced units",
        "day_type": "Schedule"
    }
)

figure.update_xaxes(
    categoryorder="array",
    categoryarray=daily["day_label"].tolist()
)

figure.update_layout(
    bargap=0.25
)

st.plotly_chart(
    figure,
    width="stretch"
)


weekday_production = daily.loc[
    ~daily["is_weekend"],
    "produced_units"
].sum()

weekend_production = daily.loc[
    daily["is_weekend"],
    "produced_units"
].sum()

col1, col2 = st.columns(2)

col1.metric(
    "Weekday production",
    f"{weekday_production:,.0f}"
)

col2.metric(
    "Weekend production",
    f"{weekend_production:,.0f}"
)


st.divider()

st.subheader("Production constraints")

constraints = daily.melt(
    id_vars=["day_label"],
    value_vars=[
        "material_shortage_events",
        "output_blocked_events"
    ],
    var_name="constraint_type",
    value_name="events"
)

constraints["constraint_type"] = (
    constraints["constraint_type"].replace({
        "material_shortage_events": "Material shortage",
        "output_blocked_events": "Output blocked"
    })
)

figure = px.bar(
    constraints,
    x="day_label",
    y="events",
    color="constraint_type",
    barmode="group",
    color_discrete_map={
        "Material shortage": ERROR_COLOR,
        "Output blocked": WARNING_COLOR
    },
    labels={
        "day_label": "Day",
        "events": "Number of events",
        "constraint_type": "Constraint"
    }
)

figure.update_xaxes(
    categoryorder="array",
    categoryarray=daily["day_label"].tolist()
)

st.plotly_chart(
    figure,
    width="stretch"
)

st.caption(
    "Event counts represent registered production "
    "constraints, not total downtime."
)


st.divider()

st.subheader("All production lines")

st.dataframe(
    lines,
    hide_index=True,
    width="stretch",
    column_config={
        "line_id": "Line",
        "line_name": "Name",
        "role": "Role",
        "cycle_time_seconds": "Cycle time (s)",
        "produced_units": "Produced units",
        "finished_products": "Finished products",
        "material_shortage_events": "Material shortages",
        "output_blocked_events": "Output blockages"
    }
)


st.subheader("Daily production details")

st.dataframe(
    daily[
        [
            "simulation_day",
            "day_name",
            "produced_units",
            "material_shortage_events",
            "output_blocked_events"
        ]
    ],
    hide_index=True,
    width="stretch",
    column_config={
        "simulation_day": "Day",
        "day_name": "Weekday",
        "produced_units": "Produced units",
        "material_shortage_events": "Material shortages",
        "output_blocked_events": "Output blockages"
    }
)