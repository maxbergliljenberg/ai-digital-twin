from src.simulation.work_calendar import resource_work_intervals

from src.simulation.factory_validation import (
    require,
    valid_id,
    positive_number,
    non_negative_number
)


def validate_disruptions(config):

    disruptions = config.get("disruptions", {})

    require(
        isinstance(disruptions, dict),
        "Invalid disruptions configuration"
    )

    used_ids = set()

    sections = (
        ("line_stops", "production_lines", "line_id"),
        ("truck_stops", "trucks", "truck_id")
    )

    for section, resources_key, id_key in sections:

        stops = disruptions.get(section, [])

        require(
            isinstance(stops, list),
            f"Invalid {section}"
        )

        resource_ids = {

            resource[id_key]

            for resource in config[resources_key]
        }

        for stop in stops:

            require(
                isinstance(stop, dict),
                "Invalid disruption"
            )

            disruption_id = stop.get("disruption_id")

            require(
                valid_id(disruption_id),
                "Invalid disruption ID"
            )

            require(
                disruption_id not in used_ids,
                "Duplicate disruption ID"
            )

            used_ids.add(disruption_id)

            resource_id = stop.get(id_key)

            require(
                valid_id(resource_id)
                and resource_id in resource_ids,
                f"{disruption_id}: Unknown resource"
            )

            require(
                non_negative_number(
                    stop.get("start_minutes")
                ),
                f"{disruption_id}: Invalid start time"
            )

            require(
                positive_number(
                    stop.get("duration_minutes")
                ),
                f"{disruption_id}: Invalid duration"
            )


def subtract_intervals(work_intervals, stop_intervals):

    available = list(work_intervals)

    for stop_start, stop_end in sorted(stop_intervals):

        updated = []

        for work_start, work_end in available:

            if (
                stop_end <= work_start
                or stop_start >= work_end
            ):

                updated.append(
                    (work_start, work_end)
                )

                continue

            if work_start < stop_start:

                updated.append(
                    (work_start, stop_start)
                )

            if stop_end < work_end:

                updated.append(
                    (stop_end, work_end)
                )

        available = updated

    return available


def disrupted_work_intervals(
    config,
    resource,
    resource_type
):

    work_intervals = resource_work_intervals(
        config,
        resource
    )

    disruptions = config.get("disruptions", {})

    if resource_type == "line":

        section = "line_stops"
        id_key = "line_id"

    else:

        section = "truck_stops"
        id_key = "truck_id"

    stop_intervals = [

        (
            stop["start_minutes"],
            stop["start_minutes"]
            + stop["duration_minutes"]
        )

        for stop in disruptions.get(section, [])

        if stop[id_key] == resource[id_key]
    ]

    return subtract_intervals(
        work_intervals,
        stop_intervals
    )


def disruption_process(
    runtime,
    stop,
    resource_type,
    duration,
    events
):

    env = runtime.env

    start = stop["start_minutes"]

    end = start + stop["duration_minutes"]

    if start > duration:

        return

    resource_id = stop[
        f"{resource_type}_id"
    ]

    context = {
        "disruption_id": stop["disruption_id"],
        "resource_type": resource_type,
        "resource_id": resource_id,
        "configured_duration_minutes": (
            stop["duration_minutes"]
        )
    }

    yield env.timeout(start)

    events.append({
        **context,
        "time_minutes": env.now,
        "event_type": "disruption_started"
    })

    if end <= duration:

        yield env.timeout(end - start)

        events.append({
            **context,
            "time_minutes": env.now,
            "event_type": "disruption_ended"
        })