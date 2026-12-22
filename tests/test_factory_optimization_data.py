import pytest

from src.ui.factory_optimization_data import (
    optimize_saved_scenario
)


@pytest.fixture
def scenario():

    return {

        "duration_minutes": 10080,

        "config": {

            "simulation": {

                "operating_days": 7,

                "minutes_per_day": 1440
            },

            "production_lines": [

                {
                    "line_id": "LINE_02"
                }
            ]
        },

        "economics": {

            "example_cost": 100
        }
    }


def test_optimization_call(
    scenario,
    monkeypatch
):

    def fake_strategies(

        config,

        affected_line
    ):

        assert affected_line == "LINE_02"

        return ["example_strategy"]

    def fake_optimizer(

        config,

        assumptions,

        production_target,

        strategies,

        hours_candidates,

        minimum_fill_rate_pct
    ):

        assert production_target == 1800

        assert strategies == ["example_strategy"]

        assert hours_candidates == list(
            range(9)
        )

        assert minimum_fill_rate_pct == 95.0

        return {
            "best_candidate": {
                "saturday_hours": 6
            }
        }

    monkeypatch.setattr(

        "src.ui.factory_optimization_data."
        "build_overtime_strategies",

        fake_strategies
    )

    monkeypatch.setattr(

        "src.ui.factory_optimization_data."
        "optimize_overtime",

        fake_optimizer
    )

    result = optimize_saved_scenario(

        scenario,

        affected_line="LINE_02",

        production_target=1800,

        max_saturday_hours=8,

        minimum_fill_rate_pct=95.0
    )

    assert result["best_candidate"][
        "saturday_hours"
    ] == 6


def test_invalid_affected_line(scenario):

    with pytest.raises(

        ValueError,

        match="Unknown affected production line"

    ):

        optimize_saved_scenario(

            scenario,

            affected_line="UNKNOWN",

            production_target=1800,

            max_saturday_hours=8
        )


def test_invalid_production_target(scenario):

    with pytest.raises(

        ValueError,

        match="Invalid production target"

    ):

        optimize_saved_scenario(

            scenario,

            affected_line="LINE_02",

            production_target=0,

            max_saturday_hours=8
        )


def test_invalid_overtime_hours(scenario):

    with pytest.raises(

        ValueError,

        match="Invalid maximum overtime hours"

    ):

        optimize_saved_scenario(

            scenario,

            affected_line="LINE_02",

            production_target=1800,

            max_saturday_hours=25
        )


def test_invalid_minimum_fill_rate(scenario):

    with pytest.raises(

        ValueError,

        match="Invalid minimum fill rate"

    ):

        optimize_saved_scenario(

            scenario,

            affected_line="LINE_02",

            production_target=1800,

            max_saturday_hours=8,

            minimum_fill_rate_pct=110
        )


def test_partial_simulation_rejected(scenario):

    scenario["duration_minutes"] = 120

    with pytest.raises(

        ValueError,

        match="complete simulation period"

    ):

        optimize_saved_scenario(

            scenario,

            affected_line="LINE_02",

            production_target=1800,

            max_saturday_hours=8
        )


def test_non_weekly_scenario_rejected(scenario):

    scenario["config"]["simulation"][
        "operating_days"
    ] = 14

    scenario["duration_minutes"] = 20160

    with pytest.raises(

        ValueError,

        match="seven-day scenario"

    ):

        optimize_saved_scenario(

            scenario,

            affected_line="LINE_02",

            production_target=1800,

            max_saturday_hours=8
        )