from pathlib import Path

import pandas as pd
import pytest

from src.simulation.factory_engine import (
    load_factory_config,
    run_factory
)

from src.analytics.factory_results import (
    daily_production,
    line_performance,
    truck_performance,
    inventory_summary
)


@pytest.fixture
def factory_config():

    root = Path(__file__).resolve().parents[1]

    return load_factory_config(
        root / "config" / "factory.yaml"
    )


@pytest.fixture
def short_result(factory_config):

    return run_factory(
        factory_config,
        duration_minutes=120
    )


def test_daily_production_total(
    factory_config,
    short_result
):

    daily = daily_production(
        factory_config,
        short_result
    )

    assembly = daily[
        daily["role"] == "assembly"
    ]

    assert assembly["produced_units"].sum() == 30


def test_daily_production_boundaries(factory_config):

    result = {

        "duration_minutes": 10080,

        "events": [

            {
                "event_type": "production_completed",
                "line_id": "ASSEMBLY_01",
                "material_id": "CAR",
                "time_minutes": time,
                "quantity": 1
            }

            for time in (
                7200,
                7201,
                10080
            )
        ]
    }

    daily = daily_production(
        factory_config,
        result
    )

    assembly = daily[
        daily["role"] == "assembly"
    ].set_index("simulation_day")

    assert assembly.loc[5, "produced_units"] == 1

    assert assembly.loc[6, "produced_units"] == 1

    assert assembly.loc[7, "produced_units"] == 1


def test_line_capacity(
    factory_config,
    short_result
):

    lines = line_performance(
        factory_config,
        short_result
    ).set_index("line_id")

    assert lines.loc[
        "LINE_02",
        "theoretical_cycles"
    ] == 160

    assert lines.loc[
        "LINE_02",
        "capacity_utilization_pct"
    ] == 100


def test_truck_utilization(
    factory_config,
    short_result
):

    trucks = truck_performance(
        factory_config,
        short_result
    ).set_index("truck_id")

    assert trucks.loc[
        "TRUCK_01",
        "utilization_pct"
    ] == 37.5


def test_unavailable_truck_utilization(factory_config):

    factory_config["disruptions"] = {

        "truck_stops": [

            {
                "disruption_id": "STOP_01",
                "truck_id": "TRUCK_01",
                "start_minutes": 0,
                "duration_minutes": 120
            }
        ]
    }

    result = run_factory(
        factory_config,
        duration_minutes=120
    )

    trucks = truck_performance(
        factory_config,
        result
    ).set_index("truck_id")

    assert trucks.loc[
        "TRUCK_01",
        "available_hours"
    ] == 0

    assert pd.isna(
        trucks.loc[
            "TRUCK_01",
            "utilization_pct"
        ]
    )


def test_transport_reconciliation(
    factory_config,
    short_result
):

    trucks = truck_performance(
        factory_config,
        short_result
    )

    assert trucks["completed_jobs"].sum() == (

        short_result["metrics"]["completed_transports"]
    )

    assert trucks["cross_area_jobs"].sum() == (

        short_result["metrics"]["cross_area_transports"]
    )


def test_final_inventory(
    factory_config,
    short_result
):

    inventory = inventory_summary(
        factory_config,
        short_result
    ).set_index("location_id")

    assert inventory.loc[
        "FINISHED_CARS",
        "on_hand"
    ] == 50

    assert pd.isna(
        inventory.loc[
            "FINISHED_CARS",
            "fill_pct"
        ]
    )


def test_production_wait_events(factory_config):

    result = {

        "duration_minutes": 120,

        "events": [

            {
                "event_type": "material_shortage",
                "line_id": "LINE_01"
            },

            {
                "event_type": "material_shortage",
                "line_id": "LINE_01"
            },

            {
                "event_type": "output_blocked",
                "line_id": "LINE_01"
            }
        ]
    }

    lines = line_performance(
        factory_config,
        result
    ).set_index("line_id")

    assert lines.loc[
        "LINE_01",
        "material_shortage_events"
    ] == 2

    assert lines.loc[
        "LINE_01",
        "output_blocked_events"
    ] == 1