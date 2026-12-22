from pathlib import Path

import pytest

from src.simulation.factory_engine import (
    load_factory_config,
    run_factory
)

from src.analytics.factory_economics import (
    load_economic_assumptions,
    validate_economics,
    calculate_factory_economics
)

from src.ui.factory_forms import (
    economic_assumptions_to_rows,
    update_economic_assumptions
)


@pytest.fixture
def form_inputs():

    root = Path(__file__).resolve().parents[1]

    config = load_factory_config(
        root / "config" / "factory.yaml"
    )

    assumptions = load_economic_assumptions(
        root / "config" / "factory_economics.yaml"
    )

    return config, assumptions


def test_economic_roundtrip(form_inputs):

    config, assumptions = form_inputs

    rows = economic_assumptions_to_rows(
        config,
        assumptions
    )

    updated = update_economic_assumptions(
        config,
        rows
    )

    assert updated == assumptions


def test_new_truck_requires_economic_values(form_inputs):

    config, assumptions = form_inputs

    new_truck = config["trucks"][0].copy()

    new_truck["truck_id"] = "TRUCK_04"

    config["trucks"].append(new_truck)

    rows = economic_assumptions_to_rows(
        config,
        assumptions
    )

    new_rows = [
        row for row in rows
        if row["resource_id"] == "TRUCK_04"
    ]

    assert len(new_rows) == 2

    assert all(
        row["value_sek"] is None
        for row in new_rows
    )


def test_blank_cost_not_assumed_zero(form_inputs):

    config, assumptions = form_inputs

    rows = economic_assumptions_to_rows(
        config,
        assumptions
    )

    row = next(

        row for row in rows

        if row["resource_id"] == "RAW_A"
    )

    row["value_sek"] = None

    updated = update_economic_assumptions(
        config,
        rows
    )

    with pytest.raises(
        ValueError,
        match="Missing or invalid cost"
    ):

        validate_economics(config, updated)


def test_update_material_price(form_inputs):

    config, assumptions = form_inputs

    rows = economic_assumptions_to_rows(
        config,
        assumptions
    )

    row = next(

        row for row in rows

        if row["resource_id"] == "RAW_A"
    )

    row["value_sek"] = 130

    updated = update_economic_assumptions(
        config,
        rows
    )

    assert updated["external_material_unit_cost"][
        "RAW_A"
    ] == 130

    assert assumptions["external_material_unit_cost"][
        "RAW_A"
    ] == 120


def test_negative_economic_value(form_inputs):

    config, assumptions = form_inputs

    rows = economic_assumptions_to_rows(
        config,
        assumptions
    )

    rows[0]["value_sek"] = -1

    with pytest.raises(
        ValueError,
        match="Invalid economic value"
    ):

        update_economic_assumptions(config, rows)


def test_duplicate_economic_row(form_inputs):

    config, assumptions = form_inputs

    rows = economic_assumptions_to_rows(
        config,
        assumptions
    )

    rows.append(rows[0].copy())

    with pytest.raises(
        ValueError,
        match="Duplicate economic assumption"
    ):

        update_economic_assumptions(config, rows)


def test_missing_economic_row(form_inputs):

    config, assumptions = form_inputs

    rows = economic_assumptions_to_rows(
        config,
        assumptions
    )

    with pytest.raises(
        ValueError,
        match="Missing economic assumption rows"
    ):

        update_economic_assumptions(
            config,
            rows[:-1]
        )


def test_economic_recalculation(form_inputs):

    config, assumptions = form_inputs

    result = run_factory(
        config,
        duration_minutes=12
    )

    original = calculate_factory_economics(
        config,
        result,
        assumptions
    )

    rows = economic_assumptions_to_rows(
        config,
        assumptions
    )

    row = next(

        row for row in rows

        if row["resource_id"] == "RAW_A"
    )

    row["value_sek"] = 130

    updated = update_economic_assumptions(
        config,
        rows
    )

    alternative = calculate_factory_economics(
        config,
        result,
        updated
    )

    assert alternative["total_activity_cost"] == (
        original["total_activity_cost"] + 80
    )

    assert alternative["finished_products"] == (
        original["finished_products"]
    )