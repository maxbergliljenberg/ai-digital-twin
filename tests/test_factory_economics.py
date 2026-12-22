from pathlib import Path

import pytest

from src.simulation.factory_engine import (
    load_factory_config,
    run_factory
)

from src.simulation.factory_scenarios import (
    build_factory_scenarios
)

from src.analytics.factory_economics import (
    load_economic_assumptions,
    calculate_factory_economics,
    calculate_overtime_costs,
    validate_economics
)


@pytest.fixture
def factory_config():

    project_root = Path(__file__).resolve().parents[1]

    return load_factory_config(
        project_root / "config" / "factory.yaml"
    )


@pytest.fixture
def assumptions():

    project_root = Path(__file__).resolve().parents[1]

    return load_economic_assumptions(
        project_root / "config" / "factory_economics.yaml"
    )


def test_material_consumption_cost(
    factory_config,
    assumptions
):

    result = run_factory(
        factory_config,
        duration_minutes=12
    )

    economics = calculate_factory_economics(
        factory_config,
        result,
        assumptions
    )

    assert economics["material_consumption_cost"] == 3480


def test_conversion_cost(factory_config, assumptions):

    result = run_factory(
        factory_config,
        duration_minutes=12
    )

    economics = calculate_factory_economics(
        factory_config,
        result,
        assumptions
    )

    assert economics["conversion_cost"] == 3260


def test_purchase_value_not_double_counted(
    factory_config,
    assumptions
):

    for supplier in factory_config["suppliers"]:

        supplier["delivery_interval_minutes"] = 10

    result = run_factory(
        factory_config,
        duration_minutes=12
    )

    economics = calculate_factory_economics(
        factory_config,
        result,
        assumptions
    )

    assert economics["material_purchase_value"] == 158000

    assert economics["material_consumption_cost"] == 3480

    assert economics["total_activity_cost"] == 6740


def test_line_overtime_cost(factory_config, assumptions):

    scenarios = build_factory_scenarios(factory_config)

    costs = calculate_overtime_costs(
        scenarios["line_overtime"],
        assumptions,
        duration=10080
    )

    assert costs["total_overtime_cost"] == 6400


def test_factory_overtime_cost(
    factory_config,
    assumptions
):

    scenarios = build_factory_scenarios(factory_config)

    costs = calculate_overtime_costs(
        scenarios["factory_overtime"],
        assumptions,
        duration=10080
    )

    assert costs["line_overtime_cost"] == 27200

    assert costs["truck_overtime_cost"] == 6000

    assert costs["total_overtime_cost"] == 33200


def test_missing_material_cost(
    factory_config,
    assumptions
):

    del assumptions["external_material_unit_cost"]["RAW_A"]

    with pytest.raises(
        ValueError,
        match="Missing or invalid cost"
    ):

        validate_economics(
            factory_config,
            assumptions
        )


def test_revenue_and_gross_profit(
    factory_config,
    assumptions
):

    factory_config["customers"][0][
        "order_interval_minutes"
    ] = 10

    factory_config["customers"][0][
        "order_quantity"
    ] = 1

    result = run_factory(
        factory_config,
        duration_minutes=12
    )

    economics = calculate_factory_economics(
        factory_config,
        result,
        assumptions
    )

    assert economics["revenue"] == 4000

    assert economics["standard_cogs"] == 2500

    assert economics["standard_gross_profit"] == 1500

    assert economics["standard_gross_margin_pct"] == 37.5


def test_no_production(factory_config, assumptions):

    result = run_factory(
        factory_config,
        duration_minutes=0.1
    )

    economics = calculate_factory_economics(
        factory_config,
        result,
        assumptions
    )

    assert economics["finished_products"] == 0

    assert economics[
        "activity_cost_per_finished_unit"
    ] is None