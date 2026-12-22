from copy import deepcopy
from pathlib import Path

import pytest

from src.simulation.factory_engine import (
    load_factory_config
)

from src.experiments.factory_experiments import (
    BASELINE_PARAMETERS,
    build_experiment_config
)

from src.analytics.factory_root_cause import (

    identify_disruption_candidates,

    remove_disruptions,

    calculate_recovery,

    analyze_factory_root_causes
)


@pytest.fixture
def factory_config():

    project_root = Path(
        __file__
    ).resolve().parents[1]

    return load_factory_config(

        project_root / "config" / "factory.yaml"
    )


@pytest.fixture
def disrupted_config(factory_config):

    parameters = {

        **BASELINE_PARAMETERS,

        "line_stop_minutes": 480,

        "truck_stop_minutes": 120,

        "saturday_hours": 6
    }

    return build_experiment_config(

        factory_config,

        parameters
    )


def test_identify_candidates(disrupted_config):

    candidates = identify_disruption_candidates(
        disrupted_config
    )

    assert len(candidates) == 2

    assert {

        item["resource_type"]

        for item in candidates

    } == {"line", "truck"}


def test_selective_disruption_removal(
    disrupted_config
):

    candidates = identify_disruption_candidates(
        disrupted_config
    )

    line_candidate = next(

        item

        for item in candidates

        if item["resource_type"] == "line"
    )

    modified = remove_disruptions(

        disrupted_config,

        [line_candidate]
    )

    assert modified["disruptions"][
        "line_stops"
    ] == []

    assert len(

        modified["disruptions"]["truck_stops"]

    ) == 1

    assert modified["production_lines"][0][
        "overtime"
    ]["saturday_hours"] == 6


def test_original_config_not_modified(
    disrupted_config
):

    original = deepcopy(
        disrupted_config
    )

    candidates = identify_disruption_candidates(
        disrupted_config
    )

    remove_disruptions(

        disrupted_config,

        candidates
    )

    assert disrupted_config == original


def test_supplier_cancellation_removal():

    config = {

        "suppliers": [

            {

                "supplier_id": "SUPPLIER_01",

                "cancelled_deliveries": [1, 3]
            }
        ]
    }

    candidates = identify_disruption_candidates(
        config
    )

    modified = remove_disruptions(

        config,

        [candidates[0]]
    )

    assert modified["suppliers"][0][
        "cancelled_deliveries"
    ] == [3]


def test_recovery_calculation():

    observed = {

        "finished_products": 1724,

        "delivered_units": 1744,

        "unfulfilled_units": 56,

        "fill_rate_pct": 96.8888888889
    }

    alternative = {

        "finished_products": 1800,

        "delivered_units": 1800,

        "unfulfilled_units": 0,

        "fill_rate_pct": 100.0
    }

    recovery = calculate_recovery(

        observed,

        alternative
    )

    assert recovery["production_recovery"] == 76

    assert recovery["delivery_recovery"] == 56


def test_line_stop_root_cause(factory_config):

    parameters = {

        **BASELINE_PARAMETERS,

        "line_stop_minutes": 480
    }

    config = build_experiment_config(

        factory_config,

        parameters
    )

    report = analyze_factory_root_causes(
        config
    )

    assert report["candidates_evaluated"] == 1

    assert report["observed_outcome"][
        "finished_products"
    ] == 1724

    assert report["joint_recovery"][
        "production_recovery"
    ] == 76

    assert report["ranked_candidates"][0][
        "resource_id"
    ] == "LINE_02"


def test_no_disruption_candidates(factory_config):

    config = build_experiment_config(

        factory_config,

        BASELINE_PARAMETERS
    )

    report = analyze_factory_root_causes(

        config,

        duration_minutes=120
    )

    assert report["candidates_evaluated"] == 0

    assert report["ranked_candidates"] == []

    assert report["joint_recovery"][
        "production_recovery"
    ] == 0


def test_candidate_limit(disrupted_config):

    with pytest.raises(

        ValueError,

        match="Too many root cause candidates"

    ):

        analyze_factory_root_causes(

            disrupted_config,

            max_candidates=1
        )