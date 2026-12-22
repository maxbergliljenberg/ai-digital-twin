from copy import deepcopy
from pathlib import Path

import pytest

from src.simulation.factory_engine import (
    load_factory_config
)

from src.experiments.factory_experiments import (
    BASELINE_PARAMETERS,
    FEATURE_COLUMNS,
    generate_experiment_design,
    build_experiment_config,
    create_experiment_record,
    run_experiments
)


@pytest.fixture
def factory_config():

    project_root = Path(
        __file__
    ).resolve().parents[1]

    return load_factory_config(
        project_root / "config" / "factory.yaml"
    )


def test_reproducible_design():

    first = generate_experiment_design(
        20,
        seed=42
    )

    second = generate_experiment_design(
        20,
        seed=42
    )

    assert first == second


def test_unique_experiments():

    design = generate_experiment_design(20)

    combinations = {

        tuple(
            row[key]

            for key in FEATURE_COLUMNS
        )

        for row in design
    }

    assert len(combinations) == 20


def test_reference_experiment():

    design = generate_experiment_design(20)

    for key, value in BASELINE_PARAMETERS.items():

        assert design[0][key] == value


def test_invalid_experiment_count():

    with pytest.raises(
        ValueError,

        match="Invalid experiment count"
    ):

        generate_experiment_design(0)


def test_config_not_modified(factory_config):

    original = deepcopy(factory_config)

    parameters = {

        **BASELINE_PARAMETERS,

        "line_stop_minutes": 480,

        "saturday_hours": 6
    }

    config = build_experiment_config(
        factory_config,
        parameters
    )

    assert factory_config == original

    assert config["disruptions"][
        "line_stops"
    ][0]["duration_minutes"] == 480

    assert config["production_lines"][0][
        "overtime"
    ]["saturday_hours"] == 6


def test_experiment_target(factory_config):

    result = {
        "metrics": {

            "finished_products": 1724,

            "ordered_units": 1800,

            "delivered_units": 1744,

            "unfulfilled_units": 56,

            "fill_rate_pct": 96.8888888889,

            "material_shortage_events": 0,

            "output_blocked_events": 500,

            "completed_transports": 1000,

            "cross_area_transports": 100
        }
    }

    record = create_experiment_record(

        BASELINE_PARAMETERS,

        factory_config,

        result,

        production_target=1800
    )

    assert record["production_gap"] == 76

    assert record[
        "missed_production_target"
    ] == 1


def test_reference_simulation(factory_config):

    dataset = run_experiments(

        factory_config,

        count=1,

        seed=42
    )

    assert len(dataset) == 1

    assert dataset.iloc[0][
        "finished_products"
    ] == 1800

    assert dataset.iloc[0][
        "missed_production_target"
    ] == 0