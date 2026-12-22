from dataclasses import dataclass


@dataclass(frozen=True)
class TransportJob:

    job_id: str
    route_id: str
    route_type: str

    service_zone: str

    source_id: str
    destination_id: str

    material_id: str

    quantity: int
    racks: int

    priority: int

    created_at: float

    local_pickup_minutes: float
    loading_minutes: float
    loaded_travel_minutes: float
    unloading_minutes: float
    ready_minutes: float

    @property
    def base_duration(self):

        return (
            self.local_pickup_minutes
            + self.loading_minutes
            + self.loaded_travel_minutes
            + self.unloading_minutes
            + self.ready_minutes
        )


class TransportJobQueue:

    def __init__(self, config, inventory):

        self.inventory = inventory

        self.materials = config["materials"]

        self.routes = config["transport_routes"]

        self.defaults = config["transport_defaults"]

        self.jobs = {}

        self.active_by_route = {}

        self.job_counter = 0

    def get_route_quantity(self, route):

        source = self.inventory.get_location(
            route["source"]
        )

        material = self.materials[source.material_id]

        racks = route.get(
            "racks_per_job",
            self.defaults["racks_per_job"]
        )

        return racks * material["units_per_rack"]

    def route_has_active_job(self, route_id):

        job_id = self.active_by_route.get(route_id)

        if job_id is None:

            return False

        transfer = self.inventory.transfers[job_id]

        if transfer.status in ("reserved", "in_transit"):

            return True

        del self.active_by_route[route_id]

        return False

    def route_needs_transport(self, route):

        source = self.inventory.get_location(
            route["source"]
        )

        destination = self.inventory.get_location(
            route["destination"]
        )

        quantity = self.get_route_quantity(route)

        if source.available_units < quantity:

            return False

        if not self.inventory.can_receive(
            route["destination"],
            quantity
        ):

            return False

        trigger = route["trigger"]

        if trigger["type"] == "reorder_point":

            projected_stock = (
                destination.available_units
                + destination.reserved_in
            )

            return (
                projected_stock <= trigger["threshold_units"]
            )

        if trigger["type"] == "full_rack":

            return source.available_units >= quantity

        return False

    def create_job(self, route, now):

        self.job_counter += 1

        job_id = f"JOB_{self.job_counter:06d}"

        quantity = self.get_route_quantity(route)

        reserved = self.inventory.reserve_transfer(
            job_id,
            route["source"],
            route["destination"],
            quantity
        )

        if not reserved:

            return None

        source = self.inventory.get_location(
            route["source"]
        )

        job = TransportJob(
            job_id=job_id,
            route_id=route["route_id"],
            route_type=route["type"],
            service_zone=route["service_zone"],

            source_id=route["source"],
            destination_id=route["destination"],

            material_id=source.material_id,

            quantity=quantity,

            racks=route.get(
                "racks_per_job",
                self.defaults["racks_per_job"]
            ),

            priority=route["priority"],

            created_at=now,

            local_pickup_minutes=route.get(
                "local_pickup_minutes",
                self.defaults["local_pickup_minutes"]
            ),

            loading_minutes=route.get(
                "loading_minutes",
                self.defaults["loading_minutes"]
            ),

            loaded_travel_minutes=route[
                "loaded_travel_minutes"
            ],

            unloading_minutes=route.get(
                "unloading_minutes",
                self.defaults["unloading_minutes"]
            ),

            ready_minutes=route.get(
                "ready_minutes",
                self.defaults["ready_minutes"]
            )
        )

        self.jobs[job_id] = job

        self.active_by_route[route["route_id"]] = job_id

        return job

    def generate_jobs(self, now):

        new_jobs = []

        sorted_routes = sorted(
            self.routes,
            key=lambda route: (
                route["priority"],
                route["route_id"]
            )
        )

        for route in sorted_routes:

            route_id = route["route_id"]

            if self.route_has_active_job(route_id):

                continue

            if not self.route_needs_transport(route):

                continue

            job = self.create_job(route, now)

            if job is not None:

                new_jobs.append(job)

        return new_jobs


def job_generator(runtime, queue, events, duration):

    env = runtime.env

    while env.now < duration:

        new_jobs = queue.generate_jobs(env.now)

        for job in new_jobs:

            events.append({

                "time_minutes": env.now,

                "event_type": "transport_job_created",

                "job_id": job.job_id,

                "route_id": job.route_id,

                "route_type": job.route_type,

                "service_zone": job.service_zone,

                "source_id": job.source_id,

                "destination_id": job.destination_id,

                "material_id": job.material_id,

                "quantity": job.quantity,

                "racks": job.racks,

                "priority": job.priority
            })

        if new_jobs:

            runtime.notify_inventory_change()

        yield runtime.inventory_changed