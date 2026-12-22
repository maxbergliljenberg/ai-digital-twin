import pytest

from src.ui.factory_forms import (
    materials_to_rows,
    materials_from_rows,
    update_materials
)

from src.ui.factory_forms import (
    locations_to_rows,
    locations_from_rows,
    update_locations
)

from src.ui.factory_forms import (
    production_lines_to_rows,
    production_connections_to_rows,
    update_production_lines,
    production_capacity_rows
)

from src.ui.factory_forms import (
    zones_to_rows,
    update_zones,
    travel_matrix_to_rows,
    update_travel_matrix
)

from src.ui.factory_forms import (
    trucks_to_rows,
    truck_service_zones_to_rows,
    update_trucks
)

from src.ui.factory_forms import (
    transport_routes_to_rows,
    update_transport_routes,
    transport_route_preview
)

from src.ui.factory_forms import (
    suppliers_to_rows,
    customers_to_rows,
    update_external_flows,
    external_flow_preview
)

from src.ui.factory_forms import (
    resource_overtime_to_rows,
    update_simulation_schedule,
    schedule_preview
)

from src.ui.factory_forms import (
    disruptions_to_rows,
    cancelled_deliveries_to_rows,
    update_disruptions
)

@pytest.fixture
def config():

    return {
        "materials": {
            "RAW_A": {
                "name": "Material A",
                "units_per_rack": 20
            }
        }
    }


def test_material_roundtrip(config):

    rows = materials_to_rows(config)

    materials = materials_from_rows(rows)

    assert materials == config["materials"]


def test_add_material(config):

    rows = materials_to_rows(config)

    rows.append({
        "material_id": "RAW_B",
        "name": "Material B",
        "units_per_rack": 50
    })

    updated = update_materials(config, rows)

    assert len(updated["materials"]) == 2

    assert updated["materials"]["RAW_B"][
        "units_per_rack"
    ] == 50


def test_duplicate_material(config):

    rows = materials_to_rows(config)

    rows.append(rows[0].copy())

    with pytest.raises(
        ValueError,
        match="Duplicate material ID"
    ):

        materials_from_rows(rows)


def test_invalid_container_size(config):

    rows = materials_to_rows(config)

    rows[0]["units_per_rack"] = 2.5

    with pytest.raises(
        ValueError,
        match="Invalid rack size"
    ):

        materials_from_rows(rows)


def test_missing_material_id(config):

    rows = materials_to_rows(config)

    rows[0]["material_id"] = ""

    with pytest.raises(
        ValueError,
        match="Invalid material ID"
    ):

        materials_from_rows(rows)


def test_original_config_unchanged(config):

    rows = materials_to_rows(config)

    rows[0]["units_per_rack"] = 30

    updated = update_materials(config, rows)

    assert config["materials"]["RAW_A"][
        "units_per_rack"
    ] == 20

    assert updated["materials"]["RAW_A"][
        "units_per_rack"
    ] == 30

@pytest.fixture
def storage_config():

    return {

        "zones": [
            "WAREHOUSE",
            "AREA_01"
        ],

        "materials": {
            "RAW_A": {
                "name": "Material A",
                "units_per_rack": 20
            }
        },

        "locations": {

            "WAREHOUSE_A": {
                "zone": "WAREHOUSE",
                "material_id": "RAW_A",
                "initial_units": 100,
                "capacity_units": None
            }

        }
    }


def test_location_roundtrip(storage_config):

    rows = locations_to_rows(storage_config)

    locations = locations_from_rows(
        storage_config,
        rows
    )

    assert locations == storage_config["locations"]


def test_add_location(storage_config):

    rows = locations_to_rows(storage_config)

    rows.append({
        "location_id": "LINE_INPUT",
        "zone": "AREA_01",
        "material_id": "RAW_A",
        "initial_units": 20,
        "capacity_units": 60
    })

    updated = update_locations(
        storage_config,
        rows
    )

    assert len(updated["locations"]) == 2

    assert updated["locations"]["LINE_INPUT"][
        "capacity_units"
    ] == 60


def test_duplicate_location(storage_config):

    rows = locations_to_rows(storage_config)

    rows.append(rows[0].copy())

    with pytest.raises(
        ValueError,
        match="Duplicate location ID"
    ):

        locations_from_rows(storage_config, rows)


def test_location_unknown_material(storage_config):

    rows = locations_to_rows(storage_config)

    rows[0]["material_id"] = "UNKNOWN"

    with pytest.raises(
        ValueError,
        match="Unknown material"
    ):

        locations_from_rows(storage_config, rows)


def test_location_unknown_zone(storage_config):

    rows = locations_to_rows(storage_config)

    rows[0]["zone"] = "UNKNOWN"

    with pytest.raises(
        ValueError,
        match="Unknown zone"
    ):

        locations_from_rows(storage_config, rows)


def test_location_capacity_exceeded(storage_config):

    rows = locations_to_rows(storage_config)

    rows[0]["capacity_units"] = 50

    with pytest.raises(
        ValueError,
        match="Initial stock exceeds capacity"
    ):

        locations_from_rows(storage_config, rows)


def test_blank_capacity(storage_config):

    rows = locations_to_rows(storage_config)

    rows[0]["capacity_units"] = float("nan")

    locations = locations_from_rows(
        storage_config,
        rows
    )

    assert locations["WAREHOUSE_A"][
        "capacity_units"
    ] is None


def test_original_locations_unchanged(storage_config):

    rows = locations_to_rows(storage_config)

    rows[0]["initial_units"] = 200

    updated = update_locations(
        storage_config,
        rows
    )

    assert storage_config["locations"]["WAREHOUSE_A"][
        "initial_units"
    ] == 100

    assert updated["locations"]["WAREHOUSE_A"][
        "initial_units"
    ] == 200

@pytest.fixture
def production_config():

    return {

        "zones": [
            "AREA_01",
            "AREA_02"
        ],

        "materials": {

            "RAW_A": {
                "units_per_rack": 20
            },

            "RAW_B": {
                "units_per_rack": 20
            },

            "RAW_C": {
                "units_per_rack": 20
            },

            "COMPONENT": {
                "units_per_rack": 10
            }
        },

        "locations": {

            "INPUT_A": {
                "zone": "AREA_01",
                "material_id": "RAW_A"
            },

            "INPUT_B": {
                "zone": "AREA_01",
                "material_id": "RAW_B"
            },

            "INPUT_C": {
                "zone": "AREA_01",
                "material_id": "RAW_C"
            },

            "OUTPUT": {
                "zone": "AREA_01",
                "material_id": "COMPONENT"
            },

            "INPUT_A_2": {
                "zone": "AREA_02",
                "material_id": "RAW_A"
            },

            "OUTPUT_2": {
                "zone": "AREA_02",
                "material_id": "COMPONENT"
            }
        },

        "production_lines": [

            {
                "line_id": "LINE_01",
                "name": "First line",
                "zone": "AREA_01",
                "role": "component",
                "cycle_time_seconds": 120,

                "inputs": [
                    {
                        "location_id": "INPUT_A",
                        "units_per_cycle": 2
                    },
                    {
                        "location_id": "INPUT_B",
                        "units_per_cycle": 1
                    }
                ],

                "outputs": [
                    {
                        "location_id": "OUTPUT",
                        "units_per_cycle": 1
                    }
                ]
            }
        ]
    }


def test_production_roundtrip(production_config):

    updated = update_production_lines(
        production_config,
        production_lines_to_rows(production_config),
        production_connections_to_rows(production_config)
    )

    assert updated == production_config


def test_add_production_line(production_config):

    lines = production_lines_to_rows(production_config)

    connections = production_connections_to_rows(
        production_config
    )

    lines.append({

        "line_id": "LINE_02",
        "name": "Second line",
        "zone": "AREA_02",
        "role": "component",
        "cycle_time_seconds": 60
    })

    connections.extend([

        {
            "line_id": "LINE_02",
            "direction": "inputs",
            "location_id": "INPUT_A_2",
            "units_per_cycle": 1
        },

        {
            "line_id": "LINE_02",
            "direction": "outputs",
            "location_id": "OUTPUT_2",
            "units_per_cycle": 1
        }
    ])

    updated = update_production_lines(
        production_config,
        lines,
        connections
    )

    assert len(updated["production_lines"]) == 2

    assert updated["production_lines"][1]["inputs"][0][
        "location_id"
    ] == "INPUT_A_2"


def test_add_input_material(production_config):

    connections = production_connections_to_rows(
        production_config
    )

    connections.append({

        "line_id": "LINE_01",
        "direction": "inputs",
        "location_id": "INPUT_C",
        "units_per_cycle": 3
    })

    updated = update_production_lines(
        production_config,
        production_lines_to_rows(production_config),
        connections
    )

    assert len(
        updated["production_lines"][0]["inputs"]
    ) == 3


def test_duplicate_line_id(production_config):

    lines = production_lines_to_rows(production_config)

    lines.append(lines[0].copy())

    with pytest.raises(
        ValueError,
        match="Duplicate production line ID"
    ):

        update_production_lines(
            production_config,
            lines,
            []
        )


def test_unknown_connection_line(production_config):

    connections = production_connections_to_rows(
        production_config
    )

    connections[0]["line_id"] = "UNKNOWN"

    with pytest.raises(
        ValueError,
        match="Unknown connection line"
    ):

        update_production_lines(
            production_config,
            production_lines_to_rows(production_config),
            connections
        )


def test_unknown_connection_location(production_config):

    connections = production_connections_to_rows(
        production_config
    )

    connections[0]["location_id"] = "UNKNOWN"

    with pytest.raises(
        ValueError,
        match="Unknown location"
    ):

        update_production_lines(
            production_config,
            production_lines_to_rows(production_config),
            connections
        )


def test_duplicate_connection(production_config):

    connections = production_connections_to_rows(
        production_config
    )

    connections.append(connections[0].copy())

    with pytest.raises(
        ValueError,
        match="Duplicate location connection"
    ):

        update_production_lines(
            production_config,
            production_lines_to_rows(production_config),
            connections
        )


def test_form_invalid_cycle_time(production_config):

    lines = production_lines_to_rows(production_config)

    lines[0]["cycle_time_seconds"] = 0

    with pytest.raises(
        ValueError,
        match="Invalid cycle time"
    ):

        update_production_lines(
            production_config,
            lines,
            []
        )


def test_rack_fill_capacity(production_config):

    rows = production_capacity_rows(
        production_config
    )

    assert rows[0]["first_full_rack_minutes"] == 20

    assert rows[0]["theoretical_units_per_hour"] == 30


def test_original_production_unchanged(production_config):

    lines = production_lines_to_rows(production_config)

    lines[0]["cycle_time_seconds"] = 60

    updated = update_production_lines(
        production_config,
        lines,
        production_connections_to_rows(production_config)
    )

    assert production_config["production_lines"][0][
        "cycle_time_seconds"
    ] == 120

    assert updated["production_lines"][0][
        "cycle_time_seconds"
    ] == 60

@pytest.fixture
def zone_config():

    return {

        "zones": [
            "AREA_01",
            "AREA_02"
        ],

        "zone_travel_minutes": {

            "AREA_01": {
                "AREA_01": 0,
                "AREA_02": 2
            },

            "AREA_02": {
                "AREA_01": 3,
                "AREA_02": 0
            }
        },

        "locations": {
            "LOCATION_01": {
                "zone": "AREA_01"
            }
        }
    }


def test_add_zone(zone_config):

    rows = zones_to_rows(zone_config)

    rows.append({
        "zone_id": "AREA_03"
    })

    updated = update_zones(
        zone_config,
        rows
    )

    assert len(updated["zones"]) == 3

    assert updated["zone_travel_minutes"][
        "AREA_01"
    ]["AREA_02"] == 2

    assert updated["zone_travel_minutes"][
        "AREA_01"
    ]["AREA_03"] is None

    assert updated["zone_travel_minutes"][
        "AREA_03"
    ]["AREA_03"] == 0

    assert len(zone_config["zones"]) == 2


def test_duplicate_zone(zone_config):

    rows = zones_to_rows(zone_config)

    rows.append(rows[0].copy())

    with pytest.raises(
        ValueError,
        match="Duplicate zone ID"
    ):

        update_zones(zone_config, rows)


def test_remove_zone_preserves_locations(zone_config):

    rows = [
        {"zone_id": "AREA_02"}
    ]

    updated = update_zones(
        zone_config,
        rows
    )

    assert updated["zones"] == ["AREA_02"]

    assert "LOCATION_01" in updated["locations"]


def test_travel_matrix_roundtrip(zone_config):

    rows = travel_matrix_to_rows(zone_config)

    updated = update_travel_matrix(
        zone_config,
        rows
    )

    assert updated == zone_config


def test_asymmetric_travel_times(zone_config):

    rows = travel_matrix_to_rows(zone_config)

    rows[0]["to__AREA_02"] = 5

    updated = update_travel_matrix(
        zone_config,
        rows
    )

    assert updated["zone_travel_minutes"][
        "AREA_01"
    ]["AREA_02"] == 5

    assert updated["zone_travel_minutes"][
        "AREA_02"
    ]["AREA_01"] == 3


def test_blank_travel_time(zone_config):

    rows = travel_matrix_to_rows(zone_config)

    rows[0]["to__AREA_02"] = float("nan")

    updated = update_travel_matrix(
        zone_config,
        rows
    )

    assert updated["zone_travel_minutes"][
        "AREA_01"
    ]["AREA_02"] is None


def test_negative_travel_time(zone_config):

    rows = travel_matrix_to_rows(zone_config)

    rows[0]["to__AREA_02"] = -5

    with pytest.raises(
        ValueError,
        match="Invalid travel time"
    ):

        update_travel_matrix(zone_config, rows)


def test_same_zone_travel_time(zone_config):

    rows = travel_matrix_to_rows(zone_config)

    rows[0]["to__AREA_01"] = 5

    with pytest.raises(
        ValueError,
        match="Same-zone travel must be zero"
    ):

        update_travel_matrix(zone_config, rows)

@pytest.fixture
def truck_config():

    return {

        "zones": [
            "AREA_01",
            "AREA_02"
        ],

        "trucks": [

            {
                "truck_id": "TRUCK_01",
                "home_zone": "AREA_01",
                "capacity_racks": 1,
                "allowed_service_zones": [
                    "AREA_01",
                    "AREA_02"
                ]
            }
        ],

        "dispatch": {
            "allow_cross_area_support": True,
            "prefer_home_zone": True,
            "minimum_wait_before_help_minutes": 3
        }
    }


def test_truck_roundtrip(truck_config):

    updated = update_trucks(
        truck_config,
        trucks_to_rows(truck_config),
        truck_service_zones_to_rows(truck_config)
    )

    assert updated == truck_config


def test_add_truck(truck_config):

    trucks = trucks_to_rows(truck_config)

    service = truck_service_zones_to_rows(
        truck_config
    )

    trucks.append({

        "truck_id": "TRUCK_02",
        "home_zone": "AREA_02",
        "capacity_racks": 2
    })

    service.extend([

        {
            "truck_id": "TRUCK_02",
            "service_zone": "AREA_02"
        },

        {
            "truck_id": "TRUCK_02",
            "service_zone": "AREA_01"
        }
    ])

    updated = update_trucks(
        truck_config,
        trucks,
        service
    )

    assert len(updated["trucks"]) == 2

    assert updated["trucks"][1]["capacity_racks"] == 2

    assert len(
        updated["trucks"][1]["allowed_service_zones"]
    ) == 2


def test_duplicate_truck_form(truck_config):

    rows = trucks_to_rows(truck_config)

    rows.append(rows[0].copy())

    with pytest.raises(
        ValueError,
        match="Duplicate truck ID"
    ):

        update_trucks(truck_config, rows, [])


def test_unknown_home_zone(truck_config):

    rows = trucks_to_rows(truck_config)

    rows[0]["home_zone"] = "UNKNOWN"

    with pytest.raises(
        ValueError,
        match="Unknown home zone"
    ):

        update_trucks(truck_config, rows, [])


def test_invalid_truck_form_capacity(truck_config):

    rows = trucks_to_rows(truck_config)

    rows[0]["capacity_racks"] = 0

    with pytest.raises(
        ValueError,
        match="Invalid truck capacity"
    ):

        update_trucks(truck_config, rows, [])


def test_unknown_service_truck(truck_config):

    service = truck_service_zones_to_rows(
        truck_config
    )

    service[0]["truck_id"] = "UNKNOWN"

    with pytest.raises(
        ValueError,
        match="Unknown service truck"
    ):

        update_trucks(
            truck_config,
            trucks_to_rows(truck_config),
            service
        )


def test_unknown_truck_service_zone(truck_config):

    service = truck_service_zones_to_rows(
        truck_config
    )

    service[0]["service_zone"] = "UNKNOWN"

    with pytest.raises(
        ValueError,
        match="Unknown service zone"
    ):

        update_trucks(
            truck_config,
            trucks_to_rows(truck_config),
            service
        )


def test_duplicate_service_zone(truck_config):

    service = truck_service_zones_to_rows(
        truck_config
    )

    service.append(service[0].copy())

    with pytest.raises(
        ValueError,
        match="Duplicate service zone"
    ):

        update_trucks(
            truck_config,
            trucks_to_rows(truck_config),
            service
        )


def test_update_dispatch_policy(truck_config):

    updated = update_trucks(

        truck_config,

        trucks_to_rows(truck_config),

        truck_service_zones_to_rows(truck_config),

        dispatch={
            "allow_cross_area_support": False,
            "prefer_home_zone": True,
            "minimum_wait_before_help_minutes": 5
        }
    )

    assert updated["dispatch"][
        "allow_cross_area_support"
    ] is False

    assert updated["dispatch"][
        "minimum_wait_before_help_minutes"
    ] == 5

    assert truck_config["dispatch"][
        "allow_cross_area_support"
    ] is True


def test_invalid_support_waiting_time(truck_config):

    with pytest.raises(
        ValueError,
        match="Invalid cross-area support waiting time"
    ):

        update_trucks(

            truck_config,

            trucks_to_rows(truck_config),

            truck_service_zones_to_rows(truck_config),

            dispatch={
                "allow_cross_area_support": True,
                "prefer_home_zone": True,
                "minimum_wait_before_help_minutes": -1
            }
        )

@pytest.fixture
def route_config():

    return {

        "materials": {

            "RAW_A": {
                "units_per_rack": 20
            },

            "COMPONENT": {
                "units_per_rack": 10
            }
        },

        "locations": {

            "WAREHOUSE": {
                "zone": "WAREHOUSE",
                "material_id": "RAW_A"
            },

            "LINE_INPUT": {
                "zone": "AREA_01",
                "material_id": "RAW_A"
            },

            "LINE_INPUT_EXTRA": {
                "zone": "AREA_02",
                "material_id": "RAW_A"
            },

            "LINE_OUTPUT": {
                "zone": "AREA_01",
                "material_id": "COMPONENT"
            },

            "ASSEMBLY_INPUT": {
                "zone": "ASSEMBLY",
                "material_id": "COMPONENT"
            }
        },

        "transport_defaults": {
            "racks_per_job": 1,
            "local_pickup_minutes": 0.5,
            "loading_minutes": 0.5,
            "unloading_minutes": 0.5,
            "ready_minutes": 0.5
        },

        "transport_routes": [

            {
                "route_id": "ROUTE_01",
                "type": "inbound",
                "service_zone": "AREA_01",
                "source": "WAREHOUSE",
                "destination": "LINE_INPUT",
                "priority": 1,
                "loaded_travel_minutes": 2,

                "trigger": {
                    "type": "reorder_point",
                    "threshold_units": 20
                }
            },

            {
                "route_id": "ROUTE_02",
                "type": "outbound",
                "service_zone": "AREA_01",
                "source": "LINE_OUTPUT",
                "destination": "ASSEMBLY_INPUT",
                "priority": 2,
                "loaded_travel_minutes": 3,

                "trigger": {
                    "type": "full_rack"
                }
            }
        ]
    }


def test_transport_route_roundtrip(route_config):

    updated = update_transport_routes(
        route_config,
        transport_routes_to_rows(route_config)
    )

    assert updated == route_config


def test_add_transport_route(route_config):

    rows = transport_routes_to_rows(route_config)

    new_route = rows[0].copy()

    new_route["route_id"] = "ROUTE_03"

    new_route["destination"] = "LINE_INPUT_EXTRA"

    rows.append(new_route)

    updated = update_transport_routes(
        route_config,
        rows
    )

    assert len(updated["transport_routes"]) == 3

    assert updated["transport_routes"][2][
        "service_zone"
    ] == "AREA_02"


def test_outbound_trigger(route_config):

    rows = transport_routes_to_rows(route_config)

    rows[1]["threshold_units"] = 100

    updated = update_transport_routes(
        route_config,
        rows
    )

    assert updated["transport_routes"][1]["trigger"] == {
        "type": "full_rack"
    }


def test_individual_transport_override(route_config):

    rows = transport_routes_to_rows(route_config)

    rows[0]["loading_minutes"] = 2.5

    updated = update_transport_routes(
        route_config,
        rows
    )

    preview = transport_route_preview(updated)

    assert preview[0]["base_duration_minutes"] == 6

    assert "loading_minutes" not in (
        route_config["transport_routes"][0]
    )


def test_clear_transport_override(route_config):

    route_config["transport_routes"][0][
        "loading_minutes"
    ] = 2.5

    rows = transport_routes_to_rows(route_config)

    rows[0]["loading_minutes"] = float("nan")

    updated = update_transport_routes(
        route_config,
        rows
    )

    assert "loading_minutes" not in (
        updated["transport_routes"][0]
    )

    assert transport_route_preview(updated)[0][
        "base_duration_minutes"
    ] == 4


def test_route_material_mismatch(route_config):

    rows = transport_routes_to_rows(route_config)

    rows[0]["destination"] = "ASSEMBLY_INPUT"

    with pytest.raises(
        ValueError,
        match="Material mismatch"
    ):

        update_transport_routes(route_config, rows)


def test_duplicate_route_form(route_config):

    rows = transport_routes_to_rows(route_config)

    rows.append(rows[0].copy())

    with pytest.raises(
        ValueError,
        match="Duplicate route ID"
    ):

        update_transport_routes(route_config, rows)


def test_negative_loaded_travel(route_config):

    rows = transport_routes_to_rows(route_config)

    rows[0]["loaded_travel_minutes"] = -2

    with pytest.raises(
        ValueError,
        match="Invalid loaded travel time"
    ):

        update_transport_routes(route_config, rows)


def test_missing_reorder_point(route_config):

    rows = transport_routes_to_rows(route_config)

    rows[0]["threshold_units"] = None

    with pytest.raises(
        ValueError,
        match="Invalid reorder point"
    ):

        update_transport_routes(route_config, rows)


def test_invalid_transport_default(route_config):

    rows = transport_routes_to_rows(route_config)

    with pytest.raises(
        ValueError,
        match="Invalid transport default"
    ):

        update_transport_routes(

            route_config,

            rows,

            defaults={
                "loading_minutes": -1
            }
        )

@pytest.fixture
def external_config():

    return {

        "simulation": {
            "operating_days": 7,
            "minutes_per_day": 1440
        },

        "calendar": {
            "saturday_hours": 0,
            "sunday_hours": 0
        },

        "locations": {

            "WAREHOUSE": {
                "material_id": "RAW_A"
            },

            "FINISHED": {
                "material_id": "CAR"
            }
        },

        "suppliers": [

            {
                "supplier_id": "SUPPLIER_01",
                "destination": "WAREHOUSE",
                "delivery_quantity": 10,
                "delivery_interval_minutes": 480,
                "cancelled_deliveries": []
            }
        ],

        "customers": [

            {
                "customer_id": "CUSTOMER_01",
                "source": "FINISHED",
                "order_quantity": 4,
                "order_interval_minutes": 480
            }
        ]
    }


def test_external_flow_roundtrip(external_config):

    updated = update_external_flows(
        external_config,
        suppliers_to_rows(external_config),
        customers_to_rows(external_config)
    )

    assert updated == external_config


def test_add_supplier(external_config):

    suppliers = suppliers_to_rows(external_config)

    new_supplier = suppliers[0].copy()

    new_supplier["supplier_id"] = "SUPPLIER_02"

    suppliers.append(new_supplier)

    updated = update_external_flows(
        external_config,
        suppliers,
        customers_to_rows(external_config)
    )

    assert len(updated["suppliers"]) == 2


def test_add_customer(external_config):

    customers = customers_to_rows(external_config)

    new_customer = customers[0].copy()

    new_customer["customer_id"] = "CUSTOMER_02"

    customers.append(new_customer)

    updated = update_external_flows(
        external_config,
        suppliers_to_rows(external_config),
        customers
    )

    assert len(updated["customers"]) == 2


def test_remove_external_flows(external_config):

    updated = update_external_flows(
        external_config,
        [],
        []
    )

    assert updated["suppliers"] == []

    assert updated["customers"] == []


def test_duplicate_supplier_id(external_config):

    suppliers = suppliers_to_rows(external_config)

    suppliers.append(suppliers[0].copy())

    with pytest.raises(
        ValueError,
        match="Duplicate ID"
    ):

        update_external_flows(
            external_config,
            suppliers,
            []
        )


def test_external_unknown_location(external_config):

    customers = customers_to_rows(external_config)

    customers[0]["source"] = "UNKNOWN"

    with pytest.raises(
        ValueError,
        match="Unknown location"
    ):

        update_external_flows(
            external_config,
            [],
            customers
        )


def test_invalid_external_quantity(external_config):

    suppliers = suppliers_to_rows(external_config)

    suppliers[0]["delivery_quantity"] = 0

    with pytest.raises(
        ValueError,
        match="Invalid quantity"
    ):

        update_external_flows(
            external_config,
            suppliers,
            []
        )


def test_invalid_external_interval(external_config):

    customers = customers_to_rows(external_config)

    customers[0]["order_interval_minutes"] = 0

    with pytest.raises(
        ValueError,
        match="Invalid interval"
    ):

        update_external_flows(
            external_config,
            [],
            customers
        )


def test_preserve_cancelled_deliveries(external_config):

    external_config["suppliers"][0][
        "cancelled_deliveries"
    ] = [1]

    suppliers = suppliers_to_rows(external_config)

    suppliers[0]["delivery_quantity"] = 50

    updated = update_external_flows(
        external_config,
        suppliers,
        customers_to_rows(external_config)
    )

    assert updated["suppliers"][0][
        "cancelled_deliveries"
    ] == [1]

    assert external_config["suppliers"][0][
        "delivery_quantity"
    ] == 10


@pytest.fixture
def external_config():

    return {

        "simulation": {
            "operating_days": 7,
            "minutes_per_day": 1440
        },

        "calendar": {
            "saturday_hours": 0,
            "sunday_hours": 0
        },

        "locations": {

            "WAREHOUSE": {
                "material_id": "RAW_A"
            },

            "FINISHED": {
                "material_id": "CAR"
            }
        },

        "suppliers": [

            {
                "supplier_id": "SUPPLIER_01",
                "destination": "WAREHOUSE",
                "delivery_quantity": 10,
                "delivery_interval_minutes": 480,
                "cancelled_deliveries": []
            }
        ],

        "customers": [

            {
                "customer_id": "CUSTOMER_01",
                "source": "FINISHED",
                "order_quantity": 4,
                "order_interval_minutes": 480
            }
        ]
    }


def test_external_flow_roundtrip(external_config):

    updated = update_external_flows(
        external_config,
        suppliers_to_rows(external_config),
        customers_to_rows(external_config)
    )

    assert updated == external_config


def test_add_supplier(external_config):

    suppliers = suppliers_to_rows(external_config)

    new_supplier = suppliers[0].copy()

    new_supplier["supplier_id"] = "SUPPLIER_02"

    suppliers.append(new_supplier)

    updated = update_external_flows(
        external_config,
        suppliers,
        customers_to_rows(external_config)
    )

    assert len(updated["suppliers"]) == 2


def test_add_customer(external_config):

    customers = customers_to_rows(external_config)

    new_customer = customers[0].copy()

    new_customer["customer_id"] = "CUSTOMER_02"

    customers.append(new_customer)

    updated = update_external_flows(
        external_config,
        suppliers_to_rows(external_config),
        customers
    )

    assert len(updated["customers"]) == 2


def test_remove_external_flows(external_config):

    updated = update_external_flows(
        external_config,
        [],
        []
    )

    assert updated["suppliers"] == []

    assert updated["customers"] == []


def test_duplicate_supplier_id(external_config):

    suppliers = suppliers_to_rows(external_config)

    suppliers.append(suppliers[0].copy())

    with pytest.raises(
        ValueError,
        match="Duplicate ID"
    ):

        update_external_flows(
            external_config,
            suppliers,
            []
        )


def test_external_unknown_location(external_config):

    customers = customers_to_rows(external_config)

    customers[0]["source"] = "UNKNOWN"

    with pytest.raises(
        ValueError,
        match="Unknown location"
    ):

        update_external_flows(
            external_config,
            [],
            customers
        )


def test_invalid_external_quantity(external_config):

    suppliers = suppliers_to_rows(external_config)

    suppliers[0]["delivery_quantity"] = 0

    with pytest.raises(
        ValueError,
        match="Invalid quantity"
    ):

        update_external_flows(
            external_config,
            suppliers,
            []
        )


def test_invalid_external_interval(external_config):

    customers = customers_to_rows(external_config)

    customers[0]["order_interval_minutes"] = 0

    with pytest.raises(
        ValueError,
        match="Invalid interval"
    ):

        update_external_flows(
            external_config,
            [],
            customers
        )


def test_preserve_cancelled_deliveries(external_config):

    external_config["suppliers"][0][
        "cancelled_deliveries"
    ] = [1]

    suppliers = suppliers_to_rows(external_config)

    suppliers[0]["delivery_quantity"] = 50

    updated = update_external_flows(
        external_config,
        suppliers,
        customers_to_rows(external_config)
    )

    assert updated["suppliers"][0][
        "cancelled_deliveries"
    ] == [1]

    assert external_config["suppliers"][0][
        "delivery_quantity"
    ] == 10


@pytest.fixture
def external_config():

    return {

        "simulation": {
            "operating_days": 7,
            "minutes_per_day": 1440
        },

        "calendar": {
            "saturday_hours": 0,
            "sunday_hours": 0
        },

        "locations": {

            "WAREHOUSE": {
                "material_id": "RAW_A"
            },

            "FINISHED": {
                "material_id": "CAR"
            }
        },

        "suppliers": [

            {
                "supplier_id": "SUPPLIER_01",
                "destination": "WAREHOUSE",
                "delivery_quantity": 10,
                "delivery_interval_minutes": 480,
                "cancelled_deliveries": []
            }
        ],

        "customers": [

            {
                "customer_id": "CUSTOMER_01",
                "source": "FINISHED",
                "order_quantity": 4,
                "order_interval_minutes": 480
            }
        ]
    }


def test_external_flow_roundtrip(external_config):

    updated = update_external_flows(
        external_config,
        suppliers_to_rows(external_config),
        customers_to_rows(external_config)
    )

    assert updated == external_config


def test_add_supplier(external_config):

    suppliers = suppliers_to_rows(external_config)

    new_supplier = suppliers[0].copy()

    new_supplier["supplier_id"] = "SUPPLIER_02"

    suppliers.append(new_supplier)

    updated = update_external_flows(
        external_config,
        suppliers,
        customers_to_rows(external_config)
    )

    assert len(updated["suppliers"]) == 2


def test_add_customer(external_config):

    customers = customers_to_rows(external_config)

    new_customer = customers[0].copy()

    new_customer["customer_id"] = "CUSTOMER_02"

    customers.append(new_customer)

    updated = update_external_flows(
        external_config,
        suppliers_to_rows(external_config),
        customers
    )

    assert len(updated["customers"]) == 2


def test_remove_external_flows(external_config):

    updated = update_external_flows(
        external_config,
        [],
        []
    )

    assert updated["suppliers"] == []

    assert updated["customers"] == []


def test_duplicate_supplier_id(external_config):

    suppliers = suppliers_to_rows(external_config)

    suppliers.append(suppliers[0].copy())

    with pytest.raises(
        ValueError,
        match="Duplicate ID"
    ):

        update_external_flows(
            external_config,
            suppliers,
            []
        )


def test_external_unknown_location(external_config):

    customers = customers_to_rows(external_config)

    customers[0]["source"] = "UNKNOWN"

    with pytest.raises(
        ValueError,
        match="Unknown location"
    ):

        update_external_flows(
            external_config,
            [],
            customers
        )


def test_invalid_external_quantity(external_config):

    suppliers = suppliers_to_rows(external_config)

    suppliers[0]["delivery_quantity"] = 0

    with pytest.raises(
        ValueError,
        match="Invalid quantity"
    ):

        update_external_flows(
            external_config,
            suppliers,
            []
        )


def test_invalid_external_interval(external_config):

    customers = customers_to_rows(external_config)

    customers[0]["order_interval_minutes"] = 0

    with pytest.raises(
        ValueError,
        match="Invalid interval"
    ):

        update_external_flows(
            external_config,
            [],
            customers
        )


def test_preserve_cancelled_deliveries(external_config):

    external_config["suppliers"][0][
        "cancelled_deliveries"
    ] = [1]

    suppliers = suppliers_to_rows(external_config)

    suppliers[0]["delivery_quantity"] = 50

    updated = update_external_flows(
        external_config,
        suppliers,
        customers_to_rows(external_config)
    )

    assert updated["suppliers"][0][
        "cancelled_deliveries"
    ] == [1]

    assert external_config["suppliers"][0][
        "delivery_quantity"
    ] == 10


def test_external_flow_preview(external_config):

    rows = external_flow_preview(external_config)

    assert rows[0]["scheduled_events"] == 15

    assert rows[0]["scheduled_units"] == 150

    assert rows[1]["scheduled_events"] == 15

    assert rows[1]["scheduled_units"] == 60

@pytest.fixture
def schedule_config():

    return {

        "simulation": {
            "operating_days": 7,
            "minutes_per_day": 1440
        },

        "calendar": {
            "saturday_hours": 0,
            "sunday_hours": 0
        },

        "production_lines": [
            {
                "line_id": "LINE_01"
            }
        ],

        "trucks": [
            {
                "truck_id": "TRUCK_01"
            }
        ]
    }


def test_schedule_roundtrip(schedule_config):

    updated = update_simulation_schedule(
        schedule_config,
        7,
        0,
        0,
        resource_overtime_to_rows(schedule_config)
    )

    assert updated == schedule_config


def test_default_overtime(schedule_config):

    updated = update_simulation_schedule(
        schedule_config,
        7,
        8,
        0,
        resource_overtime_to_rows(schedule_config)
    )

    preview = schedule_preview(updated)

    assert preview[0]["overtime_hours"] == 8

    assert preview[1]["overtime_hours"] == 8


def test_individual_overtime_form(schedule_config):

    rows = resource_overtime_to_rows(
        schedule_config
    )

    rows[0]["saturday_hours"] = 8

    rows[0]["sunday_hours"] = 0

    updated = update_simulation_schedule(
        schedule_config,
        7,
        0,
        0,
        rows
    )

    preview = schedule_preview(updated)

    assert preview[0]["total_scheduled_hours"] == 128

    assert preview[1]["total_scheduled_hours"] == 120


def test_explicit_zero_overtime(schedule_config):

    rows = resource_overtime_to_rows(
        schedule_config
    )

    rows[0]["saturday_hours"] = 0

    rows[0]["sunday_hours"] = 0

    updated = update_simulation_schedule(
        schedule_config,
        7,
        8,
        0,
        rows
    )

    preview = schedule_preview(updated)

    assert preview[0]["overtime_hours"] == 0

    assert preview[1]["overtime_hours"] == 8


def test_clear_individual_overtime(schedule_config):

    schedule_config["production_lines"][0]["overtime"] = {
        "saturday_hours": 8,
        "sunday_hours": 0
    }

    rows = resource_overtime_to_rows(
        schedule_config
    )

    rows[0]["saturday_hours"] = None

    rows[0]["sunday_hours"] = None

    updated = update_simulation_schedule(
        schedule_config,
        7,
        0,
        0,
        rows
    )

    assert "overtime" not in updated[
        "production_lines"
    ][0]


def test_partial_overtime_override(schedule_config):

    rows = resource_overtime_to_rows(
        schedule_config
    )

    rows[0]["saturday_hours"] = 8

    with pytest.raises(
        ValueError,
        match="Both overtime values must be set"
    ):

        update_simulation_schedule(
            schedule_config,
            7,
            0,
            0,
            rows
        )


def test_invalid_schedule_hours(schedule_config):

    with pytest.raises(
        ValueError,
        match="Invalid overtime hours"
    ):

        update_simulation_schedule(
            schedule_config,
            7,
            25,
            0,
            resource_overtime_to_rows(schedule_config)
        )


def test_invalid_simulation_days(schedule_config):

    with pytest.raises(
        ValueError,
        match="Simulation period cannot exceed 28 days"
    ):

        update_simulation_schedule(
            schedule_config,
            29,
            0,
            0,
            resource_overtime_to_rows(schedule_config)
        )


def test_missing_overtime_resource(schedule_config):

    rows = resource_overtime_to_rows(
        schedule_config
    )

    with pytest.raises(
        ValueError,
        match="Missing overtime resource"
    ):

        update_simulation_schedule(
            schedule_config,
            7,
            0,
            0,
            rows[:1]
        )


def test_duplicate_overtime_resource(schedule_config):

    rows = resource_overtime_to_rows(
        schedule_config
    )

    rows.append(rows[0].copy())

    with pytest.raises(
        ValueError,
        match="Duplicate overtime resource"
    ):

        update_simulation_schedule(
            schedule_config,
            7,
            0,
            0,
            rows
        )

@pytest.fixture
def disruption_config():

    return {

        "simulation": {
            "operating_days": 7,
            "minutes_per_day": 1440
        },

        "production_lines": [
            {
                "line_id": "LINE_01"
            }
        ],

        "trucks": [
            {
                "truck_id": "TRUCK_01"
            }
        ],

        "suppliers": [
            {
                "supplier_id": "SUPPLIER_01",
                "cancelled_deliveries": [1]
            }
        ],

        "disruptions": {

            "line_stops": [

                {
                    "disruption_id": "STOP_01",
                    "line_id": "LINE_01",
                    "start_minutes": 1440,
                    "duration_minutes": 480
                }
            ],

            "truck_stops": []
        }
    }


def test_disruption_roundtrip(disruption_config):

    updated = update_disruptions(
        disruption_config,
        disruptions_to_rows(disruption_config),
        cancelled_deliveries_to_rows(disruption_config)
    )

    assert updated == disruption_config


def test_add_truck_stop(disruption_config):

    rows = disruptions_to_rows(
        disruption_config
    )

    rows.append({

        "disruption_id": "STOP_02",
        "resource_type": "truck",
        "resource_id": "TRUCK_01",
        "day": 3,
        "start_hour": 6,
        "start_minute": 30,
        "duration_minutes": 120
    })

    updated = update_disruptions(
        disruption_config,
        rows,
        []
    )

    stop = updated["disruptions"]["truck_stops"][0]

    assert stop["truck_id"] == "TRUCK_01"

    assert stop["start_minutes"] == 3270

    assert stop["duration_minutes"] == 120


def test_unknown_disruption_form_resource(
    disruption_config
):

    rows = disruptions_to_rows(
        disruption_config
    )

    rows[0]["resource_id"] = "UNKNOWN"

    with pytest.raises(
        ValueError,
        match="Unknown resource"
    ):

        update_disruptions(
            disruption_config,
            rows,
            []
        )


def test_duplicate_disruption_form_id(
    disruption_config
):

    rows = disruptions_to_rows(
        disruption_config
    )

    rows.append(rows[0].copy())

    with pytest.raises(
        ValueError,
        match="Duplicate disruption ID"
    ):

        update_disruptions(
            disruption_config,
            rows,
            []
        )


def test_disruption_day_outside_period(
    disruption_config
):

    rows = disruptions_to_rows(
        disruption_config
    )

    rows[0]["day"] = 8

    with pytest.raises(
        ValueError,
        match="Disruption day exceeds simulation period"
    ):

        update_disruptions(
            disruption_config,
            rows,
            []
        )


def test_invalid_disruption_hour(disruption_config):

    rows = disruptions_to_rows(
        disruption_config
    )

    rows[0]["start_hour"] = 24

    with pytest.raises(
        ValueError,
        match="Invalid disruption hour"
    ):

        update_disruptions(
            disruption_config,
            rows,
            []
        )


def test_invalid_disruption_form_duration(
    disruption_config
):

    rows = disruptions_to_rows(
        disruption_config
    )

    rows[0]["duration_minutes"] = 0

    with pytest.raises(
        ValueError,
        match="Invalid disruption duration"
    ):

        update_disruptions(
            disruption_config,
            rows,
            []
        )


def test_duplicate_cancelled_delivery_form(
    disruption_config
):

    cancellations = cancelled_deliveries_to_rows(
        disruption_config
    )

    cancellations.append(
        cancellations[0].copy()
    )

    with pytest.raises(
        ValueError,
        match="Duplicate cancelled delivery"
    ):

        update_disruptions(
            disruption_config,
            [],
            cancellations
        )


def test_unknown_cancelled_supplier(disruption_config):

    cancellations = [
        {
            "supplier_id": "UNKNOWN",
            "delivery_number": 1
        }
    ]

    with pytest.raises(
        ValueError,
        match="Unknown cancelled delivery supplier"
    ):

        update_disruptions(
            disruption_config,
            [],
            cancellations
        )


def test_remove_all_disruptions(disruption_config):

    updated = update_disruptions(
        disruption_config,
        [],
        []
    )

    assert updated["disruptions"]["line_stops"] == []

    assert updated["disruptions"]["truck_stops"] == []

    assert updated["suppliers"][0][
        "cancelled_deliveries"
    ] == []

    assert len(
        disruption_config["disruptions"]["line_stops"]
    ) == 1