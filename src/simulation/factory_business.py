from src.simulation.work_calendar import scheduled_event_allowed


def scheduled_times(interval, duration, work_intervals):

    number = 1

    while number * interval <= duration:

        scheduled_time = number * interval

        if (
            work_intervals is None
            or scheduled_event_allowed(
                scheduled_time,
                work_intervals
            )
        ):

            yield scheduled_time

        number += 1


def supplier_process(
    runtime,
    supplier,
    duration,
    events,
    work_intervals=None
):

    env = runtime.env
    inventory = runtime.inventory

    supplier_id = supplier["supplier_id"]
    destination_id = supplier["destination"]
    quantity = supplier["delivery_quantity"]
    interval = supplier["delivery_interval_minutes"]

    cancelled = set(
        supplier.get("cancelled_deliveries", [])
    )

    for delivery_number, scheduled_time in enumerate(
        scheduled_times(
            interval,
            duration,
            work_intervals
        ),
        start=1
    ):

        yield env.timeout(scheduled_time - env.now)

        received_quantity = 0

        if delivery_number in cancelled:

            status = "cancelled"

        elif inventory.receive(destination_id, quantity):

            received_quantity = quantity
            status = "received"

        else:

            status = "rejected_capacity"

        location = inventory.get_location(destination_id)

        events.append({
            "time_minutes": env.now,
            "event_type": "supplier_delivery",
            "supplier_id": supplier_id,
            "delivery_id": (
                f"{supplier_id}_{delivery_number:04d}"
            ),
            "location_id": destination_id,
            "material_id": location.material_id,
            "scheduled_quantity": quantity,
            "received_quantity": received_quantity,
            "status": status,
            "inventory_level": location.on_hand
        })

        if received_quantity > 0:

            runtime.notify_inventory_change()


def customer_process(
    runtime,
    customer,
    duration,
    events,
    work_intervals=None
):

    env = runtime.env
    inventory = runtime.inventory

    customer_id = customer["customer_id"]
    source_id = customer["source"]
    quantity = customer["order_quantity"]
    interval = customer["order_interval_minutes"]

    for order_number, scheduled_time in enumerate(
        scheduled_times(
            interval,
            duration,
            work_intervals
        ),
        start=1
    ):

        yield env.timeout(scheduled_time - env.now)

        yield env.timeout(0)

        location = inventory.get_location(source_id)

        delivered_quantity = min(
            quantity,
            location.available_units
        )

        if delivered_quantity > 0:

            inventory.consume(
                source_id,
                delivered_quantity
            )

        unfulfilled_quantity = (
            quantity - delivered_quantity
        )

        events.append({
            "time_minutes": env.now,
            "event_type": "customer_order",
            "customer_id": customer_id,
            "order_id": f"{customer_id}_{order_number:04d}",
            "location_id": source_id,
            "material_id": location.material_id,
            "quantity": quantity,
            "delivered_quantity": delivered_quantity,
            "unfulfilled_quantity": unfulfilled_quantity,
            "inventory_level": location.on_hand
        })

        if delivered_quantity > 0:

            runtime.notify_inventory_change()


def summarize_business_events(events):

    deliveries = [
        event for event in events
        if event["event_type"] == "supplier_delivery"
    ]

    orders = [
        event for event in events
        if event["event_type"] == "customer_order"
    ]

    ordered_units = sum(
        order["quantity"]
        for order in orders
    )

    delivered_units = sum(
        order["delivered_quantity"]
        for order in orders
    )

    unfulfilled_units = sum(
        order["unfulfilled_quantity"]
        for order in orders
    )

    fulfilled_orders = sum(
        order["unfulfilled_quantity"] == 0
        for order in orders
    )

    fill_rate = (
        100 * delivered_units / ordered_units
        if ordered_units > 0
        else None
    )

    fulfilled_orders_pct = (
        100 * fulfilled_orders / len(orders)
        if orders
        else None
    )

    return {

        "scheduled_deliveries": len(deliveries),

        "cancelled_deliveries": sum(
            delivery["status"] == "cancelled"
            for delivery in deliveries
        ),

        "rejected_deliveries": sum(
            delivery["status"] == "rejected_capacity"
            for delivery in deliveries
        ),

        "scheduled_material": sum(
            delivery["scheduled_quantity"]
            for delivery in deliveries
        ),

        "received_material": sum(
            delivery["received_quantity"]
            for delivery in deliveries
        ),

        "customer_orders": len(orders),

        "ordered_units": ordered_units,

        "delivered_units": delivered_units,

        "unfulfilled_units": unfulfilled_units,

        "fill_rate_pct": fill_rate,

        "fulfilled_orders_pct": fulfilled_orders_pct
    }