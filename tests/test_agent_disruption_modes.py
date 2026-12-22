import pytest

from src.agent.factory_advanced_tools import (

    summarize_configured_disruptions,

    validate_advanced_arguments
)


RUN_ID = "a" * 32


def make_scenario():

    return {

        "run_id": RUN_ID,

        "scenario_id": "test_disruption",

        "config": {

            "disruptions": {

                "line_stops": [

                    {
                        "disruption_id": "STOP_01",

                        "line_id": "LINE_03",

                        "start_minutes": 1440,

                        "duration_minutes": 240
                    }
                ],

                "truck_stops": [

                    {
                        "disruption_id": "STOP_02",

                        "truck_id": "TRUCK_01",

                        "start_minutes": 2880,

                        "duration_minutes": 120
                    }
                ]
            },

            "suppliers": [

                {
                    "supplier_id": "SUPPLIER_01",

                    "cancelled_deliveries": [1, 3]
                },

                {
                    "supplier_id": "SUPPLIER_02",

                    "cancelled_deliveries": []
                }
            ]
        }
    }


def test_configured_line_stop():

    result = summarize_configured_disruptions(
        make_scenario()
    )

    assert result["line_stop_count"] == 1

    stop = result["line_stops"][0]

    assert stop["line_id"] == "LINE_03"

    assert stop["duration_minutes"] == 240


def test_configured_truck_stop():

    result = summarize_configured_disruptions(
        make_scenario()
    )

    assert result["truck_stop_count"] == 1

    stop = result["truck_stops"][0]

    assert stop["truck_id"] == "TRUCK_01"

    assert stop["duration_minutes"] == 120


def test_configured_supplier_cancellations():

    result = summarize_configured_disruptions(
        make_scenario()
    )

    assert result["supplier_cancellation_count"] == 2

    assert len(result["supplier_cancellations"]) == 1


def test_no_configured_disruptions():

    result = summarize_configured_disruptions({
        "config": {}
    })

    assert result["line_stop_count"] == 0

    assert result["truck_stop_count"] == 0

    assert result["supplier_cancellation_count"] == 0


def test_invalid_disruption_mode():

    with pytest.raises(
        ValueError,
        match="Invalid argument value"
    ):

        validate_advanced_arguments(
            "analyze_disruptions",
            {
                "run_id": RUN_ID,
                "mode": "unknown"
            }
        )