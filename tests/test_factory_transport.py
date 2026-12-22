import pytest
import simpy

from src.simulation.factory_inventory import FactoryInventory

from src.simulation.factory_production import FactoryRuntime

from src.simulation.factory_transport import (
    TransportJobQueue,
    job_generator
)


@pytest.fixture
def transport_system():

    locations = {

        "WAREHOUSE": {
            "material_id": "RAW_A",
            "initial_units": 100,
            "capacity_units": None
        },

        "LINE_INPUT": {
            "material_id": "RAW_A",
            "initial_units": 20,
            "capacity_units": 60
        },

        "LINE_OUTPUT": {
            "material_id": "COMPONENT",
            "initial_units": 10,
            "capacity_units": 30
        },

        "ASSEMBLY": {
            "material_id": "COMPONENT",
            "initial_units": 0,
            "capacity_units": 30
        }

    }

    config = {

        "materials": {
            "RAW_A": {
                "units_per_rack": 20
            },
            "COMPONENT": {
                "units_per_rack": 10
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
                "loaded_travel_minutes": 2,
                "priority": 1,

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
                "destination": "ASSEMBLY",
                "loaded_travel_minutes": 3,
                "priority": 2,

                "trigger": {
                    "type": "full_rack"
                }
            }

        ]
    }

    inventory = FactoryInventory(locations)

    queue = TransportJobQueue(
        config,
        inventory
    )

    return inventory, queue


def test_generate_transport_jobs(transport_system):

    inventory, queue = transport_system

    jobs = queue.generate_jobs(now=0)

    assert len(jobs) == 2

    assert jobs[0].route_type == "inbound"

    assert jobs[0].quantity == 20

    assert jobs[1].route_type == "outbound"

    assert jobs[1].quantity == 10


def test_no_duplicate_jobs(transport_system):

    inventory, queue = transport_system

    assert len(queue.generate_jobs(now=0)) == 2

    assert len(queue.generate_jobs(now=1)) == 0


def test_no_replenishment_above_threshold(transport_system):

    inventory, queue = transport_system

    inventory.receive("LINE_INPUT", 10)

    jobs = queue.generate_jobs(now=0)

    assert len(jobs) == 1

    assert jobs[0].route_type == "outbound"


def test_full_rack_required(transport_system):

    inventory, queue = transport_system

    inventory.consume("LINE_OUTPUT", 1)

    jobs = queue.generate_jobs(now=0)

    assert len(jobs) == 1

    assert jobs[0].route_type == "inbound"


def test_insufficient_source_inventory(transport_system):

    inventory, queue = transport_system

    inventory.consume("WAREHOUSE", 90)

    jobs = queue.generate_jobs(now=0)

    assert len(jobs) == 1

    assert jobs[0].route_type == "outbound"


def test_reservations_created(transport_system):

    inventory, queue = transport_system

    queue.generate_jobs(now=0)

    assert inventory.get_location(
        "WAREHOUSE"
    ).reserved_out == 20

    assert inventory.get_location(
        "LINE_INPUT"
    ).reserved_in == 20


def test_new_job_after_delivery(transport_system):

    inventory, queue = transport_system

    jobs = queue.generate_jobs(now=0)

    inbound_job = jobs[0]

    inventory.pickup_transfer(inbound_job.job_id)

    inventory.complete_transfer(inbound_job.job_id)

    inventory.consume("LINE_INPUT", 20)

    new_jobs = queue.generate_jobs(now=10)

    assert len(new_jobs) == 1

    assert new_jobs[0].route_type == "inbound"

    assert new_jobs[0].job_id != inbound_job.job_id


def test_individual_route_duration(transport_system):

    inventory, queue = transport_system

    queue.routes[0]["loading_minutes"] = 2.5

    jobs = queue.generate_jobs(now=0)

    assert jobs[0].loading_minutes == 2.5

    assert jobs[0].base_duration == 6


def test_insufficient_destination_capacity(transport_system):

    inventory, queue = transport_system

    inventory.get_location("LINE_INPUT").capacity = 30

    jobs = queue.generate_jobs(now=0)

    assert len(jobs) == 1

    assert jobs[0].route_type == "outbound"


def test_event_driven_job_creation(transport_system):

    inventory, queue = transport_system

    inventory.consume("LINE_OUTPUT", 1)

    env = simpy.Environment()

    runtime = FactoryRuntime(env, inventory)

    events = []

    def production_output():

        yield env.timeout(1.25)

        assert inventory.receive("LINE_OUTPUT", 1)

        runtime.notify_inventory_change()

    env.process(
        job_generator(
            runtime,
            queue,
            events,
            duration=3
        )
    )

    env.process(production_output())

    env.run(until=3)

    outbound_events = [
        event
        for event in events
        if event["route_type"] == "outbound"
    ]

    assert len(outbound_events) == 1

    assert outbound_events[0]["time_minutes"] == 1.25