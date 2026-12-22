from pathlib import Path

import pytest
import simpy

from src.simulation.factory_inventory import FactoryInventory

from src.simulation.factory_production import FactoryRuntime

from src.simulation.factory_business import (
    supplier_process,
    customer_process
)

from src.simulation.factory_engine import (
    load_factory_config,
    run_factory
)

from src.simulation.factory_validation import validate_factory


def make_runtime(capacity=None):

    env = simpy.Environment()

    inventory = FactoryInventory({

        "STOCK": {
            "material_id": "MATERIAL_A",
            "initial_units": 5,
            "capacity_units": capacity
        }

    })

    return FactoryRuntime(env, inventory)


def make_supplier(cancelled=None):

    return {

        "supplier_id": "SUPPLIER_01",

        "destination": "STOCK",

        "delivery_quantity": 10,

        "delivery_interval_minutes": 10,

        "cancelled_deliveries": cancelled or []
    }


def make_customer():

    return {

        "customer_id": "CUSTOMER_01",

        "source": "STOCK",

        "order_quantity": 8,

        "order_interval_minutes": 10
    }


def run_runtime(runtime, duration):

    runtime.env.run(until=duration)

    while runtime.env.peek() == duration:

        runtime.env.step()


def test_supplier_delivery():

    runtime = make_runtime()

    events = []

    runtime.env.process(

        supplier_process(
            runtime,
            make_supplier(),
            20,
            events
        )
    )

    run_runtime(runtime, 20)

    assert len(events) == 2

    assert runtime.inventory.get_location(
        "STOCK"
    ).on_hand == 25


def test_cancelled_supplier_delivery():

    runtime = make_runtime()

    events = []

    runtime.env.process(

        supplier_process(
            runtime,
            make_supplier(cancelled=[1]),
            20,
            events
        )
    )

    run_runtime(runtime, 20)

    assert events[0]["status"] == "cancelled"

    assert events[1]["status"] == "received"

    assert runtime.inventory.get_location(
        "STOCK"
    ).on_hand == 15


def test_rejected_delivery():

    runtime = make_runtime(capacity=10)

    events = []

    runtime.env.process(

        supplier_process(
            runtime,
            make_supplier(),
            10,
            events
        )
    )

    run_runtime(runtime, 10)

    assert events[0]["status"] == "rejected_capacity"

    assert events[0]["received_quantity"] == 0


def test_partial_customer_delivery():

    runtime = make_runtime()

    events = []

    runtime.env.process(

        customer_process(
            runtime,
            make_customer(),
            20,
            events
        )
    )

    run_runtime(runtime, 20)

    assert events[0]["delivered_quantity"] == 5

    assert events[0]["unfulfilled_quantity"] == 3

    assert events[1]["delivered_quantity"] == 0


def test_same_time_inventory_delivery():

    runtime = make_runtime()

    events = []

    runtime.env.process(

        customer_process(
            runtime,
            make_customer(),
            10,
            events
        )
    )

    def delivery():

        yield runtime.env.timeout(10)

        runtime.inventory.receive("STOCK", 10)

        runtime.notify_inventory_change()

    runtime.env.process(delivery())

    run_runtime(runtime, 10)

    assert events[0]["delivered_quantity"] == 8

    assert events[0]["unfulfilled_quantity"] == 0


@pytest.fixture
def factory_config():

    project_root = Path(__file__).resolve().parents[1]

    return load_factory_config(
        project_root / "config" / "factory.yaml"
    )


def test_invalid_supplier_interval(factory_config):

    factory_config["suppliers"][0][
        "delivery_interval_minutes"
    ] = 0

    with pytest.raises(
        ValueError,
        match="Invalid interval"
    ):

        validate_factory(factory_config)


def test_unknown_customer_source(factory_config):

    factory_config["customers"][0][
        "source"
    ] = "UNKNOWN_LOCATION"

    with pytest.raises(
        ValueError,
        match="Unknown location"
    ):

        validate_factory(factory_config)


def test_factory_business_integration(factory_config):

    for supplier in factory_config["suppliers"]:

        supplier["delivery_interval_minutes"] = 10

    factory_config["customers"][0][
        "order_interval_minutes"
    ] = 10

    factory_config["customers"][0][
        "order_quantity"
    ] = 1

    result = run_factory(
        factory_config,
        duration_minutes=12
    )

    metrics = result["metrics"]

    assert metrics["scheduled_deliveries"] == 4

    assert metrics["customer_orders"] == 1

    assert metrics["delivered_units"] == 1

    assert metrics["fill_rate_pct"] == 100

def test_supplier_business_schedule():

    runtime = make_runtime()

    events = []

    runtime.env.process(
        supplier_process(
            runtime,
            make_supplier(cancelled=[3]),
            60,
            events,
            work_intervals=[
                (0, 20),
                (40, 60)
            ]
        )
    )

    run_runtime(runtime, 60)

    assert [
        event["time_minutes"]
        for event in events
    ] == [10, 20, 50, 60]

    assert events[2]["status"] == "cancelled"