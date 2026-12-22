from pathlib import Path

import pytest

from src.simulation.factory_engine import (
    load_factory_config
)

from src.simulation.factory_scenarios import (
    build_factory_scenarios
)

from src.analytics.factory_economics import (
    load_economic_assumptions
)

from src.optimization.factory_overtime import (
    clear_overtime,
    build_overtime_strategies,
    candidate_is_feasible,
    select_best_candidate,
    optimize_overtime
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


def test_overtime_strategies(factory_config):

    strategies = build_overtime_strategies(
        factory_config,
        affected_line="LINE_02"
    )

    assert len(strategies) == 3

    assert strategies[1]["line_ids"] == [
        "LINE_02",
        "ASSEMBLY_01"
    ]


def test_clear_overtime(factory_config):

    scenarios = build_factory_scenarios(factory_config)

    original = scenarios["factory_overtime"]

    cleared = clear_overtime(original)

    assert cleared["calendar"]["saturday_hours"] == 0

    assert all(
        "overtime" not in line

        for line in cleared["production_lines"]
    )

    assert cleared["disruptions"] == original["disruptions"]

    assert "overtime" in original["production_lines"][0]


def test_select_cheapest_feasible_candidate():

    candidates = [

        {
            "strategy_id": "cheap_but_infeasible",
            "feasible": False,
            "total_activity_cost": 50
        },

        {
            "strategy_id": "expensive",
            "feasible": True,
            "total_activity_cost": 200,
            "total_overtime_cost": 50,
            "production_surplus": 10,
            "saturday_hours": 8
        },

        {
            "strategy_id": "cheapest_feasible",
            "feasible": True,
            "total_activity_cost": 150,
            "total_overtime_cost": 25,
            "production_surplus": 0,
            "saturday_hours": 6
        }
    ]

    best = select_best_candidate(candidates)

    assert best["strategy_id"] == "cheapest_feasible"


def test_no_feasible_candidate():

    candidates = [
        {"feasible": False},
        {"feasible": False}
    ]

    assert select_best_candidate(candidates) is None


def test_production_constraint():

    assert not candidate_is_feasible(
        finished_products=1724,
        production_target=1800,
        fill_rate_pct=100
    )


def test_delivery_constraint():

    assert not candidate_is_feasible(
        finished_products=1800,
        production_target=1800,
        fill_rate_pct=96.89,
        minimum_fill_rate_pct=100
    )


def test_invalid_candidate_hours(
    factory_config,
    assumptions
):

    with pytest.raises(
        ValueError,
        match="Invalid candidate hours"
    ):

        optimize_overtime(
            factory_config,
            assumptions,
            production_target=1800,
            strategies=[],
            hours_candidates=[25]
        )


def test_overtime_optimization_integration(
    factory_config,
    assumptions
):

    scenarios = build_factory_scenarios(factory_config)

    disruption = scenarios["disruption"]

    strategies = build_overtime_strategies(
        disruption,
        affected_line="LINE_02"
    )

    result = optimize_overtime(
        disruption,
        assumptions,
        production_target=1800,
        strategies=[strategies[2]],
        hours_candidates=[0, 8]
    )

    assert len(result["comparison"]) == 2

    best = result["best_candidate"]

    assert best is not None

    assert best["finished_products"] >= 1800

    assert best["saturday_hours"] == 8

    assert best["total_overtime_cost"] == 33200