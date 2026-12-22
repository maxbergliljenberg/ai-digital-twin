from pathlib import Path

import pytest

from src.simulation.factory_engine import (
    load_factory_config,
    run_factory
)

from src.simulation.factory_disruptions import (
    validate_disruptions,
    subtract_intervals
)


@pytest.fixture
def factory_config():

    project_root = Path(__file__).resolve().parents[1]

    return load_factory_config(
        project_root / "config" / "factory.yaml"
    )


def make_line_stop(
    line_id="LINE_01",
    start=0,
    duration=6
):

    return {
        "disruption_id": "STOP_01",
        "line_id": line_id,
        "start_minutes": start,
        "duration_minutes": duration
    }


def test_subtract_work_interval():

    result = subtract_intervals(
        [(0, 100)],
        [(20, 40)]
    )

    assert result == [
        (0, 20),
        (40, 100)
    ]


def test_overlapping_disruptions():

    result = subtract_intervals(
        [(0, 100)],
        [(20, 50), (40, 60)]
    )

    assert result == [
        (0, 20),
        (60, 100)
    ]


def test_disruption_outside_work_hours():

    result = subtract_intervals(
        [(0, 100)],
        [(120, 140)]
    )

    assert result == [(0, 100)]


def test_unknown_disruption_resource(factory_config):

    factory_config["disruptions"] = {
        "line_stops": [
            make_line_stop(line_id="UNKNOWN")
        ]
    }

    with pytest.raises(
        ValueError,
        match="Unknown resource"
    ):

        validate_disruptions(factory_config)


def test_invalid_disruption_duration(factory_config):

    factory_config["disruptions"] = {
        "line_stops": [
            make_line_stop(duration=0)
        ]
    }

    with pytest.raises(
        ValueError,
        match="Invalid duration"
    ):

        validate_disruptions(factory_config)


def test_production_line_disruption(factory_config):

    factory_config["disruptions"] = {
        "line_stops": [
            make_line_stop()
        ]
    }

    result = run_factory(
        factory_config,
        duration_minutes=12
    )

    assert result["metrics"][
        "produced_units_by_line"
    ]["LINE_01"] == 2

    disruption_events = [

        event for event in result["events"]

        if event["event_type"] in (
            "disruption_started",
            "disruption_ended"
        )
    ]

    assert len(disruption_events) == 2


def test_truck_disruption(factory_config):

    factory_config["locations"]["LINE_01_OUTPUT"][
        "initial_units"
    ] = 10

    factory_config["disruptions"] = {
        "truck_stops": [
            {
                "disruption_id": "STOP_01",
                "truck_id": "TRUCK_01",
                "start_minutes": 0,
                "duration_minutes": 30
            }
        ]
    }

    result = run_factory(
        factory_config,
        duration_minutes=20
    )

    assert result["trucks"][
        "TRUCK_01"
    ]["completed_jobs"] == 0

    assert result["metrics"][
        "cross_area_transports"
    ] > 0


def test_disruption_propagates_to_assembly(factory_config):

    reference = run_factory(
        factory_config,
        duration_minutes=2160
    )

    factory_config["disruptions"] = {
        "line_stops": [
            make_line_stop(
                line_id="LINE_02",
                start=1440,
                duration=480
            )
        ]
    }

    alternative = run_factory(
        factory_config,
        duration_minutes=2160
    )

    assert (
        alternative["metrics"]["finished_products"]
        < reference["metrics"]["finished_products"]
    )

    assert any(
        event["event_type"] == "material_shortage"
        and event["line_id"] == "ASSEMBLY_01"

        for event in alternative["events"]
    )