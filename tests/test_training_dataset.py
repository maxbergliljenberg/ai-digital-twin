from pathlib import Path

import pandas as pd
import pytest

from src.simulation.factory_engine import (
    load_factory_config
)

from src.experiments.factory_experiments import (
    FEATURE_COLUMNS,
    generate_experiment_design,
    build_experiment_config,
    config_fingerprint
)

from src.experiments.build_training_dataset import (
    generate_extended_design,
    verify_pilot_configurations,
    split_experiment_dataset
)


@pytest.fixture
def pilot():

    return pd.DataFrame(

        generate_experiment_design(

            count=20,

            seed=42
        )
    )


@pytest.fixture
def split_data():

    return pd.DataFrame([

        {

            "experiment_id": f"EXP_{i:04d}",

            "config_hash": f"hash_{i}",

            "missed_production_target": i % 2

        }

        for i in range(100)

    ])


def test_extended_design_count(pilot):

    design = generate_extended_design(

        pilot,

        total_count=300
    )

    assert len(design) == 280


def test_no_duplicate_pilot_configurations(pilot):

    design = generate_extended_design(

        pilot,

        total_count=300
    )

    combined = pd.concat(

        [

            pilot,

            pd.DataFrame(design)

        ],

        ignore_index=True
    )

    assert not combined[
        FEATURE_COLUMNS
    ].duplicated().any()


def test_reproducible_extended_design(pilot):

    first = generate_extended_design(
        pilot
    )

    second = generate_extended_design(
        pilot
    )

    assert first == second


def test_invalid_experiment_total(pilot):

    with pytest.raises(

        ValueError,

        match="Invalid total experiment count"

    ):

        generate_extended_design(

            pilot,

            total_count=10
        )


def test_training_test_split(split_data):

    train, test = split_experiment_dataset(

        split_data,

        pilot_ids=["EXP_0000", "EXP_0001"]
    )

    assert len(train) == 80

    assert len(test) == 20

    assert not set(
        train["config_hash"]
    ).intersection(

        set(test["config_hash"])
    )


def test_pilot_only_in_training(split_data):

    pilot_ids = [

        "EXP_0000",

        "EXP_0001"
    ]

    train, test = split_experiment_dataset(

        split_data,

        pilot_ids=pilot_ids
    )

    assert set(pilot_ids).issubset(

        set(train["experiment_id"])

    )

    assert not set(pilot_ids).intersection(

        set(test["experiment_id"])

    )


def test_modified_pilot_configuration():

    project_root = Path(
        __file__
    ).resolve().parents[1]

    config = load_factory_config(

        project_root / "config" / "factory.yaml"
    )

    parameters = generate_experiment_design(
        count=1
    )[0]

    generated_config = build_experiment_config(

        config,

        parameters
    )

    pilot = pd.DataFrame([

        {

            **parameters,

            "config_hash":
                config_fingerprint(generated_config)

        }

    ])

    verify_pilot_configurations(
        config,
        pilot
    )

    pilot.loc[0, "config_hash"] = "modified"

    with pytest.raises(

        ValueError,

        match="Pilot configuration mismatch"

    ):

        verify_pilot_configurations(

            config,

            pilot
        )