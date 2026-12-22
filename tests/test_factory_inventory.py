import pytest

from src.simulation.factory_inventory import FactoryInventory


@pytest.fixture
def inventory():

    return FactoryInventory({

        "WAREHOUSE_A": {
            "material_id": "RAW_A",
            "initial_units": 100,
            "capacity_units": None
        },

        "LINE_INPUT_A": {
            "material_id": "RAW_A",
            "initial_units": 10,
            "capacity_units": 40
        },

        "LINE_INPUT_B": {
            "material_id": "RAW_B",
            "initial_units": 5,
            "capacity_units": 20
        }

    })


def test_initial_inventory(inventory):

    location = inventory.get_location("WAREHOUSE_A")

    assert location.on_hand == 100

    assert location.available_units == 100


def test_material_consumption(inventory):

    result = inventory.consume("LINE_INPUT_A", 4)

    assert result is True

    assert inventory.get_location(
        "LINE_INPUT_A"
    ).on_hand == 6


def test_multiple_material_consumption(inventory):

    result = inventory.consume_many({
        "LINE_INPUT_A": 2,
        "LINE_INPUT_B": 3
    })

    assert result is True

    assert inventory.get_location(
        "LINE_INPUT_A"
    ).on_hand == 8

    assert inventory.get_location(
        "LINE_INPUT_B"
    ).on_hand == 2


def test_atomic_consumption(inventory):

    result = inventory.consume_many({
        "LINE_INPUT_A": 2,
        "LINE_INPUT_B": 10
    })

    assert result is False

    assert inventory.get_location(
        "LINE_INPUT_A"
    ).on_hand == 10

    assert inventory.get_location(
        "LINE_INPUT_B"
    ).on_hand == 5


def test_storage_capacity(inventory):

    result = inventory.receive("LINE_INPUT_A", 40)

    assert result is False

    assert inventory.get_location(
        "LINE_INPUT_A"
    ).on_hand == 10


def test_transport_reservation(inventory):

    result = inventory.reserve_transfer(
        "JOB_01",
        "WAREHOUSE_A",
        "LINE_INPUT_A",
        20
    )

    assert result is True

    source = inventory.get_location("WAREHOUSE_A")
    destination = inventory.get_location("LINE_INPUT_A")

    assert source.on_hand == 100

    assert source.available_units == 80

    assert destination.reserved_in == 20

    assert destination.free_capacity == 10


def test_prevent_double_reservation(inventory):

    assert inventory.reserve_transfer(
        "JOB_01",
        "WAREHOUSE_A",
        "LINE_INPUT_A",
        20
    )

    result = inventory.reserve_transfer(
        "JOB_02",
        "WAREHOUSE_A",
        "LINE_INPUT_A",
        20
    )

    assert result is False


def test_complete_transport(inventory):

    inventory.reserve_transfer(
        "JOB_01",
        "WAREHOUSE_A",
        "LINE_INPUT_A",
        20
    )

    inventory.pickup_transfer("JOB_01")

    assert inventory.get_location(
        "WAREHOUSE_A"
    ).on_hand == 80

    assert inventory.units_in_transit("RAW_A") == 20

    inventory.complete_transfer("JOB_01")

    assert inventory.get_location(
        "LINE_INPUT_A"
    ).on_hand == 30

    assert inventory.units_in_transit("RAW_A") == 0


def test_cancel_transport(inventory):

    inventory.reserve_transfer(
        "JOB_01",
        "WAREHOUSE_A",
        "LINE_INPUT_A",
        20
    )

    inventory.cancel_transfer("JOB_01")

    assert inventory.get_location(
        "WAREHOUSE_A"
    ).available_units == 100

    assert inventory.get_location(
        "LINE_INPUT_A"
    ).reserved_in == 0


def test_material_conservation(inventory):

    inventory.reserve_transfer(
        "JOB_01",
        "WAREHOUSE_A",
        "LINE_INPUT_A",
        20
    )

    inventory.pickup_transfer("JOB_01")

    total = (
        inventory.get_location("WAREHOUSE_A").on_hand
        + inventory.get_location("LINE_INPUT_A").on_hand
        + inventory.units_in_transit("RAW_A")
    )

    assert total == 110

    inventory.complete_transfer("JOB_01")

    total = (
        inventory.get_location("WAREHOUSE_A").on_hand
        + inventory.get_location("LINE_INPUT_A").on_hand
    )

    assert total == 110