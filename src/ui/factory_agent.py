import os
import json
import pandas as pd
import streamlit as st

from pathlib import Path

from dotenv import load_dotenv

from src.agent.factory_agent import run_factory_agent

from src.agent.openrouter_gateway import OpenRouterGateway

from src.ui.demo_mode import reserve_public_ai_request

PROJECT_ROOT = Path(
    __file__
).resolve().parents[2]

DATABASE_PATH = (
    PROJECT_ROOT
    / "data"
    / "factory"
    / "factory_twin.duckdb"
)

load_dotenv(
    PROJECT_ROOT / ".env"
)

def render_agent_answer(answer):

    text = answer.strip()

    lines = text.splitlines()

    if (
        len(lines) >= 3
        and lines[0].lower() in ["```json", "```"]
        and lines[-1] == "```"
    ):

        text = "\n".join(lines[1:-1])

    try:

        payload = json.loads(text)

    except (ValueError, TypeError):

        st.markdown(answer)

        return

    def render_value(value):

        if (
            isinstance(value, list)
            and value
            and all(isinstance(item, dict) for item in value)
        ):

            st.dataframe(
                pd.DataFrame(value),
                hide_index=True,
                width="stretch"
            )

        elif isinstance(value, dict):

            if all(
                not isinstance(item, (dict, list))
                for item in value.values()
            ):

                st.dataframe(
                    pd.DataFrame([value]),
                    hide_index=True,
                    width="stretch"
                )

            else:

                st.json(value)

        elif isinstance(value, str):

            st.markdown(value)

        elif value is None:

            st.write("N/A")

        else:

            st.write(value)

    if isinstance(payload, dict):

        for key, value in payload.items():

            st.markdown(
                f"**{key.replace('_', ' ').capitalize()}**"
            )

            render_value(value)

    else:

        render_value(payload)

    with st.expander("Raw model response"):

        st.code(
            answer,
            language="json"
        )

def render_simulation_list(result):

    if '"available_simulations"' not in result["answer"]:
        return False

    for entry in result["trace"]:

        if entry["tool"] != "list_simulations":
            continue

        tool_result = entry["result"]

        if tool_result.get("status") != "success":
            continue

        rows = tool_result.get("result", {}).get("rows", [])

        if not rows:
            continue

        st.subheader("Available simulations")

        st.dataframe(
            pd.DataFrame(rows),
            hide_index=True,
            width="stretch"
        )

        st.caption("Source: Factory data warehouse")

        return True

    return False

st.title("AI Business Agent")

st.caption(
    "Industrial business analysis powered by "
    "GPT-OSS 120B · Groq via OpenRouter."
)


if not DATABASE_PATH.exists():

    st.info("No factory data warehouse available.")
    st.stop()


if not os.getenv("OPENROUTER_API_KEY"):

    st.warning(
        "AI analysis is currently unavailable."
    )

    st.stop()


EXAMPLE_QUESTIONS = [

    "Which saved factory simulations are available?",

    "Compare finished products and fill rate between "
    "the latest reference and disruption_test scenarios.",

    "Which production disruption is configured in "
    "the latest disruption_test scenario? Specify the "
    "production line and downtime in minutes.",

    "How many finished products can be produced with "
    "six hours of full-factory Saturday overtime "
    "in the latest disruption_test scenario?",

    "Optimize the latest disruption_test scenario "
    "for LINE_02 with a production target of 1800, "
    "a maximum of 8 Saturday overtime hours and "
    "a minimum fill rate of 95%. Identify the best strategy."
]


selected_example = st.selectbox(
    "Example question",
    options=[
        "Write your own question"
    ] + EXAMPLE_QUESTIONS
)

default_question = (
    ""
    if selected_example == "Write your own question"
    else selected_example
)


with st.form("factory_agent_question"):

    question = st.text_area(
        "Business question",
        value=default_question,
        max_chars=2000,
        height=120,
        key=f"agent_question_{selected_example}"
    )

    submitted = st.form_submit_button(
        "Run analysis",
        type="primary"
    )


if submitted:

    if not question.strip():

        st.warning("Please enter a business question.")

    elif not reserve_public_ai_request():

        st.warning(
            "Public demo usage limit reached. "
            "Please try again later."
        )

    else:

        st.session_state.pop(
            "factory_agent_result",
            None
        )

        try:

            with st.spinner(
                "AI agent is analysing factory data..."
            ):

                result = run_factory_agent(
                    question=question,
                    database_path=DATABASE_PATH,
                    gateway=OpenRouterGateway()
                )

            st.session_state[
                "factory_agent_result"
            ] = {
                "question": question,
                "result": result
            }

        except ValueError as error:

            st.error(str(error))

        except Exception as error:

            st.error(
                f"Analysis failed: "
                f"{type(error).__name__}"
            )


saved_analysis = st.session_state.get(
    "factory_agent_result"
)


if saved_analysis is not None:

    result = saved_analysis["result"]

    st.divider()

    st.subheader("Analysis result")

    st.caption(saved_analysis["question"])

    if result["status"] == "error":

        st.error(result["answer"])

        if "HTTP: 400" in result["answer"]:

            st.info(
            "The AI model was unable to complete the request. "
            "Please try running the same question once more. "
            "If the issue persists, try a more specific question."
            )   

    elif result["status"] == "limited":

        st.warning(result["answer"])

    else:

        if not render_simulation_list(result):

            render_agent_answer(result["answer"])

    if result["successful_tool_calls"] == 0:

        st.warning(
            "No successful tool calls were recorded. "
            "The response is not supported by "
            "retrieved factory data."
        )

    st.divider()

    st.subheader("Agent performance")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Response time",
        f"{result['response_time_seconds']:.2f} s"
    )

    col2.metric(
        "Model calls",
        result["model_calls"]
    )

    col3.metric(
        "Successful tool calls",
        (
            f"{result['successful_tool_calls']}"
            f"/{result['tool_calls']}"
        )
    )

    total_tokens = (
        result["input_tokens"]
        + result["output_tokens"]
    )

    col4.metric(
        "Recorded tokens",
        f"{total_tokens:,.0f}"
    )

    if not result["usage_complete"]:

        st.warning(
            "Token usage information is incomplete."
        )

    st.caption(
        f"Model: {result['model']} "
        "| Provider: Groq "
        "| API gateway: OpenRouter"
    )

    st.divider()

    st.subheader("Analysis trace")

    if not result["trace"]:

        st.info("No analysis tools were used.")

    for index, entry in enumerate(
        result["trace"],
        start=1
    ):

        tool_status = entry["result"].get(
            "status",
            "unknown"
        )

        with st.expander(
            f"{index}. {entry['tool']} · {tool_status}"
        ):

            st.markdown("**Tool arguments**")

            st.json(entry["arguments"])

            st.markdown("**Tool result**")

            st.json(entry["result"])

            model_result = json.loads(
                entry["sent_to_model"]
            )

            if model_result.get("truncated"):

                st.warning(
                    "The result sent to the AI model "
                    "was truncated."
                )

            st.markdown("**Data sent to the model**")

            st.json(model_result)

    st.download_button(
        "Download analysis report",
        data=json.dumps(
            saved_analysis,
            indent=2,
            ensure_ascii=False,
            default=str
        ),
        file_name="factory_ai_analysis.json",
        mime="application/json"
    )

    st.caption(
        "AI-generated interpretations may contain errors. "
        "All factory data is synthetic."
    )