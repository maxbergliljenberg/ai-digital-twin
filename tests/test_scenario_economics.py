from src.simulation.scenarios import run_scenario

from src.analytics.scenario_economics import (
    evaluate_scenario_economics
)


def test_scenario_economics():

    config = {
        "simulation": {
            "operating_days": 1,
            "minutes_per_day": 24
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
        },
        "customer": {
            "order_quantity": 2,
            "order_interval_minutes": 12
        }
    }

    financial = {
        "currency": "SEK",
        "selling_price_per_unit": 1500,
        "standard_material_cost_per_unit": 400,
        "standard_production_cost_per_unit": 400,
        "standard_logistics_cost_per_unit": 100
    }

    activity = {
        "currency": "SEK",
        "material_cost_per_raw_unit": 400,
        "default_conversion_cost_per_unit": 200,
        "conversion_cost_by_line": {
            "LINE_01": 180
        },
        "transport_cost_per_completed_trip": 30
    }

    overtime = {
        "currency": "SEK",
        "production_line_premium_per_hour": 250,
        "forklift_premium_per_hour": 150
    }

    result = evaluate_scenario_economics(
        run_scenario(config),
        financial,
        activity,
        overtime
    )

    assert result["Revenue"] == 6000

    assert result["Standard COGS"] == 3600

    assert result["Standard gross profit"] == 2400

    assert result["Total estimated activity cost"] == 2320

    assert result["Activity cost per final unit"] == 580