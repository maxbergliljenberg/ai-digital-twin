from collections import defaultdict
from math import ceil, floor

import pandas as pd

from src.simulation.work_calendar import (
    resource_work_intervals
)

from src.simulation.factory_disruptions import (
    disrupted_work_intervals
)

from src.analytics.factory_economics import (
    completed_production_cycles,
    scheduled_minutes
)


def daily_production(config, result):

    minutes_per_day = config["simulation"][
        "minutes_per_day"
    ]

    days = ceil(
        result["duration_minutes"] / minutes_per_day
    )

    quantities = defaultdict(int)

    for event in result["events"]:

        if event["event_type"] != "production_completed":

            continue

        day = max(
            1,
            ceil(
                event["time_minutes"] / minutes_per_day
            )
        )

        key = (

            day,

            event["line_id"],

            event["material_id"]
        )

        quantities[key] += event["quantity"]

    rows = []

    for line in config["production_lines"]:

        materials = list(dict.fromkeys([

            config["locations"][
                output["location_id"]
            ]["material_id"]

            for output in line["outputs"]
        ]))

        for day in range(1, days + 1):

            for material_id in materials:

                rows.append({

                    "simulation_day": day,

                    "line_id": line["line_id"],

                    "line_name": line.get(
                        "name",
                        line["line_id"]
                    ),

                    "role": line["role"],

                    "material_id": material_id,

                    "produced_units": quantities[
                        (
                            day,
                            line["line_id"],
                            material_id
                        )
                    ]
                })

    return pd.DataFrame(rows)


def line_performance(config, result):

    duration = result["duration_minutes"]

    completed_cycles = completed_production_cycles(
        config,
        result["events"]
    )

    waits = defaultdict(int)

    for event in result["events"]:

        if event["event_type"] in (

            "material_shortage",

            "output_blocked"
        ):

            waits[
                (
                    event["line_id"],
                    event["event_type"]
                )
            ] += 1

    rows = []

    for line in config["production_lines"]:

        line_id = line["line_id"]

        planned = resource_work_intervals(
            config,
            line
        )

        available = disrupted_work_intervals(
            config,
            line,
            "line"
        )

        planned_minutes = scheduled_minutes(
            planned,
            duration
        )

        available_minutes = scheduled_minutes(
            available,
            duration
        )

        cycle_minutes = (
            line["cycle_time_seconds"] / 60
        )

        theoretical_cycles = sum(

            floor(

                max(
                    0,
                    min(end, duration) - max(start, 0)
                )

                / cycle_minutes + 1e-9
            )

            for start, end in available
        )

        actual_cycles = completed_cycles[line_id]

        utilization = (

            100 * actual_cycles / theoretical_cycles

            if theoretical_cycles > 0

            else None
        )

        rows.append({

            "line_id": line_id,

            "scheduled_hours": round(
                planned_minutes / 60, 2
            ),

            "available_hours": round(
                available_minutes / 60, 2
            ),

            "theoretical_cycles": theoretical_cycles,

            "completed_cycles": actual_cycles,

            "capacity_utilization_pct": (

                round(utilization, 2)

                if utilization is not None

                else None
            ),

            "material_shortage_events": waits[
                (line_id, "material_shortage")
            ],

            "output_blocked_events": waits[
                (line_id, "output_blocked")
            ]
        })

    return pd.DataFrame(rows)


def truck_performance(config, result):

    duration = result["duration_minutes"]

    completed_by_truck = defaultdict(list)

    started_by_truck = defaultdict(list)

    for event in result["events"]:

        if event["event_type"] == "transport_completed":

            completed_by_truck[
                event["truck_id"]
            ].append(event)

        elif event["event_type"] == "transport_started":

            started_by_truck[
                event["truck_id"]
            ].append(event)

    rows = []

    for truck in config["trucks"]:

        truck_id = truck["truck_id"]

        snapshot = result["trucks"][truck_id]

        planned = resource_work_intervals(
            config,
            truck
        )

        available = disrupted_work_intervals(
            config,
            truck,
            "truck"
        )

        planned_minutes = scheduled_minutes(
            planned,
            duration
        )

        available_minutes = scheduled_minutes(
            available,
            duration
        )

        busy_minutes = snapshot["busy_minutes"]

        utilization = (

            100 * busy_minutes / available_minutes

            if available_minutes > 0

            else None
        )

        completed = completed_by_truck[truck_id]

        started = started_by_truck[truck_id]

        mean_wait = (

            sum(
                event["waiting_minutes"]
                for event in started
            ) / len(started)

            if started

            else None
        )

        rows.append({

            "truck_id": truck_id,

            "home_zone": truck["home_zone"],

            "scheduled_hours": round(
                planned_minutes / 60, 2
            ),

            "available_hours": round(
                available_minutes / 60, 2
            ),

            "busy_hours": round(
                busy_minutes / 60, 2
            ),

            "utilization_pct": (

                round(utilization, 2)

                if utilization is not None

                else None
            ),

            "completed_jobs": len(completed),

            "inbound_jobs": sum(

                event["route_type"] == "inbound"

                for event in completed
            ),

            "outbound_jobs": sum(

                event["route_type"] == "outbound"

                for event in completed
            ),

            "cross_area_jobs": sum(

                event["cross_area_support"]

                for event in completed
            ),

            "mean_job_wait_minutes": (

                round(mean_wait, 2)

                if mean_wait is not None

                else None
            )
        })

    return pd.DataFrame(rows)


def inventory_summary(config, result):

    rows = []

    for location_id, location in result[
        "inventory"
    ].items():

        capacity = location["capacity"]

        on_hand = location["on_hand"]

        fill_pct = (

            100 * on_hand / capacity

            if capacity is not None

            else None
        )

        rows.append({

            "location_id": location_id,

            "zone": config["locations"][
                location_id
            ]["zone"],

            "material_id": location["material_id"],

            "on_hand": on_hand,

            "available_units": location[
                "available_units"
            ],

            "reserved_out": location["reserved_out"],

            "reserved_in": location["reserved_in"],

            "capacity_units": capacity,

            "fill_pct": (

                round(fill_pct, 2)

                if fill_pct is not None

                else None
            )
        })

    return pd.DataFrame(rows)