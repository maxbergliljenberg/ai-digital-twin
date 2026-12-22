import pandas as pd
import plotly.express as px
import streamlit as st

from src.analytics.factory_results import (
    daily_production,
    line_performance,
    truck_performance,
    inventory_summary
)

from src.analytics.factory_economics import (
    calculate_factory_economics
)


st.title("Factory Results")

result = st.session_state.get(
    "factory_builder_result"
)

config = st.session_state.get(
    "factory_builder_result_config"
)

if result is None or config is None:

    st.info(
        "Run a simulation in Factory Builder "
        "to view the results."
    )

    st.stop()


st.caption(
    "Results from the latest Factory Builder simulation"
)

metrics = result["metrics"]

daily = daily_production(config, result)

lines = line_performance(config, result)

trucks = truck_performance(config, result)

inventory = inventory_summary(config, result)


col1, col2, col3, col4, col5 = st.columns(5)

col1.metric(
    "Finished products",
    f"{metrics['finished_products']:,}"
)

col2.metric(
    "Delivered units",
    f"{metrics['delivered_units']:,}"
)

fill_rate = metrics["fill_rate_pct"]

col3.metric(
    "Fill rate",
    f"{fill_rate:.2f}%" if fill_rate is not None else "N/A"
)

col4.metric(
    "Completed transports",
    f"{metrics['completed_transports']:,}"
)

col5.metric(
    "Unfulfilled units",
    f"{metrics['unfulfilled_units']:,}"
)


tabs = st.tabs([

    "Overview",

    "Production",

    "Transport",

    "Inventory",

    "Economics"
])


with tabs[0]:

    st.subheader("Daily Final Production")

    final_production = daily[
        daily["role"] == "assembly"
    ]

    if not final_production.empty:

        figure = px.bar(

            final_production,

            x="simulation_day",

            y="produced_units",

            color="material_id",

            barmode="group",

            labels={
                "simulation_day": "Day",
                "produced_units": "Units",
                "material_id": "Product"
            },

            template="plotly_dark"
        )

        figure.update_xaxes(dtick=1)

        st.plotly_chart(
            figure,
            width="stretch"
        )

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Material shortage events",
        metrics["material_shortage_events"]
    )

    col2.metric(
        "Output blocked events",
        metrics["output_blocked_events"]
    )

    col3.metric(
        "Cross-area transports",
        metrics["cross_area_transports"]
    )


with tabs[1]:

    st.subheader("Production by Line")

    selected_line = st.selectbox(

        "Production line",

        options=[
            line["line_id"]
            for line in config["production_lines"]
        ]
    )

    selected_production = daily[
        daily["line_id"] == selected_line
    ]

    figure = px.bar(

        selected_production,

        x="simulation_day",

        y="produced_units",

        color="material_id",

        barmode="group",

        labels={
            "simulation_day": "Day",
            "produced_units": "Produced units",
            "material_id": "Material"
        },

        template="plotly_dark"
    )

    figure.update_xaxes(dtick=1)

    st.plotly_chart(
        figure,
        width="stretch"
    )

    st.subheader("Line Capacity and Disruptions")

    st.dataframe(
        lines,
        hide_index=True,
        width="stretch"
    )

    st.caption(
        "Capacity utilization is calculated against "
        "available production cycles. Waiting events "
        "are counts, not downtime minutes."
    )


with tabs[2]:

    st.subheader("Forklift Utilization")

    figure = px.bar(

        trucks,

        x="truck_id",

        y="utilization_pct",

        color="truck_id",

        labels={
            "truck_id": "Forklift",
            "utilization_pct": "Utilization (%)"
        },

        range_y=[0, 100],

        template="plotly_dark"
    )

    figure.update_layout(
        showlegend=False
    )

    st.plotly_chart(
        figure,
        width="stretch"
    )

    st.subheader("Transport Performance")

    st.dataframe(
    trucks.rename(
        columns=lambda column: column.replace(
            "truck", "forklift"
        )
    ),
    hide_index=True,
    width="stretch"
)

    st.caption(
        "Utilization is measured against available "
        "working hours after forklift disruptions."
    )


with tabs[3]:

    st.subheader("Ending Inventory")

    selected_zone = st.selectbox(

        "Inventory zone",

        options=[None] + config["zones"],

        format_func=lambda value: (

            "All zones"

            if value is None

            else value
        )
    )

    if selected_zone is None:

        inventory_view = inventory

    else:

        inventory_view = inventory[
            inventory["zone"] == selected_zone
        ]

    figure = px.bar(

        inventory_view,

        x="location_id",

        y="on_hand",

        color="material_id",

        labels={
            "location_id": "Location",
            "on_hand": "Units in stock",
            "material_id": "Material"
        },

        template="plotly_dark"
    )

    st.plotly_chart(
        figure,
        width="stretch"
    )

    st.dataframe(
        inventory_view,
        hide_index=True,
        width="stretch"
    )

    st.caption(
        "Inventory represents the end of the simulation. "
        "Unlimited storage has no fill percentage."
    )


with tabs[4]:

    st.subheader("Economic Performance")

    assumptions = st.session_state.get(
        "factory_builder_economics"
    )

    if assumptions is None:

        st.info("Economic assumptions are not configured.")

    else:

        try:

            economics = calculate_factory_economics(
                config,
                result,
                assumptions
            )

        except ValueError as error:

            st.warning(str(error))

        else:

            col1, col2, col3, col4 = st.columns(4)

            col1.metric(

                "Revenue",

                f"{economics['revenue']:,.0f} SEK"
            )

            col2.metric(

                "Activity cost",

                f"{economics['total_activity_cost']:,.0f} SEK"
            )

            col3.metric(

                "Overtime cost",

                f"{economics['total_overtime_cost']:,.0f} SEK"
            )

            col4.metric(

                "Standard gross profit",

                f"{economics['standard_gross_profit']:,.0f} SEK"
            )

            costs = pd.DataFrame([

                {
                    "category": "Material",
                    "cost": economics[
                        "material_consumption_cost"
                    ]
                },

                {
                    "category": "Production",
                    "cost": economics["conversion_cost"]
                },

                {
                    "category": "Transport",
                    "cost": economics["transport_cost"]
                },

                {
                    "category": "Line overtime",
                    "cost": economics["line_overtime_cost"]
                },

                {
                    "category": "Forklift overtime",
                    "cost": economics["truck_overtime_cost"]
                }
            ])

            figure = px.bar(

                costs,

                x="category",

                y="cost",

                color="category",

                labels={
                    "category": "Cost category",
                    "cost": "Cost (SEK)"
                },

                template="plotly_dark"
            )

            figure.update_layout(
                showlegend=False
            )

            st.plotly_chart(
                figure,
                width="stretch"
            )

            st.dataframe(

                pd.DataFrame([

                    {
                        "Metric": key.replace("truck", "forklift"),
                        "Value": value
                    }

                    for key, value in economics.items()
                ]),

                hide_index=True,

                width="stretch"
            )

            st.caption(
                "Financial results use the current economic "
                "assumptions and the saved simulation result."
            )