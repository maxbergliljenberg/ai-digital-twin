import json

import pytest

from src.ui.factory_run_storage import (
    save_factory_builder_run
)


@pytest.fixture
def session_state():

    return {
        "factory_builder_result_config": {
            "schema_version": 3
        },

        "factory_builder_result": {
            "duration_minutes": 60,
            "events": [
                {
                    "time_minutes": 5,
                    "event_type": "production_completed"
                }
            ],
            "metrics": {
                "finished_products": 1
            }
        },

        "factory_builder_economics": {
            "sales_price_per_unit": {
                "CAR": 4000
            }
        }
    }


def test_save_factory_run(
    tmp_path,
    session_state
):

    folder = save_factory_builder_run(
        session_state,
        tmp_path,
        "reference"
    )

    assert folder.exists()

    metadata = json.loads(
        (folder / "metadata.json").read_text(
            encoding="utf-8"
        )
    )

    assert metadata["scenario_id"] == "reference"

    assert metadata["event_count"] == 1


def test_save_uses_simulation_config(
    tmp_path,
    session_state
):

    session_state["factory_builder_draft"] = {
        "schema_version": 999
    }

    folder = save_factory_builder_run(
        session_state,
        tmp_path,
        "reference"
    )

    config = json.loads(
        (folder / "config.json").read_text(
            encoding="utf-8"
        )
    )

    assert config["schema_version"] == 3


def test_save_without_simulation(tmp_path):

    with pytest.raises(
        ValueError,
        match="Run a factory simulation"
    ):

        save_factory_builder_run(
            {},
            tmp_path,
            "reference"
        )


def test_save_without_config(
    tmp_path,
    session_state
):

    session_state[
        "factory_builder_result_config"
    ] = None

    with pytest.raises(
        ValueError,
        match="Simulation configuration is missing"
    ):

        save_factory_builder_run(
            session_state,
            tmp_path,
            "reference"
        )


def test_save_economic_assumptions(
    tmp_path,
    session_state
):

    folder = save_factory_builder_run(
        session_state,
        tmp_path,
        "reference"
    )

    economics = json.loads(
        (folder / "economics.json").read_text(
            encoding="utf-8"
        )
    )

    assert economics[
        "sales_price_per_unit"
    ]["CAR"] == 4000