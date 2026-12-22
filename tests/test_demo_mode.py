from collections import deque
from threading import Lock

import pytest

from src.ui import demo_mode


@pytest.fixture
def config():

    return {
        "simulation": {
            "operating_days": 7,
            "minutes_per_day": 1440
        },
        "production_lines": [
            {
                "line_id": "LINE_01",
                "cycle_time_seconds": 180
            }
        ],
        "trucks": [{}],
        "locations": {"WAREHOUSE_A": {}}
    }


def test_default_local_mode(monkeypatch):

    monkeypatch.delenv("PUBLIC_DEMO", raising=False)

    assert not demo_mode.public_demo_enabled()


def test_public_mode(monkeypatch):

    monkeypatch.setenv("PUBLIC_DEMO", "1")

    assert demo_mode.public_demo_enabled()


def test_valid_public_simulation(monkeypatch, config):

    monkeypatch.setenv("PUBLIC_DEMO", "1")

    assert demo_mode.public_simulation_limit_error(config) is None


def test_public_duration_limit(monkeypatch, config):

    monkeypatch.setenv("PUBLIC_DEMO", "1")

    config["simulation"]["operating_days"] = 8

    assert demo_mode.public_simulation_limit_error(config)


def test_public_cycle_time_limit(monkeypatch, config):

    monkeypatch.setenv("PUBLIC_DEMO", "1")

    config["production_lines"][0]["cycle_time_seconds"] = 10

    assert demo_mode.public_simulation_limit_error(config)


def test_local_simulation_unrestricted(monkeypatch, config):

    monkeypatch.setenv("PUBLIC_DEMO", "0")

    config["simulation"]["operating_days"] = 10

    assert demo_mode.public_simulation_limit_error(config) is None


@pytest.fixture
def public_usage(monkeypatch):

    monkeypatch.setenv("PUBLIC_DEMO", "1")

    usage = {
        "lock": Lock(),
        "requests": deque()
    }

    monkeypatch.setattr(
        demo_mode,
        "public_ai_usage",
        lambda: usage
    )

    monkeypatch.setattr(
        demo_mode.st,
        "session_state",
        {}
    )

    monkeypatch.setattr(
        demo_mode,
        "monotonic",
        lambda: 1000
    )

    return usage


def test_session_limit(public_usage):

    for _ in range(5):

        assert demo_mode.reserve_public_ai_request()

    assert not demo_mode.reserve_public_ai_request()


def test_global_limit(public_usage):

    public_usage["requests"].extend([1000] * 30)

    assert not demo_mode.reserve_public_ai_request()


def test_limit_resets_after_one_hour(
    monkeypatch,
    public_usage
):

    for _ in range(5):

        assert demo_mode.reserve_public_ai_request()

    monkeypatch.setattr(
        demo_mode,
        "monotonic",
        lambda: 4601
    )

    assert demo_mode.reserve_public_ai_request()