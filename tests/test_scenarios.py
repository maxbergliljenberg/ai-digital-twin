from copy import deepcopy

from src.simulation.scenarios import compare_scenarios


def test_scenario_comparison():

    reference = {
        "simulation": {
            "operating_days": 1,
            "minutes_per_day": 30
        },
        "production": {
            "lines": [
                {
                    "line_id": "LINE_01",
                    "cycle_time_minutes": 5,
                    "material_per_unit": 1
                }
            ]
        },
        "inventory": {
            "initial_raw_material": 100
        }
    }

    alternative = deepcopy(reference)

    alternative["production"]["lines"][0][
        "cycle_time_minutes"
    ] = 10

    comparison = compare_scenarios(
        reference, alternative
    )

    assert comparison.loc["produced_units", "reference"] == 6
    assert comparison.loc["produced_units", "alternative"] == 3
    assert comparison.loc["produced_units", "difference"] == -3

    assert reference["production"]["lines"][0][
        "cycle_time_minutes"
    ] == 5

def test_reference_scenario_reset():

    from src.simulation.scenarios import build_standard_scenarios

    config = {
        "calendar": {
            "saturday_hours": 8,
            "sunday_hours": 4
        },
        "disruptions": {
            "cancelled_supplier_deliveries": [1]
        },
        "production": {
            "lines": [
                {"line_id": "LINE_01"}
            ]
        }
    }

    scenarios = build_standard_scenarios(config)

    reference = scenarios["reference"]

    assert reference["calendar"]["saturday_hours"] == 0
    assert reference["calendar"]["sunday_hours"] == 0

    assert reference["disruptions"][
        "cancelled_supplier_deliveries"
    ] == []

    assert config["calendar"]["saturday_hours"] == 8