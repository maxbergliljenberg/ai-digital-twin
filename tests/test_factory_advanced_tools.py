import pytest

from src.agent.factory_advanced_tools import (

    validate_advanced_arguments,

    bound_report,

    simulate_full_factory_overtime
)

from src.agent.tool_registry import (

    get_all_tool_definitions,

    execute_tool
)


RUN_ID = "a" * 32


def test_registered_tools():

    definitions = get_all_tool_definitions()

    assert len(definitions) == 10

    names = {

        tool["function"]["name"]

        for tool in definitions
    }

    assert "optimize_overtime" in names

    assert "analyze_disruptions" in names


def test_valid_overtime_arguments():

    validate_advanced_arguments(

        "simulate_overtime",

        {

            "run_id": RUN_ID,

            "saturday_hours": 6,

            "production_target": 1800
        }
    )


def test_overtime_limit():

    with pytest.raises(

        ValueError,

        match="Argument outside limits"

    ):

        validate_advanced_arguments(

            "simulate_overtime",

            {

                "run_id": RUN_ID,

                "saturday_hours": 20,

                "production_target": 1800
            }
        )


def test_invalid_integer_argument():

    with pytest.raises(

        ValueError,

        match="Expected integer"

    ):

        validate_advanced_arguments(

            "simulate_overtime",

            {

                "run_id": RUN_ID,

                "saturday_hours": True,

                "production_target": 1800
            }
        )


def test_invalid_fill_rate():

    with pytest.raises(

        ValueError,

        match="Argument outside limits"

    ):

        validate_advanced_arguments(

            "optimize_overtime",

            {

                "run_id": RUN_ID,

                "affected_line": "LINE_02",

                "production_target": 1800,

                "max_saturday_hours": 8,

                "minimum_fill_rate_pct": 101
            }
        )


def test_unexpected_sql_argument():

    with pytest.raises(

        ValueError,

        match="Unexpected tool arguments"

    ):

        validate_advanced_arguments(

            "analyze_disruptions",

            {

                "run_id": RUN_ID,

                "sql": "DROP TABLE test"
            }
        )


def test_report_limit():

    report = {

        "events": list(range(100))
    }

    result = bound_report(report)

    assert result["truncated"]

    assert len(

        result["data"]["events"]

    ) == 20


def test_unknown_registered_tool():

    with pytest.raises(

        ValueError,

        match="Unknown registered tool"

    ):

        execute_tool(

            "unused.duckdb",

            "unknown_tool",

            {}
        )


def test_overtime_simulation_call(monkeypatch):

    scenario = {

        "duration_minutes": 10080,

        "economics": {},

        "config": {

            "simulation": {

                "operating_days": 7,

                "minutes_per_day": 1440
            },

            "production_lines": [

                {"line_id": "LINE_01"},

                {"line_id": "ASSEMBLY_01"}
            ],

            "trucks": [

                {"truck_id": "TRUCK_01"}
            ]
        }
    }

    def fake_apply(

        config,

        line_ids,

        truck_ids,

        saturday_hours
    ):

        assert line_ids == [

            "LINE_01",

            "ASSEMBLY_01"
        ]

        assert truck_ids == ["TRUCK_01"]

        assert saturday_hours == 6

        return config

    def fake_evaluation(

        config,

        assumptions,

        strategy_id,

        saturday_hours,

        production_target,

        minimum_fill_rate_pct
    ):

        assert production_target == 1800

        return {

            "finished_products": 1814
        }

    monkeypatch.setattr(

        "src.agent.factory_advanced_tools.apply_overtime",

        fake_apply
    )

    monkeypatch.setattr(

        "src.agent.factory_advanced_tools.evaluate_candidate",

        fake_evaluation
    )

    result = simulate_full_factory_overtime(

        scenario,

        saturday_hours=6,

        production_target=1800
    )

    assert result["finished_products"] == 1814