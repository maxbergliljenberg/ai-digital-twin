import json

import pytest

from src.agent.factory_agent import (
    run_factory_agent,
    compact_tool_result
)

from src.agent.groq_gateway import ModelError


class FakeGateway:

    model = "test-model"

    def __init__(self, responses):

        self.responses = iter(responses)

        self.requests = []

    def complete(
        self,
        messages,
        tools,
        allow_tools=True
    ):

        self.requests.append({
            "messages": list(messages),
            "allow_tools": allow_tools
        })

        return next(self.responses)


def model_response(content="", calls=None):

    return {
        "content": content,
        "tool_calls": calls or [],
        "finish_reason": (
            "tool_calls" if calls else "stop"
        ),
        "usage": {
            "input_tokens": 100,
            "output_tokens": 20
        }
    }


def tool_call(
    name="list_simulations",
    arguments="{}"
):

    return {
        "id": "call_001",
        "type": "function",
        "function": {
            "name": name,
            "arguments": arguments
        }
    }


def fake_executor(database, name, arguments):

    return {
        "status": "success",
        "result": {
            "rows": [
                {"scenario_id": "reference"}
            ]
        }
    }


def test_agent_tool_execution():

    gateway = FakeGateway([
        model_response(calls=[tool_call()]),
        model_response("Referensscenario hittades.")
    ])

    result = run_factory_agent(
        "Vilka simuleringar finns?",
        "test.duckdb",
        gateway=gateway,
        tool_executor=fake_executor
    )

    assert result["status"] == "success"
    assert result["model_calls"] == 2
    assert result["tool_calls"] == 1
    assert result["successful_tool_calls"] == 1

    assert result["input_tokens"] == 200
    assert result["output_tokens"] == 40


def test_direct_answer():

    gateway = FakeGateway([
        model_response("Hej!")
    ])

    result = run_factory_agent(
        "Hej",
        "test.duckdb",
        gateway=gateway
    )

    assert result["tool_calls"] == 0


def test_unknown_tool():

    gateway = FakeGateway([
        model_response(
            calls=[tool_call("delete_database")]
        ),
        model_response("Verktyget är inte tillåtet.")
    ])

    result = run_factory_agent(
        "Test",
        "test.duckdb",
        gateway=gateway,
        tool_executor=fake_executor
    )

    assert result["successful_tool_calls"] == 0

    assert result["trace"][0]["result"]["status"] == (
        "error"
    )


def test_invalid_tool_arguments():

    gateway = FakeGateway([
        model_response(
            calls=[tool_call(arguments="invalid")]
        ),
        model_response("Ogiltiga argument.")
    ])

    result = run_factory_agent(
        "Test",
        "test.duckdb",
        gateway=gateway,
        tool_executor=fake_executor
    )

    assert result["trace"][0]["result"]["status"] == (
        "error"
    )


def test_tool_failure():

    def failing_executor(*args):

        raise RuntimeError("Test failure")

    gateway = FakeGateway([
        model_response(calls=[tool_call()]),
        model_response("Information saknas.")
    ])

    result = run_factory_agent(
        "Test",
        "test.duckdb",
        gateway=gateway,
        tool_executor=failing_executor
    )

    assert result["successful_tool_calls"] == 0


def test_tool_call_limit():

    gateway = FakeGateway([
        model_response(calls=[tool_call()]),
        model_response(calls=[tool_call()])
    ])

    result = run_factory_agent(
        "Test",
        "test.duckdb",
        gateway=gateway,
        tool_executor=fake_executor,
        max_tool_calls=1
    )

    assert result["status"] == "limited"
    assert result["tool_calls"] == 1


def test_model_call_limit():

    gateway = FakeGateway([
        model_response(calls=[tool_call()]),
        model_response(calls=[tool_call()])
    ])

    result = run_factory_agent(
        "Test",
        "test.duckdb",
        gateway=gateway,
        tool_executor=fake_executor,
        max_model_calls=2
    )

    assert result["model_calls"] == 2
    assert result["status"] == "limited"


def test_api_failure():

    class FailingGateway:

        def complete(self, *args, **kwargs):

            raise ModelError(
                "Groq rate limit reached"
            )

    result = run_factory_agent(
        "Test",
        "test.duckdb",
        gateway=FailingGateway()
    )

    assert result["status"] == "error"


def test_large_tool_result():

    import json

    result = {
        "data": "x" * 10000
    }

    encoded = compact_tool_result(
        result,
        max_chars=2500
    )

    decoded = json.loads(encoded)

    assert len(encoded) <= 2500

    assert decoded["status"] == "partial"

    assert decoded["truncated"] is True

    assert isinstance(decoded["preview"], dict)


def test_empty_question():

    with pytest.raises(
        ValueError,
        match="Invalid question"
    ):

        run_factory_agent(
            "",
            "test.duckdb"
        )

def test_tool_failure_finalization():

    class RecoveringGateway:

        model = "test-model"

        def __init__(self):

            self.calls = 0

        def complete(
            self,
            messages,
            tools,
            allow_tools=True
        ):

            self.calls += 1

            if self.calls == 1:

                return model_response(
                    calls=[tool_call()]
                )

            if self.calls == 2:

                raise ModelError(
                    "Invalid JSON tool call",
                    code="tool_use_failed"
                )

            assert allow_tools is False

            return model_response(
                "Analysen har slutförts."
            )

    result = run_factory_agent(
        "Vilka simuleringar finns?",
        "test.duckdb",
        gateway=RecoveringGateway(),
        tool_executor=fake_executor
    )

    assert result["status"] == "success"

    assert result["model_calls"] == 3

    assert result["tool_calls"] == 1

    assert result["model_errors"][0][
        "finalization_attempt"
    ] is True