from pathlib import Path
from copy import deepcopy
from src.ui.demo_mode import public_simulation_limit_error

import pandas as pd
import streamlit as st
import yaml

from src.simulation.factory_engine import (
    load_factory_config,
    run_factory
)

from src.simulation.factory_validation import validate_factory

from src.simulation.factory_disruptions import (
    validate_disruptions
)

from src.ui.factory_forms import (
    materials_to_rows,
    update_materials,
    locations_to_rows,
    update_locations,
    production_lines_to_rows,
    production_connections_to_rows,
    update_production_lines,
    production_capacity_rows,
    zones_to_rows,
    update_zones,
    travel_matrix_to_rows,
    update_travel_matrix,
    trucks_to_rows,
    truck_service_zones_to_rows,
    update_trucks,
    transport_routes_to_rows,
    update_transport_routes,
    transport_route_preview,
    suppliers_to_rows,
    customers_to_rows,
    update_external_flows,
    external_flow_preview,
    resource_overtime_to_rows,
    update_simulation_schedule,
    schedule_preview,
    disruptions_to_rows,
    cancelled_deliveries_to_rows,
    update_disruptions,
    economic_assumptions_to_rows,
    update_economic_assumptions
)

from src.analytics.factory_economics import (
    load_economic_assumptions,
    validate_economics,
    calculate_factory_economics
)

from src.ui.factory_run_storage import (
    save_factory_builder_run
)

from src.ui.demo_mode import public_demo_enabled

PROJECT_ROOT = Path(__file__).resolve().parents[2]

REFERENCE_PATH = (
    PROJECT_ROOT
    / "config"
    / "factory.yaml"
)


def reset_factory():

    st.session_state["factory_builder_draft"] = (
        load_factory_config(REFERENCE_PATH)
    )

    st.session_state["factory_builder_economics"] = (
        load_economic_assumptions(
            PROJECT_ROOT
            / "config"
            / "factory_economics.yaml"
        )
    )

    st.session_state["factory_builder_revision"] = (
        st.session_state.get(
            "factory_builder_revision", 0
        ) + 1
    )

    st.session_state["factory_builder_result"] = None


if "factory_builder_draft" not in st.session_state:

    reset_factory()


if "factory_builder_economics" not in st.session_state:

    st.session_state["factory_builder_economics"] = (
        load_economic_assumptions(
            PROJECT_ROOT
            / "config"
            / "factory_economics.yaml"
        )
    )


st.title("Factory Builder")

draft = st.session_state[
    "factory_builder_draft"
]


left, right = st.columns([3, 1])

with left:

    st.subheader(
        draft["factory"]["name"]
    )

with right:

    if st.button(
        "Reset to reference",
        width="stretch"
    ):

        reset_factory()

        st.rerun()


col1, col2, col3, col4 = st.columns(4)

col1.metric(
    "Production lines",
    len(draft["production_lines"])
)

col2.metric(
    "Trucks",
    len(draft["trucks"])
)

col3.metric(
    "Materials",
    len(draft["materials"])
)

col4.metric(
    "Storage locations",
    len(draft["locations"])
)


st.divider()

st.subheader("Factory Zones")

zone_dataframe = pd.DataFrame(
    zones_to_rows(draft)
)

revision = st.session_state[
    "factory_builder_revision"
]

with st.form("zone_configuration_form"):

    edited_zones = st.data_editor(

        zone_dataframe,

        num_rows="dynamic",

        hide_index=True,

        width="stretch",

        key=f"factory_zone_editor_{revision}",

        column_config={

            "zone_id": st.column_config.TextColumn(
                "Zone ID",
                required=True
            )
        }
    )

    submitted_zones = st.form_submit_button(
        "Apply zone configuration"
    )

    if submitted_zones:

        try:

            updated = update_zones(

                draft,

                edited_zones.to_dict(
                    orient="records"
                )
            )

            st.session_state[
                "factory_builder_draft"
            ] = updated

            st.session_state[
                "factory_builder_result"
            ] = None

            st.session_state[
                "factory_builder_revision"
            ] += 1

            st.rerun()

        except ValueError as error:

            st.error(str(error))


st.subheader("Zone Travel Matrix")

st.caption(
    "Enter unloaded travel times between zones "
    "in minutes. Empty cells must be configured "
    "before the factory can be simulated."
)

travel_dataframe = pd.DataFrame(
    travel_matrix_to_rows(draft)
)

travel_columns = {

    "origin_zone": st.column_config.TextColumn(
        "From / To"
    )
}

for zone in draft["zones"]:

    travel_columns[f"to__{zone}"] = (
        st.column_config.NumberColumn(
            zone,
            min_value=0.0,
            step=0.5,
            required=False
        )
    )

with st.form("travel_matrix_form"):

    edited_matrix = st.data_editor(

        travel_dataframe,

        hide_index=True,

        width="stretch",

        num_rows="fixed",

        disabled=["origin_zone"],

        key=f"factory_travel_matrix_{revision}",

        column_config=travel_columns
    )

    submitted_matrix = st.form_submit_button(
        "Apply travel matrix"
    )

    if submitted_matrix:

        try:

            updated = update_travel_matrix(

                draft,

                edited_matrix.to_dict(
                    orient="records"
                )
            )

            st.session_state[
                "factory_builder_draft"
            ] = updated

            st.session_state[
                "factory_builder_result"
            ] = None

            st.session_state[
                "factory_builder_revision"
            ] += 1

            st.rerun()

        except ValueError as error:

            st.error(str(error))


st.divider()

st.subheader("Materials")


material_dataframe = pd.DataFrame(
    materials_to_rows(draft)
)


with st.form("material_configuration_form"):

    edited_materials = st.data_editor(

        material_dataframe,

        num_rows="dynamic",

        hide_index=True,

        width="stretch",

        key=(
            "factory_material_editor_"
            + str(
                st.session_state[
                    "factory_builder_revision"
                ]
            )
        ),

        column_config={

            "material_id": st.column_config.TextColumn(
                "Material ID",
                required=True
            ),

            "name": st.column_config.TextColumn(
                "Material name",
                required=True
            ),

            "units_per_rack": st.column_config.NumberColumn(
                "Units per container",
                min_value=1,
                step=1,
                required=True
            )
        }
    )

    submitted = st.form_submit_button(
        "Apply material configuration"
    )

    if submitted:

        try:

            updated = update_materials(

                draft,

                edited_materials.to_dict(
                    orient="records"
                )
            )

            st.session_state[
                "factory_builder_draft"
            ] = updated

            st.session_state[
                "factory_builder_result"
            ] = None

            st.session_state[
                "factory_builder_revision"
            ] += 1

            st.rerun()

        except ValueError as error:

            st.error(str(error))


st.divider()

st.subheader("Storage Locations")

st.caption(
    "Configure inventory locations, initial stock "
    "and storage capacity. Leave capacity empty "
    "for unlimited storage."
)

location_dataframe = pd.DataFrame(
    locations_to_rows(draft)
)

with st.form("location_configuration_form"):

    edited_locations = st.data_editor(

        location_dataframe,

        num_rows="dynamic",

        hide_index=True,

        width="stretch",

        key=(
            "factory_location_editor_"
            + str(
                st.session_state[
                    "factory_builder_revision"
                ]
            )
        ),

        column_config={

            "location_id": st.column_config.TextColumn(
                "Location ID",
                required=True
            ),

            "zone": st.column_config.SelectboxColumn(
                "Zone",
                options=draft["zones"],
                required=True
            ),

            "material_id": st.column_config.SelectboxColumn(
                "Material",
                options=list(
                    draft["materials"].keys()
                ),
                required=True
            ),

            "initial_units": st.column_config.NumberColumn(
                "Initial stock (units)",
                min_value=0,
                step=1,
                required=True
            ),

            "capacity_units": st.column_config.NumberColumn(
                "Maximum capacity (units)",
                min_value=1,
                step=1,
                required=False
            )
        }
    )

    submitted_locations = st.form_submit_button(
        "Apply location configuration"
    )

    if submitted_locations:

        try:

            updated = update_locations(

                draft,

                edited_locations.to_dict(
                    orient="records"
                )
            )

            st.session_state[
                "factory_builder_draft"
            ] = updated

            st.session_state[
                "factory_builder_result"
            ] = None

            st.session_state[
                "factory_builder_revision"
            ] += 1

            st.rerun()

        except ValueError as error:

            st.error(str(error))


st.divider()

st.subheader("Production Lines")

line_dataframe = pd.DataFrame(
    production_lines_to_rows(draft)
)

connection_dataframe = pd.DataFrame(

    production_connections_to_rows(draft),

    columns=[
        "line_id",
        "direction",
        "location_id",
        "units_per_cycle"
    ]
)

revision = st.session_state[
    "factory_builder_revision"
]

with st.form("production_configuration_form"):

    edited_lines = st.data_editor(

        line_dataframe,

        num_rows="dynamic",

        hide_index=True,

        width="stretch",

        key=f"factory_line_editor_{revision}",

        column_config={

            "line_id": st.column_config.TextColumn(
                "Line ID",
                required=True
            ),

            "name": st.column_config.TextColumn(
                "Line name",
                required=True
            ),

            "zone": st.column_config.SelectboxColumn(
                "Zone",
                options=draft["zones"],
                required=True
            ),

            "role": st.column_config.SelectboxColumn(
                "Production role",
                options=[
                    "component",
                    "assembly"
                ],
                required=True
            ),

            "cycle_time_seconds": st.column_config.NumberColumn(
                "Cycle time (seconds)",
                min_value=0.01,
                required=True
            )
        }
    )

    st.markdown("**Material Connections**")

    st.caption(
        "Use the same Line ID to connect multiple input "
        "and output locations to a production line."
    )

    edited_connections = st.data_editor(

        connection_dataframe,

        num_rows="dynamic",

        hide_index=True,

        width="stretch",

        key=f"factory_connection_editor_{revision}",

        column_config={

            "line_id": st.column_config.TextColumn(
                "Line ID",
                required=True
            ),

            "direction": st.column_config.SelectboxColumn(
                "Direction",
                options=[
                    "inputs",
                    "outputs"
                ],
                required=True
            ),

            "location_id": st.column_config.SelectboxColumn(
                "Storage location",
                options=list(
                    draft["locations"].keys()
                ),
                required=True
            ),

            "units_per_cycle": st.column_config.NumberColumn(
                "Units per cycle",
                min_value=1,
                step=1,
                required=True
            )
        }
    )

    submitted_production = st.form_submit_button(
        "Apply production configuration"
    )

    if submitted_production:

        try:

            updated = update_production_lines(

                draft,

                edited_lines.to_dict(
                    orient="records"
                ),

                edited_connections.to_dict(
                    orient="records"
                )
            )

            st.session_state[
                "factory_builder_draft"
            ] = updated

            st.session_state[
                "factory_builder_result"
            ] = None

            st.session_state[
                "factory_builder_revision"
            ] += 1

            st.rerun()

        except ValueError as error:

            st.error(str(error))


st.subheader("Theoretical Rack Capacity")

capacity_rows = production_capacity_rows(draft)

if capacity_rows:

    st.dataframe(
        pd.DataFrame(capacity_rows),
        hide_index=True,
        width="stretch"
    )


st.divider()

st.subheader("Transport Resources")

st.caption(
    "Forklifts are identified by technical resource IDs "
    "such as TRUCK_01, TRUCK_02 and TRUCK_03. "
    "These identifiers are retained throughout the system."
)

truck_dataframe = pd.DataFrame(
    trucks_to_rows(draft)
)

service_dataframe = pd.DataFrame(

    truck_service_zones_to_rows(draft),

    columns=[
        "truck_id",
        "service_zone"
    ]
)

revision = st.session_state[
    "factory_builder_revision"
]

with st.form("truck_configuration_form"):

    edited_trucks = st.data_editor(

        truck_dataframe,

        num_rows="dynamic",

        hide_index=True,

        width="stretch",

        key=f"factory_truck_editor_{revision}",

        column_config={

            "truck_id": st.column_config.TextColumn(
                "Truck ID",
                required=True
            ),

            "home_zone": st.column_config.SelectboxColumn(
                "Home zone",
                options=draft["zones"],
                required=True
            ),

            "capacity_racks": st.column_config.NumberColumn(
                "Capacity (racks)",
                min_value=1,
                step=1,
                required=True
            )
        }
    )

    st.markdown("**Truck Service Zones**")

    st.caption(
        "Assign every truck to its home zone and "
        "any additional zones it is allowed to support."
    )

    edited_service_zones = st.data_editor(

        service_dataframe,

        num_rows="dynamic",

        hide_index=True,

        width="stretch",

        key=f"factory_truck_service_editor_{revision}",

        column_config={

            "truck_id": st.column_config.TextColumn(
                "Truck ID",
                required=True
            ),

            "service_zone": st.column_config.SelectboxColumn(
                "Allowed service zone",
                options=draft["zones"],
                required=True
            )
        }
    )

    st.markdown("**Dispatch Policy**")

    allow_support = st.checkbox(

        "Allow cross-area support",

        value=draft["dispatch"][
            "allow_cross_area_support"
        ],

        key=f"factory_allow_support_{revision}"
    )

    prefer_home = st.checkbox(

        "Prioritize home zones",

        value=draft["dispatch"][
            "prefer_home_zone"
        ],

        key=f"factory_prefer_home_{revision}"
    )

    minimum_wait = st.number_input(

        "Minimum waiting time before support (minutes)",

        min_value=0.0,

        value=float(
            draft["dispatch"][
                "minimum_wait_before_help_minutes"
            ]
        ),

        step=0.5,

        key=f"factory_support_wait_{revision}"
    )

    submitted_trucks = st.form_submit_button(
        "Apply transport resource configuration"
    )

    if submitted_trucks:

        try:

            updated = update_trucks(

                draft,

                edited_trucks.to_dict(
                    orient="records"
                ),

                edited_service_zones.to_dict(
                    orient="records"
                ),

                dispatch={

                    "allow_cross_area_support": allow_support,

                    "prefer_home_zone": prefer_home,

                    "minimum_wait_before_help_minutes": (
                        minimum_wait
                    )
                }
            )

            st.session_state[
                "factory_builder_draft"
            ] = updated

            st.session_state[
                "factory_builder_result"
            ] = None

            st.session_state[
                "factory_builder_revision"
            ] += 1

            st.rerun()

        except ValueError as error:

            st.error(str(error))


st.divider()

st.subheader("Transport Routes")

revision = st.session_state[
    "factory_builder_revision"
]

route_dataframe = pd.DataFrame(
    transport_routes_to_rows(draft)
)

numeric_columns = [

    "threshold_units",

    "racks_per_job",

    "loaded_travel_minutes",

    "local_pickup_minutes",

    "loading_minutes",

    "unloading_minutes",

    "ready_minutes"
]

for column in numeric_columns:

    route_dataframe[column] = pd.to_numeric(
        route_dataframe[column]
    ).astype(float)


with st.form("transport_route_configuration_form"):

    st.markdown("**Default Transport Parameters**")

    defaults = draft["transport_defaults"]

    default_columns = st.columns(5)

    with default_columns[0]:

        default_racks = st.number_input(

            "Racks per job",

            min_value=1,

            value=int(defaults["racks_per_job"]),

            step=1,

            key=f"default_racks_{revision}"
        )

    time_labels = [

        ("local_pickup_minutes", "Pickup (min)"),

        ("loading_minutes", "Loading (min)"),

        ("unloading_minutes", "Unloading (min)"),

        ("ready_minutes", "Ready time (min)")
    ]

    edited_defaults = {
        "racks_per_job": default_racks
    }

    for index, (parameter, label) in enumerate(
        time_labels,
        start=1
    ):

        with default_columns[index]:

            edited_defaults[parameter] = st.number_input(

                label,

                min_value=0.0,

                value=float(defaults[parameter]),

                step=0.5,

                key=f"route_default_{parameter}_{revision}"
            )

    st.markdown("**Individual Transport Routes**")

    st.caption(
        "Inbound routes use reorder points. "
        "Outbound routes collect full racks. "
        "Empty override fields inherit the default settings."
    )

    route_columns = {

        "route_id": st.column_config.TextColumn(
            "Route ID",
            required=True
        ),

        "type": st.column_config.SelectboxColumn(
            "Route type",
            options=["inbound", "outbound"],
            required=True
        ),

        "source": st.column_config.SelectboxColumn(
            "Source",
            options=list(draft["locations"].keys()),
            required=True
        ),

        "destination": st.column_config.SelectboxColumn(
            "Destination",
            options=list(draft["locations"].keys()),
            required=True
        ),

        "priority": st.column_config.NumberColumn(
            "Priority",
            min_value=1,
            step=1,
            required=True
        ),

        "threshold_units": st.column_config.NumberColumn(
            "Reorder point (units)",
            min_value=0,
            step=1
        ),

        "racks_per_job": st.column_config.NumberColumn(
            "Racks per job",
            min_value=1,
            step=1
        ),

        "loaded_travel_minutes": st.column_config.NumberColumn(
            "Loaded travel (min)",
            min_value=0.0,
            step=0.5,
            required=True
        )
    }

    for parameter, label in time_labels:

        route_columns[parameter] = (
            st.column_config.NumberColumn(
                label,
                min_value=0.0,
                step=0.5
            )
        )

    edited_routes = st.data_editor(

        route_dataframe,

        num_rows="dynamic",

        hide_index=True,

        width="stretch",

        key=f"factory_route_editor_{revision}",

        column_config=route_columns
    )

    submitted_routes = st.form_submit_button(
        "Apply transport route configuration"
    )

    if submitted_routes:

        try:

            updated = update_transport_routes(

                draft,

                edited_routes.to_dict(
                    orient="records"
                ),

                defaults=edited_defaults
            )

            st.session_state[
                "factory_builder_draft"
            ] = updated

            st.session_state[
                "factory_builder_result"
            ] = None

            st.session_state[
                "factory_builder_revision"
            ] += 1

            st.rerun()

        except ValueError as error:

            st.error(str(error))


st.subheader("Effective Transport Parameters")

preview = transport_route_preview(draft)

if preview:

    st.dataframe(
        pd.DataFrame(preview),
        hide_index=True,
        width="stretch"
    )

st.caption(
    "Base duration excludes unloaded travel, which "
    "depends on the assigned truck's current position."
)


st.divider()

st.subheader("Suppliers and Customers")

revision = st.session_state[
    "factory_builder_revision"
]

supplier_dataframe = pd.DataFrame(

    suppliers_to_rows(draft),

    columns=[
        "supplier_id",
        "destination",
        "delivery_quantity",
        "delivery_interval_minutes"
    ]
)

customer_dataframe = pd.DataFrame(

    customers_to_rows(draft),

    columns=[
        "customer_id",
        "source",
        "order_quantity",
        "order_interval_minutes"
    ]
)

for column in (
    "delivery_quantity",
    "delivery_interval_minutes"
):

    supplier_dataframe[column] = pd.to_numeric(
        supplier_dataframe[column]
    ).astype(float)

for column in (
    "order_quantity",
    "order_interval_minutes"
):

    customer_dataframe[column] = pd.to_numeric(
        customer_dataframe[column]
    ).astype(float)


with st.form("external_flow_configuration_form"):

    st.markdown("**Suppliers**")

    edited_suppliers = st.data_editor(

        supplier_dataframe,

        num_rows="dynamic",

        hide_index=True,

        width="stretch",

        key=f"factory_supplier_editor_{revision}",

        column_config={

            "supplier_id": st.column_config.TextColumn(
                "Supplier ID",
                required=True
            ),

            "destination": st.column_config.SelectboxColumn(
                "Destination",
                options=list(
                    draft["locations"].keys()
                ),
                required=True
            ),

            "delivery_quantity": st.column_config.NumberColumn(
                "Units per delivery",
                min_value=1,
                step=1,
                required=True
            ),

            "delivery_interval_minutes": (
                st.column_config.NumberColumn(
                    "Delivery interval (minutes)",
                    min_value=1.0,
                    step=1.0,
                    required=True
                )
            )
        }
    )

    st.markdown("**Customers**")

    edited_customers = st.data_editor(

        customer_dataframe,

        num_rows="dynamic",

        hide_index=True,

        width="stretch",

        key=f"factory_customer_editor_{revision}",

        column_config={

            "customer_id": st.column_config.TextColumn(
                "Customer ID",
                required=True
            ),

            "source": st.column_config.SelectboxColumn(
                "Source",
                options=list(
                    draft["locations"].keys()
                ),
                required=True
            ),

            "order_quantity": st.column_config.NumberColumn(
                "Units per order",
                min_value=1,
                step=1,
                required=True
            ),

            "order_interval_minutes": (
                st.column_config.NumberColumn(
                    "Order interval (minutes)",
                    min_value=1.0,
                    step=1.0,
                    required=True
                )
            )
        }
    )

    submitted_external_flows = st.form_submit_button(
        "Apply supplier and customer configuration"
    )

    if submitted_external_flows:

        try:

            updated = update_external_flows(

                draft,

                edited_suppliers.to_dict(
                    orient="records"
                ),

                edited_customers.to_dict(
                    orient="records"
                )
            )

            st.session_state[
                "factory_builder_draft"
            ] = updated

            st.session_state[
                "factory_builder_result"
            ] = None

            st.session_state[
                "factory_builder_revision"
            ] += 1

            st.rerun()

        except ValueError as error:

            st.error(str(error))


st.subheader("Scheduled External Flows")

flow_preview = external_flow_preview(draft)

if flow_preview:

    st.dataframe(
        pd.DataFrame(flow_preview),
        hide_index=True,
        width="stretch"
    )

else:

    st.info("No external flows configured.")

st.caption(
    "Scheduled quantities are calculated before "
    "delivery cancellations, storage restrictions "
    "and customer shortages."
)


st.divider()

st.subheader("Simulation Schedule")

revision = st.session_state[
    "factory_builder_revision"
]

overtime_dataframe = pd.DataFrame(
    resource_overtime_to_rows(draft)
)

overtime_dataframe["resource_type"] = (
    overtime_dataframe["resource_type"].replace(
        {"truck": "forklift"}
    )
)

for column in (
    "saturday_hours",
    "sunday_hours"
):

    overtime_dataframe[column] = pd.to_numeric(
        overtime_dataframe[column]
    ).astype(float)


with st.form("simulation_schedule_form"):

    col1, col2, col3 = st.columns(3)

    with col1:

        operating_days = st.number_input(

            "Simulation period (days)",

            min_value=1,

            max_value=28,

            value=int(
                draft["simulation"]["operating_days"]
            ),

            step=1,

            key=f"simulation_days_{revision}"
        )

    with col2:

        saturday_hours = st.number_input(

            "Default Saturday overtime (hours)",

            min_value=0.0,

            max_value=24.0,

            value=float(
                draft["calendar"]["saturday_hours"]
            ),

            step=0.5,

            key=f"default_saturday_{revision}"
        )

    with col3:

        sunday_hours = st.number_input(

            "Default Sunday overtime (hours)",

            min_value=0.0,

            max_value=24.0,

            value=float(
                draft["calendar"]["sunday_hours"]
            ),

            step=0.5,

            key=f"default_sunday_{revision}"
        )

    st.markdown("**Individual Overtime Schedules**")

    st.caption(
        "Leave both overtime fields empty to inherit "
        "the factory defaults. Enter zero explicitly "
        "to disable overtime for a resource."
    )

    edited_overtime = st.data_editor(

        overtime_dataframe,

        num_rows="fixed",

        hide_index=True,

        width="stretch",

        disabled=[
            "resource_type",
            "resource_id"
        ],

        key=f"individual_overtime_editor_{revision}",

        column_config={

            "resource_type": st.column_config.TextColumn(
                "Resource type"
            ),

            "resource_id": st.column_config.TextColumn(
                "Resource ID"
            ),

            "saturday_hours": st.column_config.NumberColumn(
                "Saturday (hours)",
                min_value=0.0,
                max_value=24.0,
                step=0.5
            ),

            "sunday_hours": st.column_config.NumberColumn(
                "Sunday (hours)",
                min_value=0.0,
                max_value=24.0,
                step=0.5
            )
        }
    )

    submitted_schedule = st.form_submit_button(
        "Apply simulation schedule"
    )

    if submitted_schedule:

        try:

            updated = update_simulation_schedule(

                draft,

                operating_days=operating_days,

                saturday_hours=saturday_hours,

                sunday_hours=sunday_hours,

                resource_rows=edited_overtime.replace(
                    {"resource_type": {"forklift": "truck"}}
                ).to_dict(
                    orient="records"
                )
            )

            st.session_state[
                "factory_builder_draft"
            ] = updated

            st.session_state[
                "factory_builder_result"
            ] = None

            st.session_state[
                "factory_builder_revision"
            ] += 1

            st.rerun()

        except ValueError as error:

            st.error(str(error))


st.subheader("Scheduled Resource Hours")

st.dataframe(
    pd.DataFrame(
        schedule_preview(draft)
    ),
    hide_index=True,
    width="stretch"
)

st.caption(
    "Scheduled hours before production stops "
    "and resource disruptions."
)


st.divider()

st.subheader("Operational Disruptions")

st.caption(
    "Forklifts are identified by technical resource IDs "
    "such as TRUCK_01, TRUCK_02 and TRUCK_03. "
    "These identifiers are retained throughout the system."
)

revision = st.session_state[
    "factory_builder_revision"
]

resource_ids = list(dict.fromkeys([

    line["line_id"]

    for line in draft["production_lines"]

] + [

    truck["truck_id"]

    for truck in draft["trucks"]
]))

disruption_dataframe = pd.DataFrame(

    disruptions_to_rows(draft),

    columns=[
        "disruption_id",
        "resource_type",
        "resource_id",
        "day",
        "start_hour",
        "start_minute",
        "duration_minutes"
    ]
)

disruption_dataframe["resource_type"] = (
    disruption_dataframe["resource_type"].replace(
        {"truck": "forklift"}
    )
)

for column in (

    "day",

    "start_hour",

    "start_minute",

    "duration_minutes"
):

    disruption_dataframe[column] = pd.to_numeric(
        disruption_dataframe[column]
    ).astype(float)


cancellation_dataframe = pd.DataFrame(

    cancelled_deliveries_to_rows(draft),

    columns=[
        "supplier_id",
        "delivery_number"
    ]
)

cancellation_dataframe["delivery_number"] = (
    pd.to_numeric(
        cancellation_dataframe["delivery_number"]
    ).astype(float)
)


with st.form("disruption_configuration_form"):

    st.markdown("**Production and Forklift Stops**")

    st.caption(
        "Day 1 represents Monday. Define the starting "
        "day, hour, minute and disruption duration."
    )

    edited_disruptions = st.data_editor(

        disruption_dataframe,

        num_rows="dynamic",

        hide_index=True,

        width="stretch",

        key=f"factory_disruption_editor_{revision}",

        column_config={

            "disruption_id": st.column_config.TextColumn(
                "Disruption ID",
                required=True
            ),

            "resource_type": st.column_config.SelectboxColumn(
                "Resource type",
                options=["line", "forklift"],
                required=True
            ),

            "resource_id": st.column_config.SelectboxColumn(
                "Resource",
                options=resource_ids,
                required=True
            ),

            "day": st.column_config.NumberColumn(
                "Day",
                min_value=1,
                max_value=int(
                    draft["simulation"]["operating_days"]
                ),
                step=1,
                required=True
            ),

            "start_hour": st.column_config.NumberColumn(
                "Start hour",
                min_value=0,
                max_value=23,
                step=1,
                required=True
            ),

            "start_minute": st.column_config.NumberColumn(
                "Start minute",
                min_value=0.0,
                max_value=59.99,
                step=1.0,
                required=True
            ),

            "duration_minutes": st.column_config.NumberColumn(
                "Duration (minutes)",
                min_value=0.01,
                step=1.0,
                required=True
            )
        }
    )

    st.markdown("**Cancelled Supplier Deliveries**")

    st.caption(
        "Delivery numbers start at 1 and count "
        "scheduled weekday deliveries."
    )

    edited_cancellations = st.data_editor(

        cancellation_dataframe,

        num_rows="dynamic",

        hide_index=True,

        width="stretch",

        key=f"factory_cancellation_editor_{revision}",

        column_config={

            "supplier_id": st.column_config.SelectboxColumn(
                "Supplier",
                options=[
                    supplier["supplier_id"]
                    for supplier in draft.get(
                        "suppliers", []
                    )
                ],
                required=True
            ),

            "delivery_number": st.column_config.NumberColumn(
                "Cancelled delivery number",
                min_value=1,
                step=1,
                required=True
            )
        }
    )

    submitted_disruptions = st.form_submit_button(
        "Apply disruptions"
    )

    if submitted_disruptions:

        try:

            updated = update_disruptions(

    draft,

    edited_disruptions.assign(
        resource_type=edited_disruptions[
            "resource_type"
        ].replace("forklift", "truck")
    ).to_dict(
        orient="records"
    ),

    edited_cancellations.to_dict(
        orient="records"
    )
)

            st.session_state[
                "factory_builder_draft"
            ] = updated

            st.session_state[
                "factory_builder_result"
            ] = None

            st.session_state[
                "factory_builder_revision"
            ] += 1

            st.rerun()

        except ValueError as error:

            st.error(str(error))


st.divider()

st.subheader("Configuration validation")

configuration_valid = True

try:

    validate_factory(draft)

    validate_disruptions(draft)

    st.success("Factory configuration is valid")

except ValueError as error:

    configuration_valid = False

    st.error(str(error))


st.download_button(

    "Download factory configuration",

    data=yaml.safe_dump(
        draft,
        sort_keys=False,
        allow_unicode=True
    ),

    file_name="factory_custom.yaml",

    mime="application/yaml",

    disabled=not configuration_valid
)


st.divider()

st.subheader("Economic Assumptions")

economics_valid = False

economic_draft = st.session_state[
    "factory_builder_economics"
]

if configuration_valid:

    try:

        economic_rows = economic_assumptions_to_rows(
            draft,
            economic_draft
        )

    except ValueError as error:

        st.warning(str(error))

    else:

        financial_dataframe = pd.DataFrame(
            economic_rows
        )

        financial_dataframe["value_sek"] = (
            pd.to_numeric(
                financial_dataframe["value_sek"]
            ).astype(float)
        )

        revision = st.session_state[
            "factory_builder_revision"
        ]

        with st.form("economic_configuration_form"):

            edited_economics = st.data_editor(

                financial_dataframe,

                num_rows="fixed",

                hide_index=True,

                width="stretch",

                disabled=[
                    "cost_category",
                    "resource_id"
                ],

                key=f"factory_economics_editor_{revision}",

                column_config={

                    "cost_category": (
                        st.column_config.TextColumn(
                            "Cost category"
                        )
                    ),

                    "resource_id": (
                        st.column_config.TextColumn(
                            "Resource"
                        )
                    ),

                    "value_sek": (
                        st.column_config.NumberColumn(
                            "Value (SEK)",
                            min_value=0.0,
                            step=1.0,
                            format="%.2f"
                        )
                    )
                }
            )

            submitted_economics = st.form_submit_button(
                "Apply economic assumptions"
            )

            if submitted_economics:

                try:

                    updated = update_economic_assumptions(

                        draft,

                        edited_economics.to_dict(
                            orient="records"
                        )
                    )

                    st.session_state[
                        "factory_builder_economics"
                    ] = updated

                    st.session_state[
                        "factory_builder_revision"
                    ] += 1

                    st.rerun()

                except ValueError as error:

                    st.error(str(error))

        try:

            validate_economics(
                draft,
                economic_draft
            )

            economics_valid = True

            st.success("Economic assumptions are valid")

        except ValueError as error:

            st.warning(str(error))

        st.download_button(

            "Download economic assumptions",

            data=yaml.safe_dump(
                economic_draft,
                sort_keys=False
            ),

            file_name="factory_economics_custom.yaml",

            mime="application/yaml",

            disabled=not economics_valid
        )

else:

    st.info(
        "Complete a valid factory configuration "
        "before configuring economic assumptions."
    )


st.divider()

st.subheader("Simulation preview")

demo_limit_error = (
    public_simulation_limit_error(draft)
    if configuration_valid
    else None
)

if demo_limit_error:

    st.warning(demo_limit_error)


if st.button(
    "Run factory simulation",
    disabled=(
        not configuration_valid
        or demo_limit_error is not None
    ),
    type="primary"
):

    with st.spinner("Simulating factory..."):

        duration = (

            draft["simulation"]["operating_days"]

            * draft["simulation"]["minutes_per_day"]
        )

        st.session_state[
            "factory_builder_result"
        ] = run_factory(
            draft,
            duration_minutes=duration
        )

        st.session_state[
            "factory_builder_result_config"
        ] = deepcopy(draft)


result = st.session_state.get(
    "factory_builder_result"
)


if result is not None:
    

    metrics = result["metrics"]

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Finished products",
        metrics["finished_products"]
    )

    col2.metric(
        "Completed transports",
        metrics["completed_transports"]
    )

    fill_rate = metrics["fill_rate_pct"]

    col3.metric(
        "Fill rate",
        f"{fill_rate:.2f}%" if fill_rate is not None else "N/A"
    )

    production = pd.DataFrame([

        {
            "Production line": line_id,
            "Produced units": units
        }

        for line_id, units in metrics[
            "produced_units_by_line"
        ].items()
    ])

    st.dataframe(
        production,
        hide_index=True,
        width="stretch"
    )

    if economics_valid:

        economics = calculate_factory_economics(
            draft,
            result,
            economic_draft
        )

        st.divider()

        st.subheader("Economic Performance")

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

        cost_breakdown = pd.DataFrame([

            {
                "Cost category": "Material consumption",
                "Cost (SEK)": economics[
                    "material_consumption_cost"
                ]
            },

            {
                "Cost category": "Production",
                "Cost (SEK)": economics[
                    "conversion_cost"
                ]
            },

            {
                "Cost category": "Transport",
                "Cost (SEK)": economics[
                    "transport_cost"
                ]
            },

            {
                "Cost category": "Line overtime",
                "Cost (SEK)": economics[
                    "line_overtime_cost"
                ]
            },

            {
                "Cost category": "Truck overtime",
                "Cost (SEK)": economics[
                    "truck_overtime_cost"
                ]
            }
        ])

        st.dataframe(
            cost_breakdown,
            hide_index=True,
            width="stretch"
        )

    else:

        st.info(
            "Complete the economic assumptions "
            "to view financial performance."
        )

st.divider()

st.subheader("Save simulation run")

saved_result = st.session_state.get(
    "factory_builder_result"
)

saved_config = st.session_state.get(
    "factory_builder_result_config"
)

if public_demo_enabled():

    st.info(
        "Public demo mode: simulations can be explored "
        "but cannot be saved to the shared data warehouse."
    )

elif saved_result is None or saved_config is None:

    st.info(
        "Run a factory simulation before saving."
    )

else:

    st.caption(
        "Save the simulation configuration, "
        "events and results for future analysis."
    )

    with st.form("factory_save_run_form"):

        scenario_id = st.text_input(
            "Scenario name",
            value="custom",
            max_chars=100
        )

        save_requested = st.form_submit_button(
            "Save simulation",
            type="primary"
        )

    if save_requested:

        raw_root = (
            Path(__file__).resolve().parents[2]
            / "data"
            / "factory"
            / "raw"
        )

        try:

            output_folder = save_factory_builder_run(
                session_state=st.session_state,
                raw_root=raw_root,
                scenario_id=scenario_id.strip()
            )

            st.success(
                "Simulation saved successfully."
            )

            st.write(
                f"Run ID: {output_folder.name}"
            )

            st.write(
                f"Events saved: "
                f"{len(saved_result['events']):,}"
            )

        except (ValueError, TypeError, OSError, KeyError) as error:

            st.error(
                f"Unable to save simulation: {error}"
            )