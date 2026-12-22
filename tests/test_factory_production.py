import simpy

from src.simulation.factory_inventory import FactoryInventory

from src.simulation.factory_production import (
    FactoryRuntime,
    production_line
)


def make_runtime(
    material_b=10,
    output_stock=0,
    output_capacity=10
):

    env = simpy.Environment()

    inventory = FactoryInventory({

        "INPUT_A": {
            "material_id": "RAW_A",
            "initial_units": 20,
            "capacity_units": 40
        },

        "INPUT_B": {
            "material_id": "RAW_B",
            "initial_units": material_b,
            "capacity_units": 20
        },

        "INPUT_C": {
            "material_id": "RAW_C",
            "initial_units": 10,
            "capacity_units": 20
        },

        "OUTPUT": {
            "material_id": "COMPONENT",
            "initial_units": output_stock,
            "capacity_units": output_capacity
        }

    })

    runtime = FactoryRuntime(env, inventory)

    line = {
        "line_id": "LINE_01",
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

    return runtime, line


def run_line(runtime, line, duration):

    events = []

    env = runtime.env

    env.process(
        production_line(
            runtime,
            line,
            duration,
            events
        )
    )

    env.run(until=duration)

    while env.peek() == duration:

        env.step()

    return events


def test_cycle_reserves_output():

    runtime, _ = make_runtime()

    inventory = runtime.inventory

    result = inventory.begin_cycle(
        "LINE_01",
        {"INPUT_A": 2, "INPUT_B": 1},
        {"OUTPUT": 1}
    )

    assert result == "started"

    assert inventory.get_location("OUTPUT").on_hand == 0

    assert inventory.get_location("OUTPUT").reserved_in == 1

    inventory.finish_cycle("LINE_01")

    assert inventory.get_location("OUTPUT").on_hand == 1

    assert inventory.get_location("OUTPUT").reserved_in == 0


def test_cycle_material_shortage():

    runtime, _ = make_runtime(material_b=0)

    inventory = runtime.inventory

    result = inventory.begin_cycle(
        "LINE_01",
        {"INPUT_A": 2, "INPUT_B": 1},
        {"OUTPUT": 1}
    )

    assert result == "material_shortage"

    assert inventory.get_location("INPUT_A").on_hand == 20


def test_cycle_output_blocked():

    runtime, _ = make_runtime(
        output_stock=2,
        output_capacity=2
    )

    inventory = runtime.inventory

    result = inventory.begin_cycle(
        "LINE_01",
        {"INPUT_A": 2, "INPUT_B": 1},
        {"OUTPUT": 1}
    )

    assert result == "output_blocked"

    assert inventory.get_location("INPUT_A").on_hand == 20


def test_production_capacity():

    runtime, line = make_runtime()

    events = run_line(runtime, line, duration=6)

    completed = [
        event
        for event in events
        if event["event_type"] == "production_completed"
    ]

    assert len(completed) == 3

    assert completed[-1]["time_minutes"] == 6

    assert runtime.inventory.get_location(
        "OUTPUT"
    ).on_hand == 3


def test_no_partial_cycle():

    runtime, line = make_runtime()

    events = run_line(runtime, line, duration=1.5)

    assert events == []

    assert runtime.inventory.get_location(
        "INPUT_A"
    ).on_hand == 20


def test_production_resumes_after_delivery():

    runtime, line = make_runtime(material_b=0)

    def delivery():

        yield runtime.env.timeout(1.25)

        assert runtime.inventory.receive("INPUT_B", 1)

        runtime.notify_inventory_change()

    runtime.env.process(delivery())

    events = run_line(runtime, line, duration=4)

    completed = [
        event
        for event in events
        if event["event_type"] == "production_completed"
    ]

    assert len(completed) == 1

    assert completed[0]["time_minutes"] == 3.25


def test_production_resumes_after_output_removal():

    runtime, line = make_runtime(
        output_stock=2,
        output_capacity=2
    )

    def remove_output():

        yield runtime.env.timeout(1.5)

        assert runtime.inventory.consume("OUTPUT", 1)

        runtime.notify_inventory_change()

    runtime.env.process(remove_output())

    events = run_line(runtime, line, duration=4)

    completed = [
        event
        for event in events
        if event["event_type"] == "production_completed"
    ]

    assert len(completed) == 1

    assert completed[0]["time_minutes"] == 3.5


def test_final_assembly():

    runtime, line = make_runtime()

    line["role"] = "assembly"

    line["inputs"] = [
        {
            "location_id": "INPUT_A",
            "units_per_cycle": 1
        },
        {
            "location_id": "INPUT_B",
            "units_per_cycle": 4
        },
        {
            "location_id": "INPUT_C",
            "units_per_cycle": 1
        }
    ]

    events = run_line(runtime, line, duration=4)

    completed = [
        event
        for event in events
        if event["event_type"] == "production_completed"
    ]

    assert len(completed) == 2

    assert all(
        event["is_final_line"]
        for event in completed
    )

    assert runtime.inventory.get_location(
        "INPUT_B"
    ).on_hand == 2

def test_production_work_schedule():

    runtime, line = make_runtime()

    events = []

    runtime.env.process(
        production_line(
            runtime,
            line,
            15,
            events,
            work_intervals=[
                (0, 5),
                (10, 15)
            ]
        )
    )

    runtime.env.run(until=15)

    completed_times = [

        event["time_minutes"]

        for event in events

        if event["event_type"] == "production_completed"
    ]

    assert completed_times == [2, 4, 12, 14]