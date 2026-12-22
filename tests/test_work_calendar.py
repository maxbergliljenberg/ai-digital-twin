import pytest

from src.simulation.work_calendar import (
    build_work_intervals,
    find_work_slot
)


def test_regular_week():

    assert build_work_intervals(7) == [(0, 7200)]


def test_weekend_overtime():

    intervals = build_work_intervals(
        7,
        saturday_hours=8,
        sunday_hours=8
    )

    assert intervals == [
        (0, 7680),
        (8640, 9120)
    ]


def test_multiple_weeks():

    assert build_work_intervals(14) == [
        (0, 7200),
        (10080, 17280)
    ]


def test_find_next_work_slot():

    intervals = build_work_intervals(
        7,
        sunday_hours=8
    )

    assert find_work_slot(intervals, 7198, 6) == 8640


def test_invalid_overtime():

    with pytest.raises(ValueError):
        build_work_intervals(7, saturday_hours=25)