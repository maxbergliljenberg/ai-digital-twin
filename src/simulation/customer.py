from src.simulation.work_calendar import scheduled_event_allowed


def customer_orders(
    env, finished_goods, quantity,
    interval, duration, events,
    work_intervals=None
):

    order_id = 0

    while env.now + interval <= duration:

        yield env.timeout(interval)

        if work_intervals is not None:

            if not scheduled_event_allowed(
                env.now, work_intervals
            ):
                continue

        order_id += 1

        delivered = min(quantity, finished_goods.level)
        unfulfilled = quantity - delivered

        delivery = None

        if delivered > 0:
            delivery = finished_goods.get(delivered)

        events.append({
            "time_minutes": env.now,
            "event_type": "customer_order",
            "order_id": f"ORDER_{order_id:04d}",
            "quantity": quantity,
            "delivered_quantity": delivered,
            "unfulfilled_quantity": unfulfilled,
            "finished_goods_level": finished_goods.level
        })

        if delivery is not None:
            yield delivery