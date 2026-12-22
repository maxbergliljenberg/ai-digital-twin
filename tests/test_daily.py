from src.analytics.daily import daily_production


def test_daily_aggregation():

    config = {
        "simulation": {
            "operating_days": 3,
            "minutes_per_day": 480
        },
        "production": {
            "lines": [
                {"line_id": "LINE_01"}
            ]
        }
    }

    events = [
        {
            "time_minutes": 480,
            "event_type": "production_completed",
            "line_id": "LINE_01",
            "quantity": 1
        },
        {
            "time_minutes": 481,
            "event_type": "production_completed",
            "line_id": "LINE_01",
            "quantity": 1
        }
    ]

    result = daily_production(events, config)

    assert result["produced_units"].tolist() == [1, 1, 0]