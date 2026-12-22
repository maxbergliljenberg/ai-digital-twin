from dataclasses import dataclass

from src.simulation.work_calendar import find_work_slot


@dataclass
class TruckState:

    truck_id: str
    home_zone: str
    current_zone: str
    capacity_racks: int
    allowed_service_zones: list

    active_job_id: str | None = None
    completed_jobs: int = 0
    busy_minutes: float = 0

    @property
    def available(self):

        return self.active_job_id is None


class TruckDispatcher:

    def __init__(
        self,
        config,
        runtime,
        queue,
        events,
        duration,
        work_intervals=None
    ):

        self.runtime = runtime
        self.env = runtime.env
        self.inventory = runtime.inventory
        self.queue = queue
        self.events = events
        self.duration = duration

        self.work_intervals = (
            work_intervals
            if work_intervals is not None
            else {}
        )

        self.travel_matrix = config["zone_travel_minutes"]
        self.locations = config["locations"]
        self.dispatch = config["dispatch"]

        self.trucks = {}
        self.assigned_jobs = set()

        for truck in config["trucks"]:

            truck_id = truck["truck_id"]

            self.trucks[truck_id] = TruckState(
                truck_id=truck_id,
                home_zone=truck["home_zone"],
                current_zone=truck["home_zone"],
                capacity_racks=truck["capacity_racks"],
                allowed_service_zones=truck[
                    "allowed_service_zones"
                ]
            )

    def waiting_jobs(self):

        jobs = [
            job
            for job in self.queue.jobs.values()
            if job.job_id not in self.assigned_jobs
            and self.inventory.transfers[
                job.job_id
            ].status == "reserved"
        ]

        return sorted(
            jobs,
            key=lambda job: (
                job.priority,
                job.created_at,
                job.job_id
            )
        )

    def empty_travel_time(self, truck, job):

        pickup_zone = self.locations[
            job.source_id
        ]["zone"]

        return self.travel_matrix[
            truck.current_zone
        ][pickup_zone]

    def eligible_trucks(self, job, home_only=False):

        eligible = []

        for truck in self.trucks.values():

            if not truck.available:
                continue

            if truck.capacity_racks < job.racks:
                continue

            if job.service_zone not in truck.allowed_service_zones:
                continue

            is_home = (
                truck.home_zone == job.service_zone
            )

            if home_only and not is_home:
                continue

            if not is_home:

                if not self.dispatch[
                    "allow_cross_area_support"
                ]:
                    continue

                waiting_time = (
                    self.env.now - job.created_at
                )

                if waiting_time < self.dispatch[
                    "minimum_wait_before_help_minutes"
                ]:
                    continue

            empty_travel = self.empty_travel_time(
                truck,
                job
            )

            total_duration = (
                empty_travel + job.base_duration
            )

            if self.env.now + total_duration > self.duration:
                continue

            if truck.truck_id in self.work_intervals:

                intervals = self.work_intervals[
                    truck.truck_id
                ]

                start_time = find_work_slot(
                    intervals,
                    self.env.now,
                    total_duration
                )

                if start_time != self.env.now:
                    continue

            eligible.append(truck)

        return sorted(
            eligible,
            key=lambda truck: (
                self.empty_travel_time(truck, job),
                truck.truck_id
            )
        )

    def assign_jobs(self, home_only=False):

        for job in self.waiting_jobs():

            eligible = self.eligible_trucks(
                job,
                home_only=home_only
            )

            if not eligible:
                continue

            truck = eligible[0]

            empty_travel = self.empty_travel_time(
                truck,
                job
            )

            truck.active_job_id = job.job_id

            self.assigned_jobs.add(job.job_id)

            self.env.process(
                self.execute_job(
                    truck,
                    job,
                    empty_travel
                )
            )

    def execute_job(self, truck, job, empty_travel):

        start_time = self.env.now

        cross_area_support = (
            truck.home_zone != job.service_zone
        )

        event_context = {
            "truck_id": truck.truck_id,
            "job_id": job.job_id,
            "route_id": job.route_id,
            "route_type": job.route_type,
            "service_zone": job.service_zone,
            "source_id": job.source_id,
            "destination_id": job.destination_id,
            "material_id": job.material_id,
            "quantity": job.quantity,
            "racks": job.racks,
            "cross_area_support": cross_area_support
        }

        self.events.append({
            **event_context,
            "time_minutes": self.env.now,
            "event_type": "transport_started",
            "empty_travel_minutes": empty_travel,
            "loaded_travel_minutes": job.loaded_travel_minutes,
            "waiting_minutes": start_time - job.created_at
        })

        pickup_duration = (
            empty_travel
            + job.local_pickup_minutes
            + job.loading_minutes
        )

        yield self.env.timeout(pickup_duration)

        truck.current_zone = self.locations[
            job.source_id
        ]["zone"]

        self.inventory.pickup_transfer(job.job_id)

        self.events.append({
            **event_context,
            "time_minutes": self.env.now,
            "event_type": "transport_pickup"
        })

        self.runtime.notify_inventory_change()

        delivery_duration = (
            job.loaded_travel_minutes
            + job.unloading_minutes
        )

        yield self.env.timeout(delivery_duration)

        self.inventory.complete_transfer(job.job_id)

        truck.current_zone = self.locations[
            job.destination_id
        ]["zone"]

        self.events.append({
            **event_context,
            "time_minutes": self.env.now,
            "event_type": "transport_completed",
            "delivery_duration_minutes": (
                self.env.now - start_time
            )
        })

        self.runtime.notify_inventory_change()

        yield self.env.timeout(job.ready_minutes)

        total_duration = self.env.now - start_time

        truck.busy_minutes += total_duration
        truck.completed_jobs += 1
        truck.active_job_id = None

        self.assigned_jobs.remove(job.job_id)

        self.events.append({
            **event_context,
            "time_minutes": self.env.now,
            "event_type": "truck_available",
            "total_job_duration_minutes": total_duration,
            "current_zone": truck.current_zone
        })

        self.runtime.notify_inventory_change()

    def next_support_time(self):

        if not self.dispatch["allow_cross_area_support"]:
            return None

        minimum_wait = self.dispatch[
            "minimum_wait_before_help_minutes"
        ]

        future_times = [
            job.created_at + minimum_wait

            for job in self.waiting_jobs()

            if self.env.now < job.created_at + minimum_wait
            < self.duration
        ]

        if future_times:
            return min(future_times)

        return None

    def next_work_time(self):

        future_times = []

        for job in self.waiting_jobs():

            for truck in self.trucks.values():

                if not truck.available:
                    continue

                if truck.capacity_racks < job.racks:
                    continue

                if job.service_zone not in truck.allowed_service_zones:
                    continue

                if truck.truck_id not in self.work_intervals:
                    continue

                earliest_start = self.env.now

                if truck.home_zone != job.service_zone:

                    if not self.dispatch[
                        "allow_cross_area_support"
                    ]:
                        continue

                    earliest_start = max(
                        self.env.now,
                        job.created_at + self.dispatch[
                            "minimum_wait_before_help_minutes"
                        ]
                    )

                total_duration = (
                    self.empty_travel_time(truck, job)
                    + job.base_duration
                )

                start_time = find_work_slot(
                    self.work_intervals[truck.truck_id],
                    earliest_start,
                    total_duration
                )

                if start_time is not None:

                    if (
                        self.env.now < start_time
                        and start_time + total_duration
                        <= self.duration
                    ):

                        future_times.append(start_time)

        if future_times:
            return min(future_times)

        return None

    def run(self):

        while self.env.now < self.duration:

            if self.dispatch["prefer_home_zone"]:
                self.assign_jobs(home_only=True)

            self.assign_jobs(home_only=False)

            wake_times = [
                time

                for time in (
                    self.next_support_time(),
                    self.next_work_time()
                )

                if time is not None
            ]

            if not wake_times:

                yield self.runtime.inventory_changed

            else:

                wait_time = (
                    min(wake_times) - self.env.now
                )

                yield (
                    self.runtime.inventory_changed
                    | self.env.timeout(wait_time)
                )