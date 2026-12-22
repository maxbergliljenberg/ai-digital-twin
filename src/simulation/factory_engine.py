from pathlib import Path
from dataclasses import asdict

import yaml
import simpy

from src.simulation.factory_validation import (
    validate_factory,
    positive_number
)

from src.simulation.factory_inventory import FactoryInventory

from src.simulation.factory_production import (
    FactoryRuntime,
    production_line
)

from src.simulation.factory_transport import (
    TransportJobQueue,
    job_generator
)

from src.simulation.factory_dispatch import TruckDispatcher

from src.simulation.factory_business import (
    supplier_process,
    customer_process,
    summarize_business_events
)

from src.simulation.work_calendar import (
    resource_work_intervals,
    business_work_intervals
)

from src.simulation.factory_disruptions import (
    validate_disruptions,
    disrupted_work_intervals,
    disruption_process
)


def load_factory_config(config_path):

    with open(config_path, encoding="utf-8") as file:

        return yaml.safe_load(file)


def summarize_factory(events, dispatcher, config):

    produced_by_line = {
        line["line_id"]: 0
        for line in config["production_lines"]
    }

    finished_products = 0
    transport_jobs_created = 0
    completed_transports = 0
    cross_area_transports = 0
    material_shortage_events = 0
    output_blocked_events = 0

    for event in events:

        event_type = event["event_type"]

        if event_type == "production_completed":

            produced_by_line[
                event["line_id"]
            ] += event["quantity"]

            if event["is_final_line"]:

                finished_products += event["quantity"]

        elif event_type == "transport_job_created":

            transport_jobs_created += 1

        elif event_type == "transport_completed":

            completed_transports += 1

            if event["cross_area_support"]:

                cross_area_transports += 1

        elif event_type == "material_shortage":

            material_shortage_events += 1

        elif event_type == "output_blocked":

            output_blocked_events += 1

    truck_busy_minutes = {
        truck_id: truck.busy_minutes
        for truck_id, truck in dispatcher.trucks.items()
    }

    return {
        "produced_units_by_line": produced_by_line,
        "finished_products": finished_products,
        "transport_jobs_created": transport_jobs_created,
        "completed_transports": completed_transports,
        "cross_area_transports": cross_area_transports,
        "material_shortage_events": material_shortage_events,
        "output_blocked_events": output_blocked_events,
        "truck_busy_minutes": truck_busy_minutes
    }


def run_factory(config, duration_minutes):

    validate_factory(config)
    validate_disruptions(config)

    if not positive_number(duration_minutes):

        raise ValueError("Invalid simulation duration")

    env = simpy.Environment()

    inventory = FactoryInventory(
        config["locations"]
    )

    runtime = FactoryRuntime(
        env,
        inventory
    )

    events = []

    queue = TransportJobQueue(
        config,
        inventory
    )

    dispatcher = TruckDispatcher(
        config,
        runtime,
        queue,
        events,
        duration_minutes,
        work_intervals={
                        truck["truck_id"]:
                disrupted_work_intervals(
                    config,
                    truck,
                    "truck"
                )

            for truck in config["trucks"]
        }
    )

    for line in config["production_lines"]:

        env.process(
            production_line(
                runtime,
                line,
                duration_minutes,
                events,
                work_intervals=disrupted_work_intervals(
                    config,
                    line,
                    "line"
                )
            )
        )

    env.process(
        job_generator(
            runtime,
            queue,
            events,
            duration_minutes
        )
    )

    env.process(
        dispatcher.run()
    )

    business_intervals = business_work_intervals(config)

    for supplier in config.get("suppliers", []):

        env.process(
            supplier_process(
                runtime,
                supplier,
                duration_minutes,
                events,
                work_intervals=business_intervals
            )
        )

    for customer in config.get("customers", []):

        env.process(
            customer_process(
                runtime,
                customer,
                duration_minutes,
                events,
                work_intervals=business_intervals
            )
        )

    disruptions = config.get("disruptions", {})

    for stop in disruptions.get("line_stops", []):

        env.process(
            disruption_process(
                runtime,
                stop,
                "line",
                duration_minutes,
                events
            )
        )

    for stop in disruptions.get("truck_stops", []):

        env.process(
            disruption_process(
                runtime,
                stop,
                "truck",
                duration_minutes,
                events
            )
        )

    env.run(until=duration_minutes)

    while env.peek() == duration_minutes:

        env.step()

    metrics = summarize_factory(
        events,
        dispatcher,
        config
    )

    metrics.update(
        summarize_business_events(events)
    )

    inventory_snapshot = {
        location_id: {
            **asdict(location),
            "available_units": location.available_units,
            "free_capacity": location.free_capacity
        }
        for location_id, location
        in inventory.locations.items()
    }

    truck_snapshot = {
        truck_id: asdict(truck)
        for truck_id, truck
        in dispatcher.trucks.items()
    }

    transport_jobs = {
        job_id: {
            **asdict(job),
            "status": inventory.transfers[job_id].status
        }
        for job_id, job
        in queue.jobs.items()
    }

    return {
        "duration_minutes": duration_minutes,
        "events": events,
        "metrics": metrics,
        "inventory": inventory_snapshot,
        "trucks": truck_snapshot,
        "transport_jobs": transport_jobs
    }


if __name__ == "__main__":

    project_root = Path(__file__).resolve().parents[2]

    config_path = project_root / "config" / "factory.yaml"

    config = load_factory_config(config_path)

    result = run_factory(
        config,
        duration_minutes=(
            config["simulation"]["operating_days"]
            * config["simulation"]["minutes_per_day"]
        )
    )

    print("Factory simulation completed")

    print("\nProduction:")

    for line_id, units in result["metrics"][
        "produced_units_by_line"
    ].items():

        print(f"{line_id}: {units} units")

    print("\nFactory KPIs:")

    for name in (
        "finished_products",
        "transport_jobs_created",
        "completed_transports",
        "cross_area_transports",
        "material_shortage_events",
        "output_blocked_events"
    ):

        print(f"{name}: {result['metrics'][name]}")

    print("\nTruck performance:")

    for truck_id, truck in result["trucks"].items():

        print(
            f"{truck_id}: "
            f"{truck['completed_jobs']} jobs, "
            f"{truck['busy_minutes']:.2f} busy minutes"
        )

    print("\nInventory:")

    for location_id, location in result["inventory"].items():

        print(
            f"{location_id}: {location['on_hand']} units"
        )

    print("\nBusiness KPIs:")

    for name in (
        "scheduled_deliveries",
        "cancelled_deliveries",
        "received_material",
        "customer_orders",
        "ordered_units",
        "delivered_units",
        "unfulfilled_units",
        "fill_rate_pct",
        "fulfilled_orders_pct"
    ):

        print(f"{name}: {result['metrics'][name]}")

    print(f"\nTotal events: {len(result['events'])}")