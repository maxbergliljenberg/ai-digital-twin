from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from src.agent.groq_gateway import ModelError
from src.agent.openrouter_gateway import OpenRouterGateway


def make_client(
    provider="Groq",
    model="openai/gpt-oss-120b"
):

    client = Mock()

    client.chat.completions.create.return_value = (
        SimpleNamespace(

            id="test_request",

            provider=provider,

            model=model,

            choices=[
                SimpleNamespace(

                    finish_reason="stop",

                    message=SimpleNamespace(
                        content="OK",
                        tool_calls=[]
                    )
                )
            ],

            usage=SimpleNamespace(
                prompt_tokens=100,
                completion_tokens=10,
                cost=0.00004
            )
        )
    )

    return client


def test_openrouter_response():

    gateway = OpenRouterGateway(
        client=make_client()
    )

    result = gateway.complete(
        messages=[],
        tools=[]
    )

    assert result["content"] == "OK"
    assert result["provider"] == "Groq"
    assert result["usage"]["input_tokens"] == 100
    assert result["usage"]["output_tokens"] == 10
    assert result["cost_usd"] == 0.00004


def test_provider_is_locked():

    client = make_client()

    gateway = OpenRouterGateway(client=client)

    gateway.complete(
        messages=[],
        tools=[]
    )

    parameters = (
        client.chat.completions.create
        .call_args.kwargs
    )

    provider = parameters["extra_body"]["provider"]

    assert provider["only"] == ["groq"]
    assert provider["allow_fallbacks"] is False
    assert provider["require_parameters"] is True


def test_unexpected_provider():

    gateway = OpenRouterGateway(
        client=make_client(provider="Other Provider")
    )

    with pytest.raises(ModelError):

        gateway.complete(
            messages=[],
            tools=[]
        )


def test_unexpected_model():

    gateway = OpenRouterGateway(
        client=make_client(
            model="openai/gpt-oss-20b"
        )
    )

    with pytest.raises(ModelError):

        gateway.complete(
            messages=[],
            tools=[]
        )


def test_tools_disabled():

    client = make_client()

    gateway = OpenRouterGateway(client=client)

    tools = [
        {
            "type": "function",
            "function": {
                "name": "list_simulations"
            }
        }
    ]

    gateway.complete(
        messages=[],
        tools=tools,
        allow_tools=False
    )

    parameters = (
        client.chat.completions.create
        .call_args.kwargs
    )

    assert parameters["tool_choice"] == "none"
    assert "parallel_tool_calls" not in parameters


def test_openrouter_tool_validation_error():

    import httpx

    from openai import BadRequestError

    client = make_client()

    client.chat.completions.create.side_effect = (
        BadRequestError(

            message="Provider returned error",

            response=httpx.Response(
                400,
                request=httpx.Request(
                    "POST",
                    "https://openrouter.ai/api/v1/chat/completions"
                )
            ),

            body={

                "message": (
                    "Upstream error from Groq: "
                    "Tool call validation failed: "
                    "attempted to call tool 'JSON' "
                    "which was not in request.tools"
                )
            }
        )
    )

    gateway = OpenRouterGateway(client=client)

    with pytest.raises(ModelError) as error:

        gateway.complete(
            messages=[],
            tools=[]
        )

    assert error.value.code == "tool_use_failed"