import pytest

from src.evaluation.build_agent_benchmark import (
    validate_benchmark
)


def make_cases():

    return [
        {
            "case_id": f"AI_{i:03d}",
            "question": f"Question {i}",
            "expected": (
                {"value": i}
                if i < 90 else None
            ),
            "rubric": (
                None
                if i < 90 else "Review answer"
            )
        }
        for i in range(100)
    ]


def test_valid_benchmark():

    validate_benchmark(make_cases())


def test_wrong_number_of_cases():

    with pytest.raises(
        ValueError,
        match="100 cases"
    ):

        validate_benchmark(make_cases()[:99])


def test_duplicate_case_ids():

    cases = make_cases()

    cases[1]["case_id"] = cases[0]["case_id"]

    with pytest.raises(
        ValueError,
        match="Duplicate case IDs"
    ):

        validate_benchmark(cases)


def test_duplicate_questions():

    cases = make_cases()

    cases[1]["question"] = cases[0]["question"]

    with pytest.raises(
        ValueError,
        match="Duplicate questions"
    ):

        validate_benchmark(cases)


def test_missing_review_rubric():

    cases = make_cases()

    cases[95]["rubric"] = None

    with pytest.raises(
        ValueError,
        match="Missing review rubric"
    ):

        validate_benchmark(cases)