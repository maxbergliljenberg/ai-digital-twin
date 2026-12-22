import pytest

from src.simulation.production import run_production


def make_config(days=5, minutes=480, cycle_time=5, raw_material=10000):

    return {
        "simulation": {
            "operating_days": days,
            "minutes_per_day": minutes
        },
        "production": {
            "lines": [
                {
                    "line_id": "LINE_01",
                    "cycle_time_minutes": cycle_time,
                    "material_per_unit": 1
                }
            ]
        },
        "inventory": {
            "initial_raw_material": raw_material
        }
    }


def test_production_capacity():

    events = run_production(make_config())

    assert len(events) == 480
    assert events[0]["time_minutes"] == 5
    assert events[-1]["time_minutes"] == 2400


def test_partial_production_cycle():

    events = run_production(
        make_config(days=1, minutes=12)
    )

    assert len(events) == 2


def test_insufficient_production_time():

    events = run_production(
        make_config(days=1, minutes=3)
    )

    assert len(events) == 0


def test_invalid_cycle_time():

    with pytest.raises(ValueError):
        run_production(make_config(cycle_time=0))


def test_material_shortage():

    events = run_production(make_config(raw_material=2))

    assert events[-1]["event_type"] == "material_shortage"
    assert events[-1]["time_minutes"] == 10
    assert events[-1]["input_inventory_level"] == 0


def test_production_restart():

    config = make_config(
        days=1,
        minutes=45,
        raw_material=2
    )

    config["supplier"] = {
        "delivery_quantity": 3,
        "delivery_interval_minutes": 20
    }

    events = run_production(config)

    completed = [
        event for event in events
        if event["event_type"] == "production_completed"
    ]

    resumed = [
        event for event in events
        if event["event_type"] == "production_resumed"
    ]

    assert len(completed) == 6
    assert resumed[0]["time_minutes"] == 20


def test_internal_transport():

    config = make_config(
        days=1,
        minutes=30,
        raw_material=10
    )

    config["transport"] = {
        "number_of_forklifts": 1,
        "capacity_per_trip": 10,
        "trip_duration_minutes": 8,
        "line_buffer_capacity": 20
    }

    events = run_production(config)

    completed = [
        event for event in events
        if event["event_type"] == "production_completed"
    ]

    assert len(completed) == 4
    assert completed[0]["time_minutes"] == 13


def test_customer_orders():

    config = make_config(
        days=1,
        minutes=24,
        raw_material=10
    )

    config["inventory"]["initial_finished_goods"] = 2

    config["customer"] = {
        "order_quantity": 5,
        "order_interval_minutes": 12
    }

    events = run_production(config)

    orders = [
        event for event in events
        if event["event_type"] == "customer_order"
    ]

    assert len(orders) == 2
    assert orders[0]["delivered_quantity"] == 4
    assert orders[0]["unfulfilled_quantity"] == 1
    assert orders[1]["delivered_quantity"] == 2
    assert orders[1]["unfulfilled_quantity"] == 3


def test_multiple_production_lines():

    config = make_config(days=1, minutes=30)

    config["production"]["lines"].append({
        "line_id": "LINE_02",
        "cycle_time_minutes": 6,
        "material_per_unit": 1,
        "input_buffer_capacity": 20
    })

    events = run_production(config)

    final_products = [
        event for event in events
        if event["event_type"] == "production_completed"
        and event["is_final_line"]
    ]

    assert len(final_products) == 4
    assert final_products[0]["time_minutes"] == 11


def test_disruption_propagation():

    config = make_config(
        days=1,
        minutes=35,
        raw_material=2
    )

    config["production"]["lines"].append({
        "line_id": "LINE_02",
        "cycle_time_minutes": 6,
        "material_per_unit": 1,
        "input_buffer_capacity": 20
    })

    config["supplier"] = {
        "delivery_quantity": 3,
        "delivery_interval_minutes": 10
    }

    config["disruptions"] = {
        "cancelled_supplier_deliveries": [1]
    }

    events = run_production(config)

    final_products = [
        event for event in events
        if event["event_type"] == "production_completed"
        and event["is_final_line"]
    ]

    resumed = [
        event for event in events
        if event["event_type"] == "production_resumed"
        and event["line_id"] == "LINE_02"
    ]

    assert len(final_products) == 3
    assert resumed[-1]["time_minutes"] == 25