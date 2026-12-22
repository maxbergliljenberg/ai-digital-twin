from pathlib import Path
from copy import deepcopy

import pytest

from src.simulation.factory_engine import (
    load_factory_config,
    run_factory
)


@pytest.fixture
def factory_config():

    project_root = Path(__file__).resolve().parents[1]

    return load_factory_config(
        project_root / "config" / "factory.yaml"
    )


def test_known_production_capacity(factory_config):

    result = run_factory(
        factory_config,
        duration_minutes=12
    )

    production = result["metrics"][
        "produced_units_by_line"
    ]

    assert production["LINE_01"] == 4

    assert production["LINE_02"] == 16

    assert production["LINE_03"] == 4

    assert production["ASSEMBLY_01"] == 3


def test_factory_transport_integration(factory_config):

    result = run_factory(
        factory_config,
        duration_minutes=120
    )

    completed_transports = [

        event for event in result["events"]

        if event["event_type"] == "transport_completed"
    ]

    assert len(completed_transports) > 0

    assert any(

        event["route_type"] == "inbound"

        for event in completed_transports
    )

    assert any(

        event["route_type"] == "outbound"

        for event in completed_transports
    )


def test_factory_material_conservation(factory_config):

    result = run_factory(
        factory_config,
        duration_minutes=120
    )

    initial_raw_a = sum(

        location["initial_units"]

        for location in factory_config["locations"].values()

        if location["material_id"] == "RAW_A"
    )

    remaining_raw_a = sum(

        location["on_hand"]

        for location in result["inventory"].values()

        if location["material_id"] == "RAW_A"
    )

    raw_a_in_transit = sum(

        job["quantity"]

        for job in result["transport_jobs"].values()

        if job["material_id"] == "RAW_A"

        and job["status"] == "in_transit"
    )

    produced_hoods = result["metrics"][
        "produced_units_by_line"
    ]["LINE_01"]

    consumed_raw_a = produced_hoods * 2

    assert initial_raw_a == (

        remaining_raw_a

        + raw_a_in_transit

        + consumed_raw_a
    )


def test_finished_car_inventory(factory_config):

    result = run_factory(
        factory_config,
        duration_minutes=120
    )

    initial_stock = factory_config[
        "locations"
    ]["FINISHED_CARS"]["initial_units"]

    produced = result["metrics"]["finished_products"]

    final_stock = result["inventory"][
        "FINISHED_CARS"
    ]["on_hand"]

    assert final_stock == initial_stock + produced


def test_inventory_constraints(factory_config):

    result = run_factory(
        factory_config,
        duration_minutes=120
    )

    for location in result["inventory"].values():

        assert location["on_hand"] >= 0

        assert location["reserved_out"] >= 0

        assert location["reserved_in"] >= 0

        assert location["available_units"] >= 0

        if location["capacity"] is not None:

            assert location["free_capacity"] >= 0


def test_reproducible_factory(factory_config):

    original_config = deepcopy(factory_config)

    first = run_factory(
        factory_config,
        duration_minutes=120
    )

    second = run_factory(
        factory_config,
        duration_minutes=120
    )

    assert first == second

    assert factory_config == original_config


def test_invalid_simulation_duration(factory_config):

    with pytest.raises(
        ValueError,
        match="Invalid simulation duration"
    ):

        run_factory(
            factory_config,
            duration_minutes=0
        )


def test_simulation_event_times(factory_config):

    result = run_factory(
        factory_config,
        duration_minutes=120
    )

    times = [

        event["time_minutes"]

        for event in result["events"]
    ]

    assert all(
        0 <= time <= 120

        for time in times
    )

    assert times == sorted(times)

def test_factory_regular_workweek(factory_config):

    result = run_factory(
        factory_config,
        duration_minutes=10080
    )

    assert result["metrics"]["customer_orders"] == 15

    assert result["metrics"]["scheduled_deliveries"] == 60

    assert all(
        event["time_minutes"] <= 7200
        for event in result["events"]
    )


def test_individual_assembly_overtime(factory_config):

    for line in factory_config["production_lines"]:

        if line["line_id"] == "ASSEMBLY_01":

            line["overtime"] = {
                "saturday_hours": 8,
                "sunday_hours": 0
            }

    for location_id in (
        "ASSEMBLY_HOODS",
        "ASSEMBLY_DOORS",
        "ASSEMBLY_TAILGATES"
    ):

        location = factory_config["locations"][location_id]

        location["initial_units"] = 10000
        location["capacity_units"] = 20000

    result = run_factory(
        factory_config,
        duration_minutes=10080
    )

    assert result["metrics"]["finished_products"] == 1920
    assert result["metrics"]["customer_orders"] == 15