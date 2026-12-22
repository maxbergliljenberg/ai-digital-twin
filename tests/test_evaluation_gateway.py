import pytest

from src.evaluation import run_agent_evaluation as evaluation


def test_groq_evaluation_runner():

    runner = evaluation.build_evaluation_runner(
        "groq"
    )

    assert runner is evaluation.run_factory_agent


def test_openrouter_evaluation_runner(monkeypatch):

    gateway = object()

    monkeypatch.setattr(
        evaluation,
        "OpenRouterGateway",
        lambda: gateway
    )

    runner = evaluation.build_evaluation_runner(
        "openrouter"
    )

    assert runner.func is evaluation.run_factory_agent

    assert runner.keywords["gateway"] is gateway


def test_invalid_evaluation_gateway():

    with pytest.raises(
        ValueError,
        match="Unsupported API gateway"
    ):

        evaluation.build_evaluation_runner(
            "invalid"
        )