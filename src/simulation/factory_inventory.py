from dataclasses import dataclass

from src.simulation.factory_validation import positive_integer


@dataclass
class InventoryLocation:

    location_id: str
    material_id: str
    on_hand: int
    capacity: int | None

    reserved_out: int = 0
    reserved_in: int = 0

    @property
    def available_units(self):

        return self.on_hand - self.reserved_out

    @property
    def free_capacity(self):

        if self.capacity is None:

            return None

        return (
            self.capacity
            - self.on_hand
            - self.reserved_in
        )


@dataclass
class TransferReservation:

    job_id: str
    source_id: str
    destination_id: str
    quantity: int

    status: str = "reserved"


class FactoryInventory:

    def __init__(self, locations):

        self.locations = {}

        self.transfers = {}

        self.active_cycles = {}

        for location_id, location in locations.items():

            self.locations[location_id] = InventoryLocation(
                location_id=location_id,
                material_id=location["material_id"],
                on_hand=location["initial_units"],
                capacity=location["capacity_units"]
            )

    def get_location(self, location_id):

        if location_id not in self.locations:

            raise ValueError(
                f"Unknown inventory location: {location_id}"
            )

        return self.locations[location_id]

    def validate_quantity(self, quantity):

        if not positive_integer(quantity):

            raise ValueError("Invalid inventory quantity")

    def can_receive(self, location_id, quantity):

        self.validate_quantity(quantity)

        location = self.get_location(location_id)

        return (
            location.free_capacity is None
            or location.free_capacity >= quantity
        )

    def receive(self, location_id, quantity):

        if not self.can_receive(location_id, quantity):

            return False

        location = self.get_location(location_id)

        location.on_hand += quantity

        return True

    def consume(self, location_id, quantity):

        self.validate_quantity(quantity)

        location = self.get_location(location_id)

        if location.available_units < quantity:

            return False

        location.on_hand -= quantity

        return True

    def consume_many(self, requirements):

        for location_id, quantity in requirements.items():

            self.validate_quantity(quantity)

            location = self.get_location(location_id)

            if location.available_units < quantity:

                return False

        for location_id, quantity in requirements.items():

            location = self.get_location(location_id)

            location.on_hand -= quantity

        return True

    def reserve_transfer(
        self,
        job_id,
        source_id,
        destination_id,
        quantity
    ):

        self.validate_quantity(quantity)

        if job_id in self.transfers:

            raise ValueError("Duplicate transport job ID")

        if source_id == destination_id:

            raise ValueError("Source equals destination")

        source = self.get_location(source_id)
        destination = self.get_location(destination_id)

        if source.material_id != destination.material_id:

            raise ValueError("Transport material mismatch")

        if source.available_units < quantity:

            return False

        if not self.can_receive(destination_id, quantity):

            return False

        source.reserved_out += quantity

        destination.reserved_in += quantity

        self.transfers[job_id] = TransferReservation(
            job_id=job_id,
            source_id=source_id,
            destination_id=destination_id,
            quantity=quantity
        )

        return True

    def pickup_transfer(self, job_id):

        transfer = self.transfers[job_id]

        if transfer.status != "reserved":

            raise ValueError("Transport job is not reserved")

        source = self.get_location(transfer.source_id)

        source.reserved_out -= transfer.quantity

        source.on_hand -= transfer.quantity

        transfer.status = "in_transit"

    def complete_transfer(self, job_id):

        transfer = self.transfers[job_id]

        if transfer.status != "in_transit":

            raise ValueError("Transport job is not in transit")

        destination = self.get_location(
            transfer.destination_id
        )

        destination.reserved_in -= transfer.quantity

        destination.on_hand += transfer.quantity

        transfer.status = "completed"

    def cancel_transfer(self, job_id):

        transfer = self.transfers[job_id]

        if transfer.status != "reserved":

            raise ValueError(
                "Only reserved transport jobs can be cancelled"
            )

        source = self.get_location(
            transfer.source_id
        )

        destination = self.get_location(
            transfer.destination_id
        )

        source.reserved_out -= transfer.quantity

        destination.reserved_in -= transfer.quantity

        transfer.status = "cancelled"

    def begin_cycle(self, line_id, inputs, outputs):

        if line_id in self.active_cycles:

            raise ValueError("Production cycle already active")

        for requirements in (inputs, outputs):

            for location_id, quantity in requirements.items():

                self.validate_quantity(quantity)

                self.get_location(location_id)

        for location_id, quantity in inputs.items():

            location = self.get_location(location_id)

            if location.available_units < quantity:

                return "material_shortage"

        for location_id, quantity in outputs.items():

            if not self.can_receive(location_id, quantity):

                return "output_blocked"

        for location_id, quantity in inputs.items():

            location = self.get_location(location_id)

            location.on_hand -= quantity

        for location_id, quantity in outputs.items():

            location = self.get_location(location_id)

            location.reserved_in += quantity

        self.active_cycles[line_id] = outputs.copy()

        return "started"

    def finish_cycle(self, line_id):

        if line_id not in self.active_cycles:

            raise ValueError("No active production cycle")

        outputs = self.active_cycles.pop(line_id)

        for location_id, quantity in outputs.items():

            location = self.get_location(location_id)

            location.reserved_in -= quantity

            location.on_hand += quantity

    def units_in_transit(self, material_id):

        return sum(
            transfer.quantity

            for transfer in self.transfers.values()

            if transfer.status == "in_transit"

            and self.get_location(
                transfer.source_id
            ).material_id == material_id
        )