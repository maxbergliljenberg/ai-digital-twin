from pathlib import Path

import duckdb
import pandas as pd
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

CHART_COLORS = [
    "#A9EAD2",
    "#8BAFBF",
    "#D2B47C",
    "#B4A7D6",
    "#E49D9A",
    "#6F8F85"
]


st.title("Executive Dashboard")

st.caption(
    "Overview of factory production, logistics "
    "and customer performance."
)


if not DATABASE_PATH.exists():

    st.info(
        "No factory data warehouse available. "
        "Save a simulation in Factory Builder "
        "and update the warehouse in Factory History."
    )

    st.stop()


with duckdb.connect(
    str(DATABASE_PATH),
    read_only=True
) as connection:

    scenarios = connection.execute(
        """
        SELECT
            k.*,
            r.created_at_utc

        FROM factory_analytics.scenario_kpis AS k

        JOIN factory_warehouse.dim_run AS r
            ON k.run_id = r.run_id

        ORDER BY r.created_at_utc DESC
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
        "Select saved factory simulation",
        options=options,
        index=default_index,
        format_func=lambda value: labels[value],
        key="executive_factory_run"
    )

    kpis = scenarios.loc[
        scenarios["run_id"] == selected_run
    ].iloc[0]

    daily = connection.execute(
        """
        SELECT
            simulation_day,
            day_name,
            SUM(finished_products) AS finished_products

        FROM factory_analytics.daily_line_production

        WHERE run_id = ?

        GROUP BY simulation_day, day_name

        ORDER BY simulation_day
        """,
        [selected_run]
    ).df()

    production_lines = connection.execute(
        """
        SELECT
            line_id,
            line_name,
            role,
            SUM(produced_units) AS produced_units,
            SUM(material_shortage_events)
                AS material_shortage_events,
            SUM(output_blocked_events)
                AS output_blocked_events

        FROM factory_analytics.daily_line_production

        WHERE run_id = ?

        GROUP BY line_id, line_name, role

        ORDER BY line_id
        """,
        [selected_run]
    ).df()

    trucks = connection.execute(
        """
        SELECT
            truck_id,
            home_zone,
            completed_jobs,
            cross_area_jobs,
            recorded_busy_minutes

        FROM factory_analytics.truck_performance

        WHERE run_id = ?

        ORDER BY truck_id
        """,
        [selected_run]
    ).df()


st.divider()

st.subheader("Business performance")

col1, col2, col3, col4 = st.columns(4)

col1.metric(
    "Finished products",
    f"{kpis['finished_products']:,.0f}"
)

col2.metric(
    "Delivered units",
    f"{kpis['delivered_units']:,.0f}"
)

fill_rate = kpis["fill_rate_pct"]

col3.metric(
    "Fill rate",
    f"{fill_rate:.2f}%"
    if pd.notna(fill_rate)
    else "N/A"
)

col4.metric(
    "Unfulfilled units",
    f"{kpis['unfulfilled_units']:,.0f}"
)


st.divider()

st.subheader("Operational performance")

col1, col2, col3, col4 = st.columns(4)

col1.metric(
    "Completed transports",
    f"{kpis['completed_transports']:,.0f}"
)

col2.metric(
    "Cross-area transports",
    f"{kpis['cross_area_transports']:,.0f}"
)

col3.metric(
    "Material shortage events",
    f"{kpis['material_shortage_events']:,.0f}"
)

col4.metric(
    "Output blocked events",
    f"{kpis['output_blocked_events']:,.0f}"
)


st.divider()

left, right = st.columns(2)


with left:

    st.subheader("Daily finished production")

    figure = px.bar(
        daily,
        x="day_name",
        y="finished_products",
        labels={
            "day_name": "Day",
            "finished_products": "Finished products"
        },
        color_discrete_sequence=[PRIMARY_COLOR]
    )

    figure.update_xaxes(
        categoryorder="array",
        categoryarray=daily["day_name"].tolist()
    )

    figure.update_layout(
        showlegend=False,
        bargap=0.25
    )

    st.plotly_chart(
        figure,
        width="stretch"
    )


with right:

    st.subheader("Forklift performance")

    figure = px.bar(
        trucks,
        x="truck_id",
        y="completed_jobs",
        color="truck_id",
        color_discrete_sequence=CHART_COLORS,
        labels={
            "truck_id": "Forklift",
            "completed_jobs": "Completed transports"
        }
    )

    figure.update_layout(
        showlegend=False,
        bargap=0.3
    )

    st.plotly_chart(
        figure,
        width="stretch"
    )


st.divider()

st.subheader("Production line performance")

st.dataframe(
    production_lines,
    hide_index=True,
    width="stretch",
    column_config={
        "line_id": "Line",
        "line_name": "Name",
        "role": "Role",
        "produced_units": "Produced units",
        "material_shortage_events": "Material shortages",
        "output_blocked_events": "Output blockages"
    }
)


st.divider()

st.subheader("Saved factory scenarios")

scenario_table = scenarios[
    [
        "scenario_id",
        "run_id",
        "finished_products",
        "delivered_units",
        "fill_rate_pct",
        "unfulfilled_units",
        "completed_transports"
    ]
].copy()

scenario_table["run_id"] = (
    scenario_table["run_id"].str[:8]
)

st.dataframe(
    scenario_table,
    hide_index=True,
    width="stretch",
    column_config={
        "scenario_id": "Scenario",
        "run_id": "Run ID",
        "finished_products": "Finished products",
        "delivered_units": "Delivered units",
        "fill_rate_pct": st.column_config.NumberColumn(
            "Fill rate",
            format="%.2f%%"
        ),
        "unfulfilled_units": "Unfulfilled units",
        "completed_transports": "Completed transports"
    }
)

st.caption(
    "All results are based on synthetic factory simulations."
)