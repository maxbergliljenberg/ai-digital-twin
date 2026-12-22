import os

from groq import Groq


DEFAULT_MODEL = "openai/gpt-oss-120b"


class ModelError(RuntimeError):

    def __init__(self, message, code=None):

        super().__init__(message)

        self.code = code


class GroqGateway:

    def __init__(
        self,
        client=None,
        model=DEFAULT_MODEL
    ):

        self.model = model

        if client is None:

            api_key = os.getenv("GROQ_API_KEY")

            if not api_key:

                raise ValueError(
                    "Missing GROQ_API_KEY"
                )

            client = Groq(
                api_key=api_key,
                max_retries=0,
                timeout=30.0
            )

        self.client = client

    def complete(
        self,
        messages,
        tools,
        allow_tools=True
    ):

        try:

            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                tools=tools,
                tool_choice=(
                    "auto" if allow_tools else "none"
                ),
                parallel_tool_calls=False,
                reasoning_effort="low",
                include_reasoning=False,
                max_completion_tokens=900
            )

        except Exception as error:

            if getattr(error, "status_code", None) == 429:

                raise ModelError(
                    "Groq rate limit reached. "
                    "Try again later."
                ) from error

            body = getattr(error, "body", None)

            details = {}

            if isinstance(body, dict):

                details = body.get("error", body)

            if not isinstance(details, dict):

                details = {}

            error_code = details.get("code", "unknown")

            error_message = details.get(
                "message",
                "No additional error information"
            )

            status_code = getattr(
                error,
                "status_code",
                None
            )

            raise ModelError(
                f"Model request failed: "
                f"{type(error).__name__} | "
                f"HTTP: {status_code} | "
                f"Code: {error_code} | "
                f"Message: {str(error_message)[:300]}",
                code=error_code
            ) from error

        choice = response.choices[0]

        message = choice.message

        calls = []

        for call in message.tool_calls or []:

            calls.append({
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
            "tool_calls": calls,
            "finish_reason": choice.finish_reason,
            "usage": {
                "input_tokens": (
                    usage.prompt_tokens if usage else None
                ),
                "output_tokens": (
                    usage.completion_tokens if usage else None
                )
            }
        }