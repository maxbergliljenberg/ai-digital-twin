from pathlib import Path

import simpy
import yaml
from src.simulation.supplier import supplier_delivery
from src.simulation.transport import forklift_transport
from src.simulation.customer import customer_orders
from src.simulation.work_calendar import (
    find_work_slot,
    resource_work_intervals,
    business_work_intervals
)


def production_line(
    env, cycle_time, duration,
    raw_material, material_per_unit, events,
    output_inventory, line_id, is_final_line,
    work_intervals
):

    while env.now + cycle_time <= duration:

        start = find_work_slot(
            work_intervals, env.now, cycle_time
        )

        if start is None:
            break

        if start > env.now:
            yield env.timeout(start - env.now)

        waiting = raw_material.level < material_per_unit

        if waiting:
            events.append({
                "time_minutes": env.now,
                "event_type": "material_shortage",
                "line_id": line_id,
                "quantity": 0,
                "input_inventory_level": raw_material.level
            })

        yield raw_material.get(material_per_unit)

        start = find_work_slot(
            work_intervals, env.now, cycle_time
        )

        if start is None:
            yield raw_material.put(material_per_unit)
            break

        if start > env.now:
            yield env.timeout(start - env.now)

        if waiting:
            events.append({
                "time_minutes": env.now,
                "event_type": "production_resumed",
                "line_id": line_id,
                "quantity": 0,
                "input_inventory_level": raw_material.level
            })

        yield env.timeout(cycle_time)

        yield output_inventory.put(1)

        events.append({
            "time_minutes": env.now,
            "event_type": "production_completed",
            "line_id": line_id,
            "quantity": 1,
            "is_final_line": is_final_line,
            "input_inventory_level": raw_material.level,
            "output_inventory_level": output_inventory.level
        })


def run_production(config):

    duration = (
        config["simulation"]["operating_days"]
        * config["simulation"]["minutes_per_day"]
    )

    lines = config["production"]["lines"]

    initial_stock = config["inventory"]["initial_raw_material"]
    initial_finished = config["inventory"].get(
        "initial_finished_goods", 0
    )

    if (
        duration <= 0
        or not lines
        or initial_stock < 0
        or initial_finished < 0
    ):
        raise ValueError("Invalid simulation parameters")

    for line in lines:

        if (
            line["cycle_time_minutes"] <= 0
            or line["material_per_unit"] <= 0
        ):
            raise ValueError("Invalid production parameters")

    line_ids = [line["line_id"] for line in lines]

    if len(line_ids) != len(set(line_ids)):
        raise ValueError("Duplicate production line IDs")

    env = simpy.Environment()

    raw_material = simpy.Container(
        env,
        init=initial_stock
    )

    finished_goods = simpy.Container(
        env,
        init=initial_finished
    )

    events = []

    transport = config.get("transport")
    production_material = raw_material

    if transport is not None:

        forklift_count = transport["number_of_forklifts"]
        capacity = transport["capacity_per_trip"]
        trip_duration = transport["trip_duration_minutes"]
        buffer_capacity = transport["line_buffer_capacity"]

        if (
            forklift_count < 1
            or capacity <= 0
            or trip_duration <= 0
            or buffer_capacity < capacity
            or buffer_capacity < lines[0]["material_per_unit"]
        ):
            raise ValueError("Invalid transport parameters")

        line_buffer = simpy.Container(
            env,
            capacity=buffer_capacity,
            init=0
        )

        production_material = line_buffer

        for i in range(forklift_count):

            env.process(
                forklift_transport(
                    env, raw_material, line_buffer,
                    capacity, trip_duration,
                    duration, events,
                    f"TRUCK_{i + 1:02d}",
                    resource_work_intervals(config, transport)
                )
            )

    for i, line in enumerate(lines):

        is_final_line = i == len(lines) - 1

        if is_final_line:

            output_inventory = finished_goods

        else:

            next_line = lines[i + 1]
            buffer_capacity = next_line["input_buffer_capacity"]

            if buffer_capacity < next_line["material_per_unit"]:
                raise ValueError("Invalid buffer capacity")

            output_inventory = simpy.Container(
                env,
                capacity=buffer_capacity,
                init=0
            )

        env.process(
            production_line(
                env,
                line["cycle_time_minutes"],
                duration,
                production_material,
                line["material_per_unit"],
                events,
                output_inventory,
                line["line_id"],
                is_final_line,
                resource_work_intervals(config, line)
            )
        )

        production_material = output_inventory

    supplier = config.get("supplier")

    if supplier is not None:

        quantity = supplier["delivery_quantity"]
        interval = supplier["delivery_interval_minutes"]

        if quantity <= 0 or interval <= 0:
            raise ValueError("Invalid supplier parameters")

        cancelled_deliveries = config.get(
            "disruptions", {}
        ).get("cancelled_supplier_deliveries", [])

        env.process(
            supplier_delivery(
                env, raw_material, quantity,
                interval, duration, events,
                cancelled_deliveries,
                business_work_intervals(config)
            )
        )

    customer = config.get("customer")

    if customer is not None:

        quantity = customer["order_quantity"]
        interval = customer["order_interval_minutes"]

        if quantity <= 0 or interval <= 0:
            raise ValueError("Invalid customer parameters")

        env.process(
            customer_orders(
                env, finished_goods, quantity,
                interval, duration, events,
                business_work_intervals(config)
            )
        )

    env.run(until=duration)

    while env.peek() == duration:
        env.step()

    return events


if __name__ == "__main__":

    config_path = (
        Path(__file__).resolve().parents[2]
        / "config"
        / "simulation.yaml"
    )

    with open(config_path, encoding="utf-8") as file:
        config = yaml.safe_load(file)

    events = run_production(config)

    produced_units = sum(
        event["quantity"]
        for event in events
        if event["event_type"] == "production_completed"
        and event["is_final_line"]
    )

    print("Production simulation completed")
    print(f"Produced units: {produced_units}")
    print(f"Last event: {events[-1] if events else None}")