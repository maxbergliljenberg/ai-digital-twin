import pandas as pd
import pytest

from src.ui.factory_history_data import (
    compare_factory_runs,
    COMPARISON_METRICS
)


@pytest.fixture
def history():

    reference = {

        metric: 0

        for metric in COMPARISON_METRICS
    }

    reference.update({

        "run_id": "REFERENCE",

        "finished_products": 1800,

        "delivered_units": 1800,

        "fill_rate_pct": 100.0

    })

    alternative = reference.copy()

    alternative.update({

        "run_id": "ALTERNATIVE",

        "finished_products": 1724,

        "delivered_units": 1744,

        "unfulfilled_units": 56,

        "fill_rate_pct": 96.8888888889

    })

    return pd.DataFrame(
        [reference, alternative]
    )


def test_production_difference(history):

    comparison = compare_factory_runs(
        history,
        "REFERENCE",
        "ALTERNATIVE"
    )

    row = comparison.loc[
        comparison["metric"]
        == "Finished products"
    ].iloc[0]

    assert row["difference"] == -76


def test_fill_rate_difference(history):

    comparison = compare_factory_runs(
        history,
        "REFERENCE",
        "ALTERNATIVE"
    )

    row = comparison.loc[
        comparison["metric"]
        == "Fill rate (%)"
    ].iloc[0]

    assert row["difference"] == pytest.approx(
        -3.1111111111
    )

    assert row["difference_unit"] == "pp"


def test_same_run_rejected(history):

    with pytest.raises(
        ValueError,
        match="Select two different simulation runs"
    ):

        compare_factory_runs(
            history,
            "REFERENCE",
            "REFERENCE"
        )


def test_missing_run(history):

    with pytest.raises(
        ValueError,
        match="Simulation run not found"
    ):

        compare_factory_runs(
            history,
            "REFERENCE",
            "INVALID"
        )


def test_missing_fill_rate(history):

    history.loc[
        history["run_id"] == "ALTERNATIVE",

        "fill_rate_pct"
    ] = None

    comparison = compare_factory_runs(
        history,
        "REFERENCE",
        "ALTERNATIVE"
    )

    row = comparison.loc[
        comparison["metric"]
        == "Fill rate (%)"
    ].iloc[0]

    assert pd.isna(
        row["difference"]
    )