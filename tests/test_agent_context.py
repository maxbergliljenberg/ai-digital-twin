import json

import pytest

from src.agent.factory_agent import compact_tool_result


def make_daily_result():

    return {

        "status": "success",

        "result": {

            "returned_rows": 28,

            "truncated": False,

            "rows": [

                {
                    "run_id": "a" * 32,
                    "simulation_day": day,
                    "line_id": f"LINE_{line:02d}",
                    "produced_units": 360,
                    "finished_products": 360,
                    "output_blocked_events": 20
                }

                for day in range(1, 8)

                for line in range(1, 5)
            ]
        }
    }


def test_full_daily_result_preserved():

    result = make_daily_result()

    encoded = compact_tool_result(result)

    decoded = json.loads(encoded)

    assert decoded == result

    assert len(decoded["result"]["rows"]) == 28


def test_partial_results_preserve_complete_rows():

    result = make_daily_result()

    encoded = compact_tool_result(
        result,
        max_chars=800
    )

    decoded = json.loads(encoded)

    assert len(encoded) <= 800

    assert decoded["status"] == "partial"

    assert decoded["truncated"] is True

    preview = decoded["preview"]

    rows = preview["rows"]

    assert 0 < len(rows) < 28

    assert preview["returned_rows"] == len(rows)

    assert rows == result["result"]["rows"][:len(rows)]


def test_oversized_fields_are_omitted():

    result = {

        "result": {

            "small": "available",

            "large": "x" * 10000
        }
    }

    encoded = compact_tool_result(
        result,
        max_chars=400
    )

    decoded = json.loads(encoded)

    assert len(encoded) <= 400

    assert decoded["truncated"] is True

    assert decoded["preview"]["small"] == "available"

    assert "large" not in decoded["preview"]


def test_invalid_context_limit():

    with pytest.raises(
        ValueError,
        match="Invalid context limit"
    ):

        compact_tool_result(
            {"result": "test"},
            max_chars=10
        )