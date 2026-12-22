import simpy

from src.simulation.factory_inventory import FactoryInventory

from src.simulation.factory_production import FactoryRuntime

from src.simulation.factory_transport import TransportJobQueue

from src.simulation.factory_dispatch import TruckDispatcher


def make_truck(truck_id, home_zone):

    return {
        "truck_id": truck_id,
        "home_zone": home_zone,
        "capacity_racks": 1,
        "allowed_service_zones": [
            "AREA_01",
            "AREA_02"
        ]
    }


def make_dispatcher(
    trucks=None,
    support=True,
    duration=30,
    include_inbound=False
):

    if trucks is None:

        trucks = [
            make_truck("TRUCK_01", "AREA_01")
        ]

    locations = {

        "WAREHOUSE": {
            "zone": "WAREHOUSE",
            "material_id": "RAW_A",
            "initial_units": 100,
            "capacity_units": None
        },

        "LINE_INPUT": {
            "zone": "AREA_01",
            "material_id": "RAW_A",
            "initial_units": 20,
            "capacity_units": 60
        },

        "LINE_OUTPUT": {
            "zone": "AREA_01",
            "material_id": "COMPONENT",
            "initial_units": 10,
            "capacity_units": 30
        },

        "ASSEMBLY_OUTPUT": {
            "zone": "ASSEMBLY",
            "material_id": "COMPONENT",
            "initial_units": 0,
            "capacity_units": 30
        }

    }

    routes = [

        {
            "route_id": "ROUTE_OUT",
            "type": "outbound",
            "service_zone": "AREA_01",
            "source": "LINE_OUTPUT",
            "destination": "ASSEMBLY_OUTPUT",
            "loaded_travel_minutes": 3,
            "priority": 2,

            "trigger": {
                "type": "full_rack"
            }
        }

    ]

    if include_inbound:

        routes.append({

            "route_id": "ROUTE_IN",
            "type": "inbound",
            "service_zone": "AREA_01",
            "source": "WAREHOUSE",
            "destination": "LINE_INPUT",
            "loaded_travel_minutes": 2,
            "priority": 1,

            "trigger": {
                "type": "reorder_point",
                "threshold_units": 20
            }
        })

    config = {

        "locations": locations,

        "trucks": trucks,

        "materials": {
            "RAW_A": {
                "units_per_rack": 20
            },
            "COMPONENT": {
                "units_per_rack": 10
            }
        },

        "transport_routes": routes,

        "transport_defaults": {
            "racks_per_job": 1,
            "local_pickup_minutes": 0.5,
            "loading_minutes": 0.5,
            "unloading_minutes": 0.5,
            "ready_minutes": 0.5
        },

        "dispatch": {
            "allow_cross_area_support": support,
            "prefer_home_zone": True,
            "minimum_wait_before_help_minutes": 3
        },

        "zone_travel_minutes": {

            "WAREHOUSE": {
                "WAREHOUSE": 0,
                "AREA_01": 2,
                "AREA_02": 3,
                "ASSEMBLY": 5
            },

            "AREA_01": {
                "WAREHOUSE": 2,
                "AREA_01": 0,
                "AREA_02": 4,
                "ASSEMBLY": 3
            },

            "AREA_02": {
                "WAREHOUSE": 3,
                "AREA_01": 4,
                "AREA_02": 0,
                "ASSEMBLY": 2
            },

            "ASSEMBLY": {
                "WAREHOUSE": 5,
                "AREA_01": 3,
                "AREA_02": 2,
                "ASSEMBLY": 0
            }
        }
    }

    env = simpy.Environment()

    inventory = FactoryInventory(locations)

    runtime = FactoryRuntime(env, inventory)

    queue = TransportJobQueue(config, inventory)

    queue.generate_jobs(now=0)

    events = []

    return TruckDispatcher(
        config,
        runtime,
        queue,
        events,
        duration
    )


def run_dispatcher(dispatcher):

    env = dispatcher.env

    env.process(dispatcher.run())

    env.run(until=dispatcher.duration)

    while env.peek() == dispatcher.duration:

        env.step()


def started_jobs(dispatcher):

    return [

        event for event in dispatcher.events

        if event["event_type"] == "transport_started"

    ]


def test_local_truck_transport():

    dispatcher = make_dispatcher()

    run_dispatcher(dispatcher)

    truck = dispatcher.trucks["TRUCK_01"]

    assert truck.completed_jobs == 1

    assert truck.busy_minutes == 5

    assert truck.current_zone == "ASSEMBLY"

    assert dispatcher.inventory.get_location(
        "ASSEMBLY_OUTPUT"
    ).on_hand == 10


def test_cross_area_support():

    dispatcher = make_dispatcher(
        trucks=[
            make_truck("TRUCK_02", "AREA_02")
        ]
    )

    run_dispatcher(dispatcher)

    event = started_jobs(dispatcher)[0]

    assert event["time_minutes"] == 3

    assert event["cross_area_support"] is True

    assert event["empty_travel_minutes"] == 4

    assert dispatcher.trucks[
        "TRUCK_02"
    ].busy_minutes == 9


def test_cross_area_support_disabled():

    dispatcher = make_dispatcher(
        trucks=[
            make_truck("TRUCK_02", "AREA_02")
        ],
        support=False
    )

    run_dispatcher(dispatcher)

    assert started_jobs(dispatcher) == []


def test_home_zone_preferred():

    dispatcher = make_dispatcher(
        trucks=[
            make_truck("TRUCK_02", "AREA_02"),
            make_truck("TRUCK_01", "AREA_01")
        ]
    )

    dispatcher.dispatch[
        "minimum_wait_before_help_minutes"
    ] = 0

    run_dispatcher(dispatcher)

    event = started_jobs(dispatcher)[0]

    assert event["truck_id"] == "TRUCK_01"


def test_no_double_assignment():

    dispatcher = make_dispatcher(
        trucks=[
            make_truck("TRUCK_01", "AREA_01"),
            make_truck("TRUCK_02", "AREA_01")
        ]
    )

    run_dispatcher(dispatcher)

    assert len(started_jobs(dispatcher)) == 1


def test_same_truck_inbound_and_outbound():

    dispatcher = make_dispatcher(
        include_inbound=True
    )

    run_dispatcher(dispatcher)

    jobs = started_jobs(dispatcher)

    assert len(jobs) == 2

    assert jobs[0]["route_type"] == "inbound"

    assert jobs[1]["route_type"] == "outbound"

    assert jobs[0]["truck_id"] == jobs[1]["truck_id"]

    assert jobs[1]["time_minutes"] == 6

    assert jobs[1]["empty_travel_minutes"] == 0


def test_transport_exceeds_simulation_duration():

    dispatcher = make_dispatcher(duration=4)

    run_dispatcher(dispatcher)

    assert started_jobs(dispatcher) == []


def test_truck_service_zone_restriction():

    truck = make_truck("TRUCK_02", "AREA_02")

    truck["allowed_service_zones"] = ["AREA_02"]

    dispatcher = make_dispatcher(
        trucks=[truck]
    )

    run_dispatcher(dispatcher)

    assert started_jobs(dispatcher) == []

def test_truck_waits_for_work_schedule():

    dispatcher = make_dispatcher()

    dispatcher.work_intervals = {
        "TRUCK_01": [(10, 30)]
    }

    run_dispatcher(dispatcher)

    event = started_jobs(dispatcher)[0]

    assert event["time_minutes"] == 10


def test_transport_must_fit_work_schedule():

    dispatcher = make_dispatcher()

    dispatcher.work_intervals = {
        "TRUCK_01": [
            (0, 4),
            (10, 30)
        ]
    }

    run_dispatcher(dispatcher)

    event = started_jobs(dispatcher)[0]

    assert event["time_minutes"] == 10