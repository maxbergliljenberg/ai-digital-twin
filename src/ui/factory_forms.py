from copy import deepcopy
from numbers import Real
import math

from src.simulation.factory_validation import (
    require,
    valid_id
)


def materials_to_rows(config):

    return [

        {
            "material_id": material_id,
            "name": material.get("name", material_id),
            "units_per_rack": material["units_per_rack"]
        }

        for material_id, material
        in config["materials"].items()
    ]


def materials_from_rows(rows):

    materials = {}

    for row in rows:

        material_id = row.get("material_id")

        name = row.get("name")

        units = row.get("units_per_rack")

        require(
            valid_id(material_id),
            "Invalid material ID"
        )

        material_id = material_id.strip()

        require(
            material_id not in materials,
            f"Duplicate material ID: {material_id}"
        )

        require(
            valid_id(name),
            f"{material_id}: Invalid material name"
        )

        require(
            isinstance(units, Real)
            and not isinstance(units, bool)
            and math.isfinite(units)
            and units >= 1
            and units == int(units),
            f"{material_id}: Invalid rack size"
        )

        materials[material_id] = {

            "name": name.strip(),

            "units_per_rack": int(units)
        }

    require(
        bool(materials),
        "At least one material is required"
    )

    return materials


def update_materials(config, rows):

    updated = deepcopy(config)

    updated["materials"] = materials_from_rows(rows)

    return updated

def locations_to_rows(config):

    return [

        {
            "location_id": location_id,
            "zone": location["zone"],
            "material_id": location["material_id"],
            "initial_units": location["initial_units"],
            "capacity_units": location["capacity_units"]
        }

        for location_id, location
        in config["locations"].items()
    ]


def parse_whole_units(value, minimum, message):

    require(

        isinstance(value, Real)

        and not isinstance(value, bool)

        and math.isfinite(value)

        and value >= minimum

        and value == int(value),

        message
    )

    return int(value)


def locations_from_rows(config, rows):

    locations = {}

    for row in rows:

        location_id = row.get("location_id")

        zone = row.get("zone")

        material_id = row.get("material_id")

        require(
            valid_id(location_id),
            "Invalid location ID"
        )

        location_id = location_id.strip()

        require(
            location_id not in locations,
            f"Duplicate location ID: {location_id}"
        )

        require(
            valid_id(zone)
            and zone in config["zones"],
            f"{location_id}: Unknown zone"
        )

        require(
            valid_id(material_id)
            and material_id in config["materials"],
            f"{location_id}: Unknown material"
        )

        initial_units = parse_whole_units(

            row.get("initial_units"),

            minimum=0,

            message=f"{location_id}: Invalid initial stock"
        )

        capacity = row.get("capacity_units")

        if (

            capacity is None

            or (
                isinstance(capacity, Real)
                and math.isnan(capacity)
            )
        ):

            capacity = None

        else:

            capacity = parse_whole_units(

                capacity,

                minimum=1,

                message=f"{location_id}: Invalid capacity"
            )

            require(
                initial_units <= capacity,
                f"{location_id}: Initial stock exceeds capacity"
            )

        locations[location_id] = {

            "zone": zone,

            "material_id": material_id,

            "initial_units": initial_units,

            "capacity_units": capacity
        }

    require(
        bool(locations),
        "At least one location is required"
    )

    return locations


def update_locations(config, rows):

    updated = deepcopy(config)

    updated["locations"] = locations_from_rows(
        config,
        rows
    )

    return updated

def production_lines_to_rows(config):

    return [

        {
            "line_id": line["line_id"],
            "name": line.get("name", line["line_id"]),
            "zone": line["zone"],
            "role": line["role"],
            "cycle_time_seconds": line["cycle_time_seconds"]
        }

        for line in config["production_lines"]
    ]


def production_connections_to_rows(config):

    rows = []

    for line in config["production_lines"]:

        for direction in ("inputs", "outputs"):

            for connection in line[direction]:

                rows.append({

                    "line_id": line["line_id"],

                    "direction": direction,

                    "location_id": connection["location_id"],

                    "units_per_cycle": connection[
                        "units_per_cycle"
                    ]
                })

    return rows


def production_lines_from_rows(
    config,
    line_rows,
    connection_rows
):

    lines = {}

    existing_lines = {

        line["line_id"]: line

        for line in config["production_lines"]
    }

    for row in line_rows:

        line_id = row.get("line_id")

        name = row.get("name")

        zone = row.get("zone")

        role = row.get("role")

        cycle_time = row.get("cycle_time_seconds")

        require(
            valid_id(line_id),
            "Invalid production line ID"
        )

        line_id = line_id.strip()

        require(
            line_id not in lines,
            f"Duplicate production line ID: {line_id}"
        )

        require(
            valid_id(name),
            f"{line_id}: Invalid line name"
        )

        require(
            valid_id(zone)
            and zone in config["zones"],
            f"{line_id}: Unknown zone"
        )

        require(
            role in ("component", "assembly"),
            f"{line_id}: Invalid production role"
        )

        require(
            isinstance(cycle_time, Real)
            and not isinstance(cycle_time, bool)
            and math.isfinite(cycle_time)
            and cycle_time > 0,
            f"{line_id}: Invalid cycle time"
        )

        line = deepcopy(
            existing_lines.get(line_id, {})
        )

        line.update({

            "line_id": line_id,

            "name": name.strip(),

            "zone": zone,

            "role": role,

            "cycle_time_seconds": float(cycle_time),

            "inputs": [],

            "outputs": []
        })

        lines[line_id] = line

    require(
        bool(lines),
        "At least one production line is required"
    )

    used_locations = {
        line_id: set()
        for line_id in lines
    }

    for row in connection_rows:

        line_id = row.get("line_id")

        direction = row.get("direction")

        location_id = row.get("location_id")

        require(
            valid_id(line_id),
            "Invalid connection line ID"
        )

        line_id = line_id.strip()

        require(
            line_id in lines,
            f"Unknown connection line: {line_id}"
        )

        require(
            direction in ("inputs", "outputs"),
            f"{line_id}: Invalid connection direction"
        )

        require(
            valid_id(location_id)
            and location_id in config["locations"],
            f"{line_id}: Unknown location"
        )

        require(
            location_id not in used_locations[line_id],
            f"{line_id}: Duplicate location connection"
        )

        used_locations[line_id].add(location_id)

        location = config["locations"][location_id]

        require(
            location["zone"] == lines[line_id]["zone"],
            f"{line_id}: Location belongs to another zone"
        )

        units = parse_whole_units(

            row.get("units_per_cycle"),

            minimum=1,

            message=f"{line_id}: Invalid units per cycle"
        )

        lines[line_id][direction].append({

            "location_id": location_id,

            "units_per_cycle": units
        })

    return list(lines.values())


def update_production_lines(
    config,
    line_rows,
    connection_rows
):

    updated = deepcopy(config)

    updated["production_lines"] = (
        production_lines_from_rows(
            config,
            line_rows,
            connection_rows
        )
    )

    return updated


def production_capacity_rows(config):

    rows = []

    for line in config["production_lines"]:

        cycle_seconds = line["cycle_time_seconds"]

        for output in line["outputs"]:

            location = config["locations"].get(
                output["location_id"]
            )

            if location is None:

                continue

            material = config["materials"].get(
                location["material_id"]
            )

            if material is None:

                continue

            units_per_cycle = output["units_per_cycle"]

            units_per_rack = material["units_per_rack"]

            cycles_to_fill = math.ceil(
                units_per_rack / units_per_cycle
            )

            fill_minutes = (
                cycles_to_fill * cycle_seconds / 60
            )

            hourly_capacity = (
                3600 / cycle_seconds * units_per_cycle
            )

            rows.append({

                "line_id": line["line_id"],

                "material_id": location["material_id"],

                "units_per_rack": units_per_rack,

                "first_full_rack_minutes": round(
                    fill_minutes, 2
                ),

                "theoretical_units_per_hour": round(
                    hourly_capacity, 2
                )
            })

    return rows

def zones_to_rows(config):

    return [
        {"zone_id": zone}
        for zone in config["zones"]
    ]


def update_zones(config, rows):

    zones = []

    for row in rows:

        zone_id = row.get("zone_id")

        require(
            valid_id(zone_id),
            "Invalid zone ID"
        )

        zone_id = zone_id.strip()

        require(
            zone_id not in zones,
            f"Duplicate zone ID: {zone_id}"
        )

        zones.append(zone_id)

    require(
        bool(zones),
        "At least one zone is required"
    )

    updated = deepcopy(config)

    old_matrix = config["zone_travel_minutes"]

    updated["zones"] = zones

    updated["zone_travel_minutes"] = {

        origin: {

            destination: (

                0

                if origin == destination

                else old_matrix.get(
                    origin, {}
                ).get(destination)
            )

            for destination in zones
        }

        for origin in zones
    }

    return updated


def travel_matrix_to_rows(config):

    rows = []

    for origin in config["zones"]:

        row = {
            "origin_zone": origin
        }

        for destination in config["zones"]:

            row[f"to__{destination}"] = (
                config["zone_travel_minutes"][
                    origin
                ][destination]
            )

        rows.append(row)

    return rows


def update_travel_matrix(config, rows):

    zones = config["zones"]

    matrix = {}

    for row in rows:

        origin = row.get("origin_zone")

        require(
            valid_id(origin) and origin in zones,
            "Unknown origin zone"
        )

        require(
            origin not in matrix,
            "Duplicate origin zone"
        )

        matrix[origin] = {}

        for destination in zones:

            column = f"to__{destination}"

            require(
                column in row,
                f"Missing destination: {destination}"
            )

            value = row[column]

            if (

                value is None

                or (
                    isinstance(value, Real)
                    and math.isnan(value)
                )
            ):

                require(
                    origin != destination,
                    "Same-zone travel must be zero"
                )

                value = None

            else:

                require(
                    isinstance(value, Real)
                    and not isinstance(value, bool)
                    and math.isfinite(value)
                    and value >= 0,
                    "Invalid travel time"
                )

                if origin == destination:

                    require(
                        value == 0,
                        "Same-zone travel must be zero"
                    )

                value = float(value)

            matrix[origin][destination] = value

    require(
        set(matrix) == set(zones),
        "Incomplete travel matrix"
    )

    updated = deepcopy(config)

    updated["zone_travel_minutes"] = matrix

    return updated

def trucks_to_rows(config):

    return [

        {
            "truck_id": truck["truck_id"],
            "home_zone": truck["home_zone"],
            "capacity_racks": truck["capacity_racks"]
        }

        for truck in config["trucks"]
    ]


def truck_service_zones_to_rows(config):

    return [

        {
            "truck_id": truck["truck_id"],
            "service_zone": zone
        }

        for truck in config["trucks"]

        for zone in truck["allowed_service_zones"]
    ]


def update_trucks(
    config,
    truck_rows,
    service_rows,
    dispatch=None
):

    trucks = {}

    existing_trucks = {

        truck["truck_id"]: truck

        for truck in config["trucks"]
    }

    for row in truck_rows:

        truck_id = row.get("truck_id")

        home_zone = row.get("home_zone")

        require(
            valid_id(truck_id),
            "Invalid truck ID"
        )

        truck_id = truck_id.strip()

        require(
            truck_id not in trucks,
            f"Duplicate truck ID: {truck_id}"
        )

        require(
            valid_id(home_zone)
            and home_zone in config["zones"],
            f"{truck_id}: Unknown home zone"
        )

        capacity = parse_whole_units(

            row.get("capacity_racks"),

            minimum=1,

            message=f"{truck_id}: Invalid truck capacity"
        )

        truck = deepcopy(
            existing_trucks.get(truck_id, {})
        )

        truck.update({

            "truck_id": truck_id,

            "home_zone": home_zone,

            "capacity_racks": capacity,

            "allowed_service_zones": []
        })

        trucks[truck_id] = truck

    require(
        bool(trucks),
        "At least one truck is required"
    )

    for row in service_rows:

        truck_id = row.get("truck_id")

        zone = row.get("service_zone")

        require(
            valid_id(truck_id),
            "Invalid service truck ID"
        )

        truck_id = truck_id.strip()

        require(
            truck_id in trucks,
            f"Unknown service truck: {truck_id}"
        )

        require(
            valid_id(zone)
            and zone in config["zones"],
            f"{truck_id}: Unknown service zone"
        )

        allowed = trucks[truck_id][
            "allowed_service_zones"
        ]

        require(
            zone not in allowed,
            f"{truck_id}: Duplicate service zone"
        )

        allowed.append(zone)

    updated = deepcopy(config)

    updated["trucks"] = list(trucks.values())

    if dispatch is not None:

        for parameter in (

            "allow_cross_area_support",

            "prefer_home_zone"
        ):

            require(
                type(dispatch.get(parameter)) is bool,
                f"Invalid dispatch parameter: {parameter}"
            )

        waiting_time = dispatch.get(
            "minimum_wait_before_help_minutes"
        )

        require(
            isinstance(waiting_time, Real)
            and not isinstance(waiting_time, bool)
            and math.isfinite(waiting_time)
            and waiting_time >= 0,
            "Invalid cross-area support waiting time"
        )

        updated["dispatch"].update({

            "allow_cross_area_support": dispatch[
                "allow_cross_area_support"
            ],

            "prefer_home_zone": dispatch[
                "prefer_home_zone"
            ],

            "minimum_wait_before_help_minutes": float(
                waiting_time
            )
        })

    return updated

TRANSPORT_TIME_FIELDS = (

    "local_pickup_minutes",

    "loading_minutes",

    "unloading_minutes",

    "ready_minutes"
)


def is_blank(value):

    return (

        value is None

        or (
            isinstance(value, Real)
            and math.isnan(value)
        )
    )


def parse_transport_time(value, message):

    require(

        isinstance(value, Real)

        and not isinstance(value, bool)

        and math.isfinite(value)

        and value >= 0,

        message
    )

    return float(value)


def transport_routes_to_rows(config):

    rows = []

    for route in config["transport_routes"]:

        row = {

            "route_id": route["route_id"],

            "type": route["type"],

            "source": route["source"],

            "destination": route["destination"],

            "priority": route["priority"],

            "threshold_units": route["trigger"].get(
                "threshold_units"
            ),

            "racks_per_job": route.get(
                "racks_per_job"
            ),

            "loaded_travel_minutes": route[
                "loaded_travel_minutes"
            ]
        }

        for parameter in TRANSPORT_TIME_FIELDS:

            row[parameter] = route.get(parameter)

        rows.append(row)

    return rows


def update_transport_routes(
    config,
    rows,
    defaults=None
):

    updated = deepcopy(config)

    if defaults is not None:

        updated["transport_defaults"].update(defaults)

    transport_defaults = updated["transport_defaults"]

    transport_defaults["racks_per_job"] = (
        parse_whole_units(
            transport_defaults.get("racks_per_job"),
            minimum=1,
            message="Invalid default racks per job"
        )
    )

    for parameter in TRANSPORT_TIME_FIELDS:

        transport_defaults[parameter] = (
            parse_transport_time(
                transport_defaults.get(parameter),
                f"Invalid transport default: {parameter}"
            )
        )

    locations = updated["locations"]

    routes = []

    used_ids = set()

    existing_routes = {

        route["route_id"]: route

        for route in config["transport_routes"]
    }

    for row in rows:

        route_id = row.get("route_id")

        route_type = row.get("type")

        source_id = row.get("source")

        destination_id = row.get("destination")

        require(
            valid_id(route_id),
            "Invalid route ID"
        )

        route_id = route_id.strip()

        require(
            route_id not in used_ids,
            f"Duplicate route ID: {route_id}"
        )

        used_ids.add(route_id)

        require(
            route_type in ("inbound", "outbound"),
            f"{route_id}: Invalid route type"
        )

        require(
            valid_id(source_id)
            and source_id in locations,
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
            source["material_id"]
            == destination["material_id"],
            f"{route_id}: Material mismatch"
        )

        if route_type == "inbound":

            service_zone = destination["zone"]

            threshold = parse_whole_units(

                row.get("threshold_units"),

                minimum=0,

                message=f"{route_id}: Invalid reorder point"
            )

            trigger = {
                "type": "reorder_point",
                "threshold_units": threshold
            }

        else:

            service_zone = source["zone"]

            trigger = {
                "type": "full_rack"
            }

        priority = parse_whole_units(

            row.get("priority"),

            minimum=1,

            message=f"{route_id}: Invalid priority"
        )

        loaded_travel = parse_transport_time(

            row.get("loaded_travel_minutes"),

            f"{route_id}: Invalid loaded travel time"
        )

        route = deepcopy(
            existing_routes.get(route_id, {})
        )

        route.update({

            "route_id": route_id,

            "type": route_type,

            "service_zone": service_zone,

            "source": source_id,

            "destination": destination_id,

            "priority": priority,

            "loaded_travel_minutes": loaded_travel,

            "trigger": trigger
        })

        racks = row.get("racks_per_job")

        route.pop("racks_per_job", None)

        if not is_blank(racks):

            route["racks_per_job"] = (
                parse_whole_units(
                    racks,
                    minimum=1,
                    message=f"{route_id}: Invalid racks per job"
                )
            )

        for parameter in TRANSPORT_TIME_FIELDS:

            route.pop(parameter, None)

            value = row.get(parameter)

            if not is_blank(value):

                route[parameter] = parse_transport_time(
                    value,
                    f"{route_id}: Invalid {parameter}"
                )

        routes.append(route)

    require(
        bool(routes),
        "At least one transport route is required"
    )

    updated["transport_routes"] = routes

    return updated


def transport_route_preview(config):

    rows = []

    defaults = config["transport_defaults"]

    for route in config["transport_routes"]:

        source = config["locations"].get(
            route["source"]
        )

        if source is None:

            continue

        material = config["materials"].get(
            source["material_id"]
        )

        if material is None:

            continue

        racks = route.get(
            "racks_per_job",
            defaults["racks_per_job"]
        )

        base_duration = route[
            "loaded_travel_minutes"
        ]

        for parameter in TRANSPORT_TIME_FIELDS:

            base_duration += route.get(
                parameter,
                defaults[parameter]
            )

        rows.append({

            "route_id": route["route_id"],

            "type": route["type"],

            "racks_per_job": racks,

            "units_per_job": (
                racks * material["units_per_rack"]
            ),

            "base_duration_minutes": round(
                base_duration, 2
            )
        })

    return rows

def suppliers_to_rows(config):

    return [

        {
            "supplier_id": supplier["supplier_id"],
            "destination": supplier["destination"],
            "delivery_quantity": supplier["delivery_quantity"],
            "delivery_interval_minutes": supplier[
                "delivery_interval_minutes"
            ]
        }

        for supplier in config.get("suppliers", [])
    ]


def customers_to_rows(config):

    return [

        {
            "customer_id": customer["customer_id"],
            "source": customer["source"],
            "order_quantity": customer["order_quantity"],
            "order_interval_minutes": customer[
                "order_interval_minutes"
            ]
        }

        for customer in config.get("customers", [])
    ]


def external_flow_rows_to_config(config, rows, section):

    if section == "suppliers":

        id_key = "supplier_id"
        location_key = "destination"
        quantity_key = "delivery_quantity"
        interval_key = "delivery_interval_minutes"

    else:

        id_key = "customer_id"
        location_key = "source"
        quantity_key = "order_quantity"
        interval_key = "order_interval_minutes"

    existing = {

        entity[id_key]: entity

        for entity in config.get(section, [])
    }

    entities = []

    used_ids = set()

    for row in rows:

        entity_id = row.get(id_key)

        require(
            valid_id(entity_id),
            f"Invalid {id_key}"
        )

        entity_id = entity_id.strip()

        require(
            entity_id not in used_ids,
            f"Duplicate ID: {entity_id}"
        )

        used_ids.add(entity_id)

        location_id = row.get(location_key)

        require(
            valid_id(location_id)
            and location_id in config["locations"],
            f"{entity_id}: Unknown location"
        )

        quantity = parse_whole_units(

            row.get(quantity_key),

            minimum=1,

            message=f"{entity_id}: Invalid quantity"
        )

        interval = row.get(interval_key)

        require(

            isinstance(interval, Real)

            and not isinstance(interval, bool)

            and math.isfinite(interval)

            and interval >= 1,

            f"{entity_id}: Invalid interval"
        )

        entity = deepcopy(
            existing.get(entity_id, {})
        )

        entity.update({

            id_key: entity_id,

            location_key: location_id,

            quantity_key: quantity,

            interval_key: float(interval)
        })

        if section == "suppliers":

            entity.setdefault(
                "cancelled_deliveries",
                []
            )

        entities.append(entity)

    return entities


def update_external_flows(
    config,
    supplier_rows,
    customer_rows
):

    updated = deepcopy(config)

    updated["suppliers"] = (
        external_flow_rows_to_config(
            config,
            supplier_rows,
            "suppliers"
        )
    )

    updated["customers"] = (
        external_flow_rows_to_config(
            config,
            customer_rows,
            "customers"
        )
    )

    return updated


def external_flow_preview(config):

    from src.simulation.factory_business import (
        scheduled_times
    )

    from src.simulation.work_calendar import (
        business_work_intervals
    )

    duration = (

        config["simulation"]["operating_days"]

        * config["simulation"]["minutes_per_day"]
    )

    business_intervals = business_work_intervals(
        config
    )

    rows = []

    for supplier in config.get("suppliers", []):

        location = config["locations"].get(
            supplier["destination"]
        )

        if location is None:

            continue

        scheduled_deliveries = sum(

            1

            for _ in scheduled_times(
                supplier["delivery_interval_minutes"],
                duration,
                business_intervals
            )
        )

        rows.append({

            "flow_type": "supplier",

            "entity_id": supplier["supplier_id"],

            "material_id": location["material_id"],

            "scheduled_events": scheduled_deliveries,

            "scheduled_units": (

                scheduled_deliveries

                * supplier["delivery_quantity"]
            )
        })

    for customer in config.get("customers", []):

        location = config["locations"].get(
            customer["source"]
        )

        if location is None:

            continue

        scheduled_orders = sum(

            1

            for _ in scheduled_times(
                customer["order_interval_minutes"],
                duration,
                business_intervals
            )
        )

        rows.append({

            "flow_type": "customer",

            "entity_id": customer["customer_id"],

            "material_id": location["material_id"],

            "scheduled_events": scheduled_orders,

            "scheduled_units": (

                scheduled_orders

                * customer["order_quantity"]
            )
        })

    return rows

def parse_overtime_hours(value):

    require(

        isinstance(value, Real)

        and not isinstance(value, bool)

        and math.isfinite(value)

        and 0 <= value <= 24,

        "Invalid overtime hours"
    )

    return float(value)


def resource_overtime_to_rows(config):

    rows = []

    for section, resource_type, id_key in (

        ("production_lines", "line", "line_id"),

        ("trucks", "truck", "truck_id")
    ):

        for resource in config[section]:

            overtime = resource.get("overtime", {})

            rows.append({

                "resource_type": resource_type,

                "resource_id": resource[id_key],

                "saturday_hours": overtime.get(
                    "saturday_hours"
                ),

                "sunday_hours": overtime.get(
                    "sunday_hours"
                )
            })

    return rows


def update_simulation_schedule(
    config,
    operating_days,
    saturday_hours,
    sunday_hours,
    resource_rows
):

    days = parse_whole_units(

        operating_days,

        minimum=1,

        message="Invalid simulation days"
    )

    require(
        days <= 28,
        "Simulation period cannot exceed 28 days"
    )

    updated = deepcopy(config)

    updated["simulation"]["operating_days"] = days

    updated["simulation"]["minutes_per_day"] = 1440

    updated.setdefault("calendar", {}).update({

        "saturday_hours": parse_overtime_hours(
            saturday_hours
        ),

        "sunday_hours": parse_overtime_hours(
            sunday_hours
        )
    })

    resources = {}

    for line in updated["production_lines"]:

        resources[
            ("line", line["line_id"])
        ] = line

    for truck in updated["trucks"]:

        resources[
            ("truck", truck["truck_id"])
        ] = truck

    used_resources = set()

    for row in resource_rows:

        resource_type = row.get("resource_type")

        resource_id = row.get("resource_id")

        key = (resource_type, resource_id)

        require(
            key in resources,
            f"Unknown overtime resource: {resource_id}"
        )

        require(
            key not in used_resources,
            f"Duplicate overtime resource: {resource_id}"
        )

        used_resources.add(key)

        resource = resources[key]

        saturday = row.get("saturday_hours")

        sunday = row.get("sunday_hours")

        saturday_blank = is_blank(saturday)

        sunday_blank = is_blank(sunday)

        if saturday_blank and sunday_blank:

            resource.pop("overtime", None)

            continue

        require(
            not saturday_blank
            and not sunday_blank,
            f"{resource_id}: Both overtime values must be set"
        )

        resource["overtime"] = {

            "saturday_hours": parse_overtime_hours(
                saturday
            ),

            "sunday_hours": parse_overtime_hours(
                sunday
            )
        }

    require(
        used_resources == set(resources),
        "Missing overtime resource"
    )

    return updated


def schedule_preview(config):

    from src.simulation.work_calendar import (
        resource_work_intervals,
        business_work_intervals
    )

    regular_hours = sum(

        end - start

        for start, end in business_work_intervals(config)

    ) / 60

    rows = []

    for section, resource_type, id_key in (

        ("production_lines", "line", "line_id"),

        ("trucks", "truck", "truck_id")
    ):

        for resource in config[section]:

            total_hours = sum(

                end - start

                for start, end in resource_work_intervals(
                    config,
                    resource
                )

            ) / 60

            overtime_hours = max(
                0,
                total_hours - regular_hours
            )

            rows.append({

                "resource_type": resource_type,

                "resource_id": resource[id_key],

                "regular_hours": round(
                    regular_hours, 2
                ),

                "overtime_hours": round(
                    overtime_hours, 2
                ),

                "total_scheduled_hours": round(
                    total_hours, 2
                )
            })

    return rows

def disruptions_to_rows(config):

    rows = []

    disruptions = config.get("disruptions", {})

    for section, resource_type, id_key in (

        ("line_stops", "line", "line_id"),

        ("truck_stops", "truck", "truck_id")
    ):

        for stop in disruptions.get(section, []):

            day_index, remaining_minutes = divmod(
                stop["start_minutes"],
                1440
            )

            hour, minute = divmod(
                remaining_minutes,
                60
            )

            rows.append({

                "disruption_id": stop["disruption_id"],

                "resource_type": resource_type,

                "resource_id": stop[id_key],

                "day": int(day_index) + 1,

                "start_hour": int(hour),

                "start_minute": minute,

                "duration_minutes": stop[
                    "duration_minutes"
                ]
            })

    return rows


def cancelled_deliveries_to_rows(config):

    return [

        {
            "supplier_id": supplier["supplier_id"],
            "delivery_number": number
        }

        for supplier in config.get("suppliers", [])

        for number in supplier.get(
            "cancelled_deliveries",
            []
        )
    ]


def update_disruptions(
    config,
    disruption_rows,
    cancellation_rows
):

    from src.simulation.factory_disruptions import (
        validate_disruptions
    )

    updated = deepcopy(config)

    operating_days = updated["simulation"][
        "operating_days"
    ]

    updated.setdefault("disruptions", {}).update({
        "line_stops": [],
        "truck_stops": []
    })

    for row in disruption_rows:

        disruption_id = row.get("disruption_id")

        resource_type = row.get("resource_type")

        resource_id = row.get("resource_id")

        require(
            valid_id(disruption_id),
            "Invalid disruption ID"
        )

        require(
            resource_type in ("line", "truck"),
            "Invalid disruption resource type"
        )

        require(
            valid_id(resource_id),
            "Invalid disruption resource ID"
        )

        day = parse_whole_units(

            row.get("day"),

            minimum=1,

            message="Invalid disruption day"
        )

        require(
            day <= operating_days,
            "Disruption day exceeds simulation period"
        )

        hour = parse_whole_units(

            row.get("start_hour"),

            minimum=0,

            message="Invalid disruption hour"
        )

        require(
            hour < 24,
            "Invalid disruption hour"
        )

        minute = parse_transport_time(

            row.get("start_minute"),

            "Invalid disruption minute"
        )

        require(
            minute < 60,
            "Invalid disruption minute"
        )

        duration = parse_transport_time(

            row.get("duration_minutes"),

            "Invalid disruption duration"
        )

        require(
            duration > 0,
            "Invalid disruption duration"
        )

        start_minutes = (

            (day - 1) * 1440

            + hour * 60

            + minute
        )

        stop = {

            "disruption_id": disruption_id.strip(),

            f"{resource_type}_id": resource_id.strip(),

            "start_minutes": start_minutes,

            "duration_minutes": duration
        }

        section = (

            "line_stops"

            if resource_type == "line"

            else "truck_stops"
        )

        updated["disruptions"][section].append(stop)

    suppliers = {

        supplier["supplier_id"]: supplier

        for supplier in updated.get("suppliers", [])
    }

    for supplier in suppliers.values():

        supplier["cancelled_deliveries"] = []

    for row in cancellation_rows:

        supplier_id = row.get("supplier_id")

        require(
            valid_id(supplier_id)
            and supplier_id in suppliers,
            "Unknown cancelled delivery supplier"
        )

        delivery_number = parse_whole_units(

            row.get("delivery_number"),

            minimum=1,

            message="Invalid cancelled delivery number"
        )

        cancelled = suppliers[supplier_id][
            "cancelled_deliveries"
        ]

        require(
            delivery_number not in cancelled,
            "Duplicate cancelled delivery"
        )

        cancelled.append(delivery_number)

    for supplier in suppliers.values():

        supplier["cancelled_deliveries"].sort()

    validate_disruptions(updated)

    return updated

ECONOMIC_COST_LABELS = {

    "external_material_unit_cost":
        "Material cost (SEK/unit)",

    "line_conversion_cost_per_cycle":
        "Production cost (SEK/cycle)",

    "truck_cost_per_busy_hour":
        "Truck cost (SEK/busy hour)",

    "line_overtime_premium_per_hour":
        "Line overtime premium (SEK/hour)",

    "truck_overtime_premium_per_hour":
        "Truck overtime premium (SEK/hour)",

    "sales_price_per_unit":
        "Sales price (SEK/unit)",

    "standard_cogs_per_unit":
        "Standard COGS (SEK/unit)"
}


def economic_assumptions_to_rows(
    config,
    assumptions
):

    from src.analytics.factory_economics import (
        economic_requirements
    )

    requirements = economic_requirements(config)

    rows = []

    for section, resource_ids in requirements.items():

        values = assumptions.get(section, {})

        for resource_id in sorted(resource_ids):

            rows.append({

                "cost_category": ECONOMIC_COST_LABELS[
                    section
                ],

                "resource_id": resource_id,

                "value_sek": values.get(resource_id)
            })

    return rows


def update_economic_assumptions(config, rows):

    from src.analytics.factory_economics import (
        economic_requirements
    )

    requirements = economic_requirements(config)

    label_to_section = {

        label: section

        for section, label
        in ECONOMIC_COST_LABELS.items()
    }

    expected = {

        (section, resource_id)

        for section, resource_ids
        in requirements.items()

        for resource_id in resource_ids
    }

    used = set()

    assumptions = {
        section: {}
        for section in requirements
    }

    for row in rows:

        label = row.get("cost_category")

        resource_id = row.get("resource_id")

        value = row.get("value_sek")

        require(
            label in label_to_section,
            "Unknown economic cost category"
        )

        section = label_to_section[label]

        key = (section, resource_id)

        require(
            key in expected,
            f"Unknown economic resource: {resource_id}"
        )

        require(
            key not in used,
            f"Duplicate economic assumption: {resource_id}"
        )

        used.add(key)

        if is_blank(value):

            continue

        require(
            isinstance(value, Real)
            and not isinstance(value, bool)
            and math.isfinite(value)
            and value >= 0,
            f"Invalid economic value: {resource_id}"
        )

        assumptions[section][resource_id] = float(
            value
        )

    require(
        used == expected,
        "Missing economic assumption rows"
    )

    return assumptions