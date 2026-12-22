from src.analytics.activity_costs import calculate_activity_costs


def test_activity_costs():

    assumptions = {
        "material_cost_per_raw_unit": 400,
        "default_conversion_cost_per_unit": 200,
        "conversion_cost_by_line": {
            "LINE_01": 180,
            "LINE_02": 220
        },
        "transport_cost_per_completed_trip": 30
    }

    line_activity = [
        ("LINE_01", 1, 1, 10),
        ("LINE_02", 2, 1, 8)
    ]

    result = calculate_activity_costs(
        line_activity,
        received_material=20,
        completed_transports=3,
        assumptions=assumptions
    )

    assert result["estimated_material_cost"] == 4000
    assert result["conversion_cost"] == 3560
    assert result["transport_cost"] == 90
    assert result["material_purchase_value"] == 8000
    assert result["base_activity_cost"] == 7650