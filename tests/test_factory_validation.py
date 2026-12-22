from pathlib import Path

import pytest
import yaml

from src.simulation.factory_validation import validate_factory


@pytest.fixture
def factory_config():

    project_root = Path(__file__).resolve().parents[1]

    config_path = project_root / "config" / "factory.yaml"

    with config_path.open(encoding="utf-8") as file:

        return yaml.safe_load(file)


def test_valid_factory(factory_config):

    validate_factory(factory_config)


def test_invalid_rack_size(factory_config):

    factory_config["materials"]["RAW_A"]["units_per_rack"] = 0

    with pytest.raises(ValueError, match="Invalid rack size"):

        validate_factory(factory_config)


def test_unknown_material(factory_config):

    factory_config["locations"]["WAREHOUSE_A"]["material_id"] = (
        "UNKNOWN_MATERIAL"
    )

    with pytest.raises(ValueError, match="Unknown material"):

        validate_factory(factory_config)


def test_inventory_exceeds_capacity(factory_config):

    factory_config["locations"]["LINE_01_INPUT_A"][
        "initial_units"
    ] = 10000

    with pytest.raises(ValueError, match="Initial stock exceeds capacity"):

        validate_factory(factory_config)


def test_duplicate_production_line(factory_config):

    factory_config["production_lines"].append(
        factory_config["production_lines"][0].copy()
    )

    with pytest.raises(ValueError, match="Duplicate production line ID"):

        validate_factory(factory_config)


def test_unknown_input_location(factory_config):

    factory_config["production_lines"][0]["inputs"][0][
        "location_id"
    ] = "UNKNOWN_LOCATION"

    with pytest.raises(ValueError, match="Unknown location"):

        validate_factory(factory_config)


def test_invalid_cycle_time(factory_config):

    factory_config["production_lines"][0][
        "cycle_time_seconds"
    ] = 0

    with pytest.raises(ValueError, match="Invalid cycle time"):

        validate_factory(factory_config)


def test_shared_material_type(factory_config):

    factory_config["locations"]["LINE_02_INPUT_EXTRA"] = {
        "zone": "AREA_02",
        "material_id": "RAW_A",
        "initial_units": 40,
        "capacity_units": 80
    }

    factory_config["production_lines"][1]["inputs"].append({
        "location_id": "LINE_02_INPUT_EXTRA",
        "units_per_cycle": 2
    })

    validate_factory(factory_config)


def test_duplicate_truck(factory_config):

    factory_config["trucks"].append(
        factory_config["trucks"][0].copy()
    )

    with pytest.raises(ValueError, match="Duplicate truck ID"):

        validate_factory(factory_config)


def test_invalid_truck_capacity(factory_config):

    factory_config["trucks"][0]["capacity_racks"] = 0

    with pytest.raises(ValueError, match="Invalid truck capacity"):

        validate_factory(factory_config)


def test_incomplete_travel_matrix(factory_config):

    del factory_config["zone_travel_minutes"][
        "AREA_01"
    ]["AREA_02"]

    with pytest.raises(ValueError, match="Missing travel destinations"):

        validate_factory(factory_config)


def test_transport_material_mismatch(factory_config):

    factory_config["transport_routes"][0][
        "destination"
    ] = "LINE_01_INPUT_B"

    with pytest.raises(ValueError, match="Material mismatch"):

        validate_factory(factory_config)


def test_no_eligible_truck(factory_config):

    factory_config["transport_routes"][0]["racks_per_job"] = 2

    with pytest.raises(ValueError, match="No eligible truck"):

        validate_factory(factory_config)


def test_invalid_transport_time(factory_config):

    factory_config["transport_routes"][0][
        "loaded_travel_minutes"
    ] = -5

    with pytest.raises(ValueError, match="Invalid loaded travel time"):

        validate_factory(factory_config)


def test_invalid_reorder_point(factory_config):

    factory_config["transport_routes"][0]["trigger"][
        "threshold_units"
    ] = 10000

    with pytest.raises(ValueError, match="Reorder point exceeds capacity"):

        validate_factory(factory_config)


def test_individual_transport_time(factory_config):

    factory_config["transport_routes"][0][
        "loading_minutes"
    ] = 2.5

    validate_factory(factory_config)