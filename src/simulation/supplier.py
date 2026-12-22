from src.simulation.work_calendar import scheduled_event_allowed


def supplier_delivery(
    env, raw_material, quantity,
    interval, duration, events,
    cancelled_deliveries=(),
    work_intervals=None
):

    delivery_number = 0

    while env.now + interval <= duration:

        yield env.timeout(interval)

        if work_intervals is not None:

            if not scheduled_event_allowed(
                env.now, work_intervals
            ):
                continue

        delivery_number += 1

        if delivery_number in cancelled_deliveries:

            events.append({
                "time_minutes": env.now,
                "event_type": "supplier_delivery_cancelled",
                "delivery_id": delivery_number,
                "quantity": 0,
                "scheduled_quantity": quantity,
                "raw_material_remaining": raw_material.level
            })

            continue

        delivery = raw_material.put(quantity)

        events.append({
            "time_minutes": env.now,
            "event_type": "material_delivery",
            "delivery_id": delivery_number,
            "quantity": quantity,
            "raw_material_remaining": raw_material.level
        })

        yield delivery