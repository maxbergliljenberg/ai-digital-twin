from pathlib import Path

import streamlit as st

from src.simulation.factory_engine import (
    load_factory_config
)

from src.simulation.factory_validation import (
    validate_factory
)

from src.ui.factory_visualization import (
    create_factory_figure
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]

st.title("Factory Overview")

if "factory_builder_draft" in st.session_state:

    config = st.session_state[
        "factory_builder_draft"
    ]

    st.caption("Current Factory Builder configuration")

else:

    config = load_factory_config(
        PROJECT_ROOT / "config" / "factory.yaml"
    )

    st.caption("Reference factory configuration")


try:

    validate_factory(config)

except ValueError as error:

    st.error(
        f"Invalid factory configuration: {error}"
    )

    st.stop()


st.subheader(config["factory"]["name"])

col1, col2, col3, col4 = st.columns(4)

col1.metric(
    "Zones",
    len(config["zones"])
)

col2.metric(
    "Production lines",
    len(config["production_lines"])
)

col3.metric(
    "Forklifts",
    len(config["trucks"])
)

col4.metric(
    "Transport routes",
    len(config["transport_routes"])
)


selected_zone = st.selectbox(

    "Display factory area",

    options=[None] + config["zones"],

    format_func=lambda value: (

        "All zones"

        if value is None

        else value
    )
)

st.caption(
    "Red arrows: material consumption · "
    "Blue arrows: production output · "
    "Orange arrows: internal transport · "
    "Grey arrows: external deliveries"
)

figure = create_factory_figure(
    config,
    zone=selected_zone
)

st.plotly_chart(

    figure,

    width="stretch",

    config={
        "displaylogo": False,
        "scrollZoom": True
    }
)

st.caption(
    "The overview represents configured material flows "
    "and forklift home zones, not physical coordinates "
    "or real-time forklift positions."
)