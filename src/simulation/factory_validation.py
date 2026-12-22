from pathlib import Path
import math

import yaml


def require(condition, message):

    if not condition:
        raise ValueError(message)


def positive_integer(value):

    return type(value) is int and value > 0


def non_negative_integer(value):

    return type(value) is int and value >= 0


def positive_number(value):

    return (
        type(value) in (int, float)
        and math.isfinite(value)
        and value > 0
    )


def valid_id(value):

    return isinstance(value, str) and bool(value.strip())


def validate_zones(config):

    zones = config.get("zones")

    require(
        isinstance(zones, list) and bool(zones),
        "At least one zone is required"
    )

    require(
        all(valid_id(zone) for zone in zones),
        "Invalid zone ID"
    )

    require(
        len(zones) == len(set(zones)),
        "Duplicate zone IDs"
    )


def validate_materials(config):

    materials = config.get("materials")

    require(
        isinstance(materials, dict) and bool(materials),
        "At least one material is required"
    )

    for material_id, material in materials.items():

        require(
            valid_id(material_id),
            "Invalid material ID"
        )

        require(
            isinstance(material, dict),
            f"{material_id}: Invalid material configuration"
        )

        require(
            positive_integer(material.get("units_per_rack")),
            f"{material_id}: Invalid rack size"
        )


def validate_locations(config):

    locations = config.get("locations")
    materials = config["materials"]
    zones = config["zones"]

    require(
        isinstance(locations, dict) and bool(locations),
        "At least one location is required"
    )

    for location_id, location in locations.items():

        require(
            valid_id(location_id),
            "Invalid location ID"
        )

        require(
            isinstance(location, dict),
            f"{location_id}: Invalid location configuration"
        )

        zone = location.get("zone")
        material_id = location.get("material_id")

        initial_units = location.get("initial_units")
        capacity = location.get("capacity_units")

        require(
            valid_id(zone) and zone in zones,
            f"{location_id}: Unknown zone"
        )

        require(
            valid_id(material_id) and material_id in materials,
            f"{location_id}: Unknown material"
        )

        require(
            non_negative_integer(initial_units),
            f"{location_id}: Invalid initial stock"
        )

        require(
            "capacity_units" in location,
            f"{location_id}: Missing capacity"
        )

        if capacity is not None:

            require(
                positive_integer(capacity),
                f"{location_id}: Invalid capacity"
            )

            require(
                initial_units <= capacity,
                f"{location_id}: Initial stock exceeds capacity"
            )


def validate_production_lines(config):

    lines = config.get("production_lines")
    locations = config["locations"]
    zones = config["zones"]

    require(
        isinstance(lines, list) and bool(lines),
        "At least one production line is required"
    )

    line_ids = set()

    for line in lines:

        require(
            isinstance(line, dict),
            "Invalid production line configuration"
        )

        line_id = line.get("line_id")
        zone = line.get("zone")

        require(
            valid_id(line_id),
            "Invalid production line ID"
        )

        require(
            line_id not in line_ids,
            f"Duplicate production line ID: {line_id}"
        )

        line_ids.add(line_id)

        require(
            valid_id(zone) and zone in zones,
            f"{line_id}: Unknown zone"
        )

        require(
            line.get("role") in ("component", "assembly"),
            f"{line_id}: Invalid production role"
        )

        require(
            positive_number(line.get("cycle_time_seconds")),
            f"{line_id}: Invalid cycle time"
        )

        used_locations = set()

        for direction in ("inputs", "outputs"):

            connections = line.get(direction)

            require(
                isinstance(connections, list) and bool(connections),
                f"{line_id}: Missing {direction}"
            )

            for connection in connections:

                require(
                    isinstance(connection, dict),
                    f"{line_id}: Invalid material connection"
                )

                location_id = connection.get("location_id")
                units = connection.get("units_per_cycle")

                require(
                    valid_id(location_id)
                    and location_id in locations,
                    f"{line_id}: Unknown location {location_id}"
                )

                require(
                    location_id not in used_locations,
                    f"{line_id}: Duplicate location connection"
                )

                used_locations.add(location_id)

                require(
                    positive_integer(units),
                    f"{line_id}: Invalid units per cycle"
                )

                location = locations[location_id]

                require(
                    location["zone"] == zone,
                    f"{line_id}: Location belongs to another zone"
                )

                capacity = location["capacity_units"]

                if capacity is not None:

                    require(
                        units <= capacity,
                        f"{line_id}: Cycle quantity exceeds capacity"
                    )


def non_negative_number(value):

    return (
        type(value) in (int, float)
        and math.isfinite(value)
        and value >= 0
    )


def validate_travel_matrix(config):

    zones = config["zones"]
    matrix = config.get("zone_travel_minutes")

    require(
        isinstance(matrix, dict),
        "Missing zone travel matrix"
    )

    require(
        set(matrix) == set(zones),
        "Incomplete zone travel matrix"
    )

    for origin in zones:

        destinations = matrix[origin]

        require(
            isinstance(destinations, dict),
            f"{origin}: Invalid travel matrix row"
        )

        require(
            set(destinations) == set(zones),
            f"{origin}: Missing travel destinations"
        )

        for destination in zones:

            travel_time = destinations[destination]

            require(
                non_negative_number(travel_time),
                f"{origin} to {destination}: Invalid travel time"
            )

            if origin == destination:

                require(
                    travel_time == 0,
                    f"{origin}: Same-zone travel must be zero"
                )


def validate_trucks(config):

    trucks = config.get("trucks")
    zones = config["zones"]

    require(
        isinstance(trucks, list) and bool(trucks),
        "At least one truck is required"
    )

    truck_ids = set()

    for truck in trucks:

        require(
            isinstance(truck, dict),
            "Invalid truck configuration"
        )

        truck_id = truck.get("truck_id")
        home_zone = truck.get("home_zone")
        allowed_zones = truck.get("allowed_service_zones")

        require(
            valid_id(truck_id),
            "Invalid truck ID"
        )

        require(
            truck_id not in truck_ids,
            f"Duplicate truck ID: {truck_id}"
        )

        truck_ids.add(truck_id)

        require(
            home_zone in zones,
            f"{truck_id}: Unknown home zone"
        )

        require(
            positive_integer(truck.get("capacity_racks")),
            f"{truck_id}: Invalid truck capacity"
        )

        require(
            isinstance(allowed_zones, list)
            and bool(allowed_zones),
            f"{truck_id}: Missing service zones"
        )

        require(
            all(zone in zones for zone in allowed_zones),
            f"{truck_id}: Unknown service zone"
        )

        require(
            home_zone in allowed_zones,
            f"{truck_id}: Home zone is not a service zone"
        )


def validate_dispatch(config):

    dispatch = config.get("dispatch")

    require(
        isinstance(dispatch, dict),
        "Missing dispatch configuration"
    )

    for parameter in (
        "allow_cross_area_support",
        "prefer_home_zone"
    ):

        require(
            type(dispatch.get(parameter)) is bool,
            f"Invalid dispatch parameter: {parameter}"
        )

    require(
        non_negative_number(
            dispatch.get("minimum_wait_before_help_minutes")
        ),
        "Invalid cross-area support waiting time"
    )


def validate_transport_routes(config):

    routes = config.get("transport_routes")
    defaults = config.get("transport_defaults")

    locations = config["locations"]
    materials = config["materials"]
    trucks = config["trucks"]
    zones = config["zones"]
    dispatch = config["dispatch"]

    require(
        isinstance(routes, list) and bool(routes),
        "At least one transport route is required"
    )

    require(
        isinstance(defaults, dict),
        "Missing transport defaults"
    )

    require(
        positive_integer(defaults.get("racks_per_job")),
        "Invalid default racks per job"
    )

    time_parameters = (
        "local_pickup_minutes",
        "loading_minutes",
        "unloading_minutes",
        "ready_minutes"
    )

    for parameter in time_parameters:

        require(
            non_negative_number(defaults.get(parameter)),
            f"Invalid transport default: {parameter}"
        )

    route_ids = set()

    for route in routes:

        require(
            isinstance(route, dict),
            "Invalid transport route configuration"
        )

        route_id = route.get("route_id")
        route_type = route.get("type")
        service_zone = route.get("service_zone")

        source_id = route.get("source")
        destination_id = route.get("destination")

        require(
            valid_id(route_id),
            "Invalid route ID"
        )

        require(
            route_id not in route_ids,
            f"Duplicate route ID: {route_id}"
        )

        route_ids.add(route_id)

        require(
            route_type in ("inbound", "outbound"),
            f"{route_id}: Invalid route type"
        )

        require(
            service_zone in zones,
            f"{route_id}: Unknown service zone"
        )

        require(
            valid_id(source_id) and source_id in locations,
            f"{route_id}: Unknown source location"
        )

        require(
            valid_id(destination_id)
            and destination_id in locations,
            f"{route_id}: Unknown destination location"
        )

        require(
            source_id != destination_id,
            f"{route_id}: Source equals destination"
        )

        source = locations[source_id]
        destination = locations[destination_id]

        require(
            source["material_id"] == destination["material_id"],
            f"{route_id}: Material mismatch"
        )

        if route_type == "inbound":

            expected_zone = destination["zone"]

        else:

            expected_zone = source["zone"]

        require(
            service_zone == expected_zone,
            f"{route_id}: Incorrect service zone"
        )

        travel_time = route.get("loaded_travel_minutes")

        require(
            non_negative_number(travel_time),
            f"{route_id}: Invalid loaded travel time"
        )

        total_duration = travel_time

        for parameter in time_parameters:

            value = route.get(parameter, defaults[parameter])

            require(
                non_negative_number(value),
                f"{route_id}: Invalid {parameter}"
            )

            total_duration += value

        require(
            total_duration > 0,
            f"{route_id}: Transport duration must be positive"
        )

        racks = route.get(
            "racks_per_job",
            defaults["racks_per_job"]
        )

        require(
            positive_integer(racks),
            f"{route_id}: Invalid racks per job"
        )

        material = materials[source["material_id"]]

        transport_quantity = (
            racks * material["units_per_rack"]
        )

        for location in (source, destination):

            capacity = location["capacity_units"]

            if capacity is not None:

                require(
                    transport_quantity <= capacity,
                    f"{route_id}: Transport exceeds storage capacity"
                )

        eligible_trucks = [
            truck for truck in trucks
            if service_zone in truck["allowed_service_zones"]
            and truck["capacity_racks"] >= racks
            and (
                truck["home_zone"] == service_zone
                or dispatch["allow_cross_area_support"]
            )
        ]

        require(
            bool(eligible_trucks),
            f"{route_id}: No eligible truck"
        )

        require(
            positive_integer(route.get("priority")),
            f"{route_id}: Invalid priority"
        )

        trigger = route.get("trigger")

        require(
            isinstance(trigger, dict),
            f"{route_id}: Missing transport trigger"
        )

        if route_type == "inbound":

            require(
                trigger.get("type") == "reorder_point",
                f"{route_id}: Invalid inbound trigger"
            )

            threshold = trigger.get("threshold_units")

            require(
                non_negative_integer(threshold),
                f"{route_id}: Invalid reorder point"
            )

            capacity = destination["capacity_units"]

            if capacity is not None:

                require(
                    threshold <= capacity,
                    f"{route_id}: Reorder point exceeds capacity"
                )

        else:

            require(
                trigger.get("type") == "full_rack",
                f"{route_id}: Invalid outbound trigger"
            )

def validate_external_flows(config):

    locations = config["locations"]

    sections = (

        (
            "suppliers",
            "supplier_id",
            "destination",
            "delivery_quantity",
            "delivery_interval_minutes"
        ),

        (
            "customers",
            "customer_id",
            "source",
            "order_quantity",
            "order_interval_minutes"
        )
    )

    for section, id_key, location_key, quantity_key, interval_key in sections:

        entities = config.get(section, [])

        require(
            isinstance(entities, list),
            f"Invalid {section} configuration"
        )

        used_ids = set()

        for entity in entities:

            require(
                isinstance(entity, dict),
                f"Invalid {section} entry"
            )

            entity_id = entity.get(id_key)

            require(
                valid_id(entity_id),
                f"Invalid {id_key}"
            )

            require(
                entity_id not in used_ids,
                f"Duplicate ID: {entity_id}"
            )

            used_ids.add(entity_id)

            location_id = entity.get(location_key)

            require(
                valid_id(location_id)
                and location_id in locations,
                f"{entity_id}: Unknown location"
            )

            require(
                positive_integer(entity.get(quantity_key)),
                f"{entity_id}: Invalid quantity"
            )

            require(
                positive_number(entity.get(interval_key)),
                f"{entity_id}: Invalid interval"
            )

            if section == "suppliers":

                cancelled = entity.get(
                    "cancelled_deliveries", []
                )

                require(
                    isinstance(cancelled, list)
                    and all(
                        positive_integer(number)
                        for number in cancelled
                    ),
                    f"{entity_id}: Invalid cancelled deliveries"
                )

                require(
                    len(cancelled) == len(set(cancelled)),
                    f"{entity_id}: Duplicate cancelled delivery"
                )

def validate_factory(config):

    require(
        isinstance(config, dict),
        "Invalid factory configuration"
    )

    require(
        config.get("schema_version") == 3,
        "Unsupported factory schema version"
    )

    validate_zones(config)
    validate_materials(config)
    validate_locations(config)
    validate_production_lines(config)

    validate_travel_matrix(config)
    validate_trucks(config)
    validate_dispatch(config)
    validate_transport_routes(config)
    validate_external_flows(config)


if __name__ == "__main__":

    project_root = Path(__file__).resolve().parents[2]

    config_path = project_root / "config" / "factory.yaml"

    with config_path.open(encoding="utf-8") as file:

        config = yaml.safe_load(file)

    validate_factory(config)

    print("Factory configuration validation passed")