import json
import os

from dotenv import load_dotenv
from openai import OpenAI, OpenAIError

from src.agent.groq_gateway import ModelError


DEFAULT_MODEL = "openai/gpt-oss-120b"
DEFAULT_PROVIDER = "groq"


class OpenRouterGateway:

    def __init__(self, client=None):

        self.model = DEFAULT_MODEL
        self.provider = DEFAULT_PROVIDER

        if client is not None:

            self.client = client

        else:

            load_dotenv()

            api_key = os.getenv("OPENROUTER_API_KEY")

            if not api_key:

                raise ValueError(
                    "OPENROUTER_API_KEY is missing"
                )

            self.client = OpenAI(
                base_url="https://openrouter.ai/api/v1",
                api_key=api_key,
                max_retries=0,
                timeout=30.0
            )

    def complete(
        self,
        messages,
        tools,
        allow_tools=True
    ):

        parameters = {

            "model": self.model,

            "messages": messages,

            "max_completion_tokens": 900,

            "extra_body": {

                "provider": {

                    "only": [self.provider],

                    "allow_fallbacks": False,

                    "require_parameters": True
                },

                "reasoning": {

                    "effort": "low",

                    "exclude": True
                }
            }
        }

        if tools:

            parameters["tools"] = tools

            parameters["tool_choice"] = (
                "auto" if allow_tools else "none"
            )

            

        try:

            response = self.client.chat.completions.create(
                **parameters
            )

        except OpenAIError as error:

            status = getattr(error, "status_code", None)

            body = getattr(error, "body", {})

            error_text = json.dumps(
                body,
                default=str
            ).lower()

            if status == 429:

                raise ModelError(
                    "OpenRouter rate limit reached. "
                    "Try again later."
                ) from error

            if status == 400 and (

                "tool_use_failed" in error_text

                or "tool call validation failed" in error_text
            ):

                raise ModelError(
                    "OpenRouter tool call validation failed",
                    code="tool_use_failed"
                ) from error

            raise ModelError(
                f"OpenRouter request failed: "
                f"{type(error).__name__} | HTTP: {status}"
            ) from error
        actual_provider = getattr(
            response,
            "provider",
            None
        )

        if (
            not actual_provider
            or actual_provider.lower() != self.provider
        ):

            raise ModelError(
                "Unexpected or unverified provider"
            )

        if response.model != self.model:

            raise ModelError(
                "Unexpected model returned"
            )

        if not response.choices:

            raise ModelError(
                "OpenRouter returned no choices"
            )

        choice = response.choices[0]

        message = choice.message

        tool_calls = []

        for call in message.tool_calls or []:

            if call.type != "function":

                raise ModelError(
                    "Unsupported tool call type"
                )

            tool_calls.append({

                "id": call.id,

                "type": "function",

                "function": {

                    "name": call.function.name,

                    "arguments": call.function.arguments
                }
            })

        usage = response.usage

        return {

            "content": message.content or "",

            "tool_calls": tool_calls,

            "finish_reason": choice.finish_reason,

            "provider": actual_provider,

            "model": response.model,

            "request_id": response.id,

            "cost_usd": getattr(
                usage, "cost", None
            ),

            "usage": {

                "input_tokens": (
                    usage.prompt_tokens
                    if usage is not None else None
                ),

                "output_tokens": (
                    usage.completion_tokens
                    if usage is not None else None
                )
            }
        }


if __name__ == "__main__":

    gateway = OpenRouterGateway()

    result = gateway.complete(

        messages=[
            {
                "role": "user",
                "content": "Svara endast med ordet OK."
            }
        ],

        tools=[],

        allow_tools=False
    )

    print(json.dumps(result, indent=2))