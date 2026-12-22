import pytest

from src.analytics.capacity import calculate_line_capacity


def test_line_capacity():

    config = {
        "simulation": {
            "operating_days": 7,
            "minutes_per_day": 1440
        },
        "calendar": {
            "saturday_hours": 8,
            "sunday_hours": 0
        }
    }

    line = {
        "line_id": "LINE_02",
        "cycle_time_minutes": 6
    }

    result = calculate_line_capacity(
        config,
        line,
        completed_units=1217
    )

    assert result["scheduled_hours"] == 128
    assert result["theoretical_capacity"] == 1280
    assert result["unused_capacity"] == 63

    assert result["capacity_utilization_pct"] == pytest.approx(
        95.078125
    )