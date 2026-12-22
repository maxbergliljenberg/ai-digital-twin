from src.simulation.production import run_production


def make_week_config():

    return {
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
                    "cycle_time_minutes": 60,
                    "material_per_unit": 1
                }
            ]
        },
        "inventory": {
            "initial_raw_material": 200
        }
    }


def test_weekend_production():

    config = make_week_config()

    reference = run_production(config)

    config["production"]["lines"][0]["overtime"] = {
        "saturday_hours": 8
    }

    alternative = run_production(config)

    assert len(reference) == 120
    assert len(alternative) == 128


def test_truck_calendar():

    config = make_week_config()

    config["transport"] = {
        "number_of_forklifts": 1,
        "capacity_per_trip": 1,
        "trip_duration_minutes": 60,
        "line_buffer_capacity": 200
    }

    events = run_production(config)

    starts = [
        event for event in events
        if event["event_type"] == "transport_started"
    ]

    assert len(starts) == 120
    assert starts[-1]["time_minutes"] == 7140

def test_weekday_business_schedule():

    config = make_week_config()

    config["calendar"]["saturday_hours"] = 8
    config["calendar"]["sunday_hours"] = 8

    config["supplier"] = {
        "delivery_quantity": 100,
        "delivery_interval_minutes": 480
    }

    config["customer"] = {
        "order_quantity": 80,
        "order_interval_minutes": 480
    }

    events = run_production(config)

    deliveries = [
        event for event in events
        if event["event_type"] == "material_delivery"
    ]

    orders = [
        event for event in events
        if event["event_type"] == "customer_order"
    ]

    assert len(deliveries) == 15
    assert len(orders) == 15
    assert deliveries[-1]["time_minutes"] == 7200
    assert orders[-1]["time_minutes"] == 7200