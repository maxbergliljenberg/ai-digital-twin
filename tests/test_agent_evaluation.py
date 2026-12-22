import pytest

from src.evaluation.run_agent_evaluation import (
    parse_structured_answer,
    values_match,
    evaluate_case,
    completed_case_ids
)


def make_case():

    return {
        "case_id": "AI_001",
        "category": "scenario_kpis",
        "question": "Antal färdiga produkter?",
        "expected": {
            "finished_products": 1800
        },
        "preferred_tools": [
            "get_scenario_kpis"
        ],
        "rubric": None
    }


def test_parse_json():

    result = parse_structured_answer(
        '{"answer": {"value": 1800}}'
    )

    assert result["value"] == 1800


def test_parse_fenced_json():

    result = parse_structured_answer(
        '```json\n{"answer": {"value": 1800}}\n```'
    )

    assert result["value"] == 1800


def test_invalid_response_format():

    with pytest.raises(ValueError):

        parse_structured_answer(
            "Fabriken producerade 1800 produkter."
        )


def test_numeric_tolerance():

    assert values_match(
        96.888888,
        96.89,
        tolerance=0.02
    )


def test_exact_numeric_value():

    assert not values_match(
        1800,
        1799
    )


def test_boolean_is_not_number():

    assert not values_match(1, True)

    assert not values_match(True, 1)


def test_correct_agent_answer():

    def fake_agent(*args):

        return {
            "status": "success",
            "answer": (
                '{"answer": {"finished_products": 1800}}'
            ),
            "trace": [
                {
                    "tool": "get_scenario_kpis",
                    "result": {
                        "status": "success"
                    }
                }
            ]
        }

    record = evaluate_case(
        make_case(),
        "test.duckdb",
        agent_runner=fake_agent
    )

    assert record["status"] == "correct"

    assert record["preferred_tool_used"] is True


def test_manual_review():

    case = make_case()

    case["expected"] = None

    case["rubric"] = "Review the answer"

    def fake_agent(*args):

        return {
            "status": "success",
            "answer": "Information saknas.",
            "trace": []
        }

    record = evaluate_case(
        case,
        "test.duckdb",
        agent_runner=fake_agent
    )

    assert record["status"] == "review_pending"


def test_rate_limit():

    def fake_agent(*args):

        return {
            "status": "error",
            "answer": "Groq rate limit reached",
            "trace": []
        }

    record = evaluate_case(
        make_case(),
        "test.duckdb",
        agent_runner=fake_agent
    )

    assert record["status"] == "rate_limited"


def test_resume_evaluation():

    records = [

        {
            "case_id": "AI_001",
            "status": "correct"
        },

        {
            "case_id": "AI_002",
            "status": "rate_limited"
        }
    ]

    assert completed_case_ids(records) == {
        "AI_001"
    }