from src.analytics.overtime import calculate_overtime_costs


def test_overtime_costs():

    config = {
        "simulation": {
            "operating_days": 7,
            "minutes_per_day": 1440
        },
        "calendar": {
            "saturday_hours": 8,
            "sunday_hours": 0
        },
        "production": {
            "lines": [
                {"line_id": "LINE_01"},
                {"line_id": "LINE_02"}
            ]
        },
        "transport": {
            "number_of_forklifts": 1
        }
    }

    assumptions = {
        "currency": "SEK",
        "production_line_premium_per_hour": 250,
        "forklift_premium_per_hour": 150
    }

    result = calculate_overtime_costs(
        config,
        assumptions
    )

    assert result["line_overtime_hours"] == 16
    assert result["forklift_overtime_hours"] == 8
    assert result["total_overtime_cost"] == 5200


def test_individual_overtime_costs():

    config = {
        "simulation": {
            "operating_days": 7,
            "minutes_per_day": 1440
        },
        "calendar": {
            "saturday_hours": 0,
            "sunday_hours": 0
        },
        "production": {
            "lines": [
                {
                    "line_id": "LINE_01",
                    "overtime": {
                        "saturday_hours": 8
                    }
                },
                {
                    "line_id": "LINE_02",
                    "overtime": {
                        "saturday_hours": 4
                    }
                }
            ]
        },
        "transport": {
            "number_of_forklifts": 1,
            "overtime": {
                "saturday_hours": 2
            }
        }
    }

    assumptions = {
        "currency": "SEK",
        "production_line_premium_per_hour": 250,
        "forklift_premium_per_hour": 150
    }

    result = calculate_overtime_costs(
        config,
        assumptions
    )

    assert result["line_overtime_hours"] == 12
    assert result["forklift_overtime_hours"] == 2
    assert result["total_overtime_cost"] == 3300