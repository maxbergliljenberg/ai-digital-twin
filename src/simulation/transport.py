from src.simulation.work_calendar import find_work_slot


def forklift_transport(
    env, warehouse, line_buffer,
    capacity, trip_duration, duration,
    events, forklift_id, work_intervals
):

    while env.now + trip_duration <= duration:

        start = find_work_slot(
            work_intervals, env.now, trip_duration
        )

        if start is None:
            break

        if start > env.now:
            yield env.timeout(start - env.now)

        yield warehouse.get(capacity)

        start = find_work_slot(
            work_intervals, env.now, trip_duration
        )

        if start is None:
            yield warehouse.put(capacity)
            break

        if start > env.now:
            yield env.timeout(start - env.now)

        events.append({
            "time_minutes": env.now,
            "event_type": "transport_started",
            "forklift_id": forklift_id,
            "quantity": capacity,
            "from_location": "RAW_WAREHOUSE",
            "to_location": "LINE_BUFFER"
        })

        yield env.timeout(trip_duration)

        yield line_buffer.put(capacity)

        events.append({
            "time_minutes": env.now,
            "event_type": "transport_completed",
            "forklift_id": forklift_id,
            "quantity": capacity,
            "from_location": "RAW_WAREHOUSE",
            "to_location": "LINE_BUFFER"
        })