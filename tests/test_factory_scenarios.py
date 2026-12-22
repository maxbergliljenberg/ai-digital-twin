from pathlib import Path
from copy import deepcopy

import pytest

from src.simulation.factory_engine import load_factory_config

from src.simulation.factory_scenarios import (
    build_factory_scenarios,
    apply_overtime,
    weekend_finished_units,
    scheduled_overtime_hours,
    compare_factory_scenarios
)


@pytest.fixture
def factory_config():

    project_root = Path(__file__).resolve().parents[1]

    return load_factory_config(
        project_root / "config" / "factory.yaml"
    )


def test_scenario_isolation(factory_config):

    original = deepcopy(factory_config)

    scenarios = build_factory_scenarios(factory_config)

    scenarios["disruption"]["locations"]["WAREHOUSE_A"][
        "initial_units"
    ] = 1

    assert factory_config == original

    assert scenarios["reference"]["locations"][
        "WAREHOUSE_A"
    ]["initial_units"] == original["locations"][
        "WAREHOUSE_A"
    ]["initial_units"]


def test_reference_clears_disruptions(factory_config):

    factory_config["calendar"]["saturday_hours"] = 8

    factory_config["suppliers"][0][
        "cancelled_deliveries"
    ] = [1]

    scenarios = build_factory_scenarios(factory_config)

    reference = scenarios["reference"]

    assert reference["calendar"]["saturday_hours"] == 0

    assert reference["disruptions"]["line_stops"] == []

    assert reference["suppliers"][0][
        "cancelled_deliveries"
    ] == []


def test_line_overtime(factory_config):

    scenarios = build_factory_scenarios(factory_config)

    overtime = scheduled_overtime_hours(
        scenarios["line_overtime"]
    )

    assert overtime["line_overtime_hours"] == 8

    assert overtime["truck_overtime_hours"] == 0


def test_factory_overtime(factory_config):

    scenarios = build_factory_scenarios(factory_config)

    overtime = scheduled_overtime_hours(
        scenarios["factory_overtime"]
    )

    assert overtime["line_overtime_hours"] == 32

    assert overtime["truck_overtime_hours"] == 24


def test_unknown_overtime_resource(factory_config):

    with pytest.raises(
        ValueError,
        match="Unknown overtime production line"
    ):

        apply_overtime(
            factory_config,
            line_ids=["UNKNOWN"],
            truck_ids=[]
        )


def test_invalid_overtime(factory_config):

    with pytest.raises(
        ValueError,
        match="Invalid overtime hours"
    ):

        apply_overtime(
            factory_config,
            line_ids=["LINE_01"],
            truck_ids=[],
            saturday_hours=25
        )


def test_weekend_production():

    events = [

        {
            "event_type": "production_completed",
            "time_minutes": time,
            "is_final_line": True,
            "quantity": 1
        }

        for time in (
            7200,
            7201,
            10080,
            10081
        )
    ]

    assert weekend_finished_units(events) == 2


def test_factory_scenario_comparison(factory_config):

    scenarios = build_factory_scenarios(factory_config)

    result = compare_factory_scenarios(
        scenarios,
        production_target=1800
    )

    comparison = result["comparison"].set_index(
        "scenario_id"
    )

    reference = comparison.loc["reference"]

    disruption = comparison.loc["disruption"]

    line_overtime = comparison.loc["line_overtime"]

    factory_overtime = comparison.loc["factory_overtime"]

    assert reference["finished_products"] == 1800

    assert disruption["finished_products"] < 1800

    assert line_overtime["weekend_production"] == 0

    assert factory_overtime["weekend_production"] > 0

    assert (
        factory_overtime["finished_products"]
        > disruption["finished_products"]
    )