from src.simulation.work_calendar import find_work_slot


class FactoryRuntime:

    def __init__(self, env, inventory):

        self.env = env
        self.inventory = inventory
        self.inventory_changed = env.event()

    def notify_inventory_change(self):

        previous_event = self.inventory_changed

        self.inventory_changed = self.env.event()

        previous_event.succeed()


def production_line(
    runtime,
    line,
    duration,
    events,
    work_intervals=None
):

    env = runtime.env

    inventory = runtime.inventory

    line_id = line["line_id"]

    cycle_minutes = line["cycle_time_seconds"] / 60

    inputs = {
        connection["location_id"]:
        connection["units_per_cycle"]

        for connection in line["inputs"]
    }

    outputs = {
        connection["location_id"]:
        connection["units_per_cycle"]

        for connection in line["outputs"]
    }

    previous_wait_reason = None

    while env.now + cycle_minutes <= duration:

        if work_intervals is not None:

            start_time = find_work_slot(
                work_intervals,
                env.now,
                cycle_minutes
            )

            if start_time is None:

                break

            if start_time + cycle_minutes > duration:

                break

            if start_time > env.now:

                yield env.timeout(
                    start_time - env.now
                )

                continue

        result = inventory.begin_cycle(
            line_id,
            inputs,
            outputs
        )

        if result != "started":

            if result != previous_wait_reason:

                events.append({
                    "time_minutes": env.now,
                    "event_type": result,
                    "line_id": line_id
                })

            previous_wait_reason = result

            yield runtime.inventory_changed

            continue

        if previous_wait_reason is not None:

            events.append({
                "time_minutes": env.now,
                "event_type": "production_resumed",
                "line_id": line_id,
                "previous_wait_reason": previous_wait_reason
            })

            previous_wait_reason = None

        runtime.notify_inventory_change()

        yield env.timeout(cycle_minutes)

        inventory.finish_cycle(line_id)

        for location_id, quantity in outputs.items():

            location = inventory.get_location(location_id)

            events.append({
                "time_minutes": env.now,
                "event_type": "production_completed",
                "line_id": line_id,
                "location_id": location_id,
                "material_id": location.material_id,
                "quantity": quantity,
                "output_inventory_level": location.on_hand,
                "is_final_line": line["role"] == "assembly"
            })

        runtime.notify_inventory_change()