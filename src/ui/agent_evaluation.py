import json
import math

from collections import Counter
from hashlib import sha256
from pathlib import Path
from statistics import median

import pandas as pd
import plotly.express as px
import streamlit as st


ROOT = (
    Path(__file__).resolve().parents[2]
    / "data"
    / "factory"
    / "evaluation"
)


REPORTS = {

    "Baseline": "openrouter_groq_v1.json",

    "Improved agent": "openrouter_groq_v2.json",

    "Holdout": "openrouter_holdout_v1.json"
}


def load_report(filename):

    path = ROOT / filename

    raw = path.read_bytes()

    report = json.loads(raw)

    return report, sha256(raw).hexdigest()


def completed_records(report):

    completed = {}

    for record in report["records"]:

        if record["status"] != "rate_limited":

            completed[record["case_id"]] = record

    return list(completed.values())


def category_summary(records):

    rows = []

    for category in sorted({
        record["category"] for record in records
    }):

        selected = [

            record for record in records

            if record["category"] == category

            and record["expected"] is not None
        ]

        if not selected:

            continue

        counts = Counter(
            record["status"]
            for record in selected
        )

        correct = counts["correct"]

        rows.append({

            "Category": category.replace("truck", "forklift"),

            "Questions": len(selected),

            "Correct": correct,

            "Incorrect": counts["incorrect"],

            "Technical errors": counts["technical_error"],

            "Accuracy (%)": round(
                100 * correct / len(selected),
                2
            )
        })

    return pd.DataFrame(rows)


st.title("AI Evaluation")

st.caption(
    "GPT-OSS 120B · Groq via OpenRouter"
)

reports = {}

report_hashes = {}

try:

    for name, filename in REPORTS.items():

        report, digest = load_report(filename)

        reports[name] = report

        report_hashes[name] = digest

except (OSError, ValueError, KeyError) as error:

    st.error(
        f"Evaluation report unavailable: {error}"
    )

    st.stop()


st.subheader("Evaluation overview")

columns = st.columns(3)

baseline_accuracy = reports[
    "Baseline"
]["summary"]["accuracy_pct"]

for column, (name, report) in zip(
    columns,
    reports.items()
):

    summary = report["summary"]

    accuracy = summary["accuracy_pct"]

    delta = None

    if name == "Improved agent":

        delta = (
            f"{accuracy - baseline_accuracy:+.2f} pp"
        )

    with column:

        st.metric(

            name,

            f"{accuracy:.2f}%",

            delta=delta
        )

        st.caption(
            f"{summary['correct_answers']}/"
            f"{summary['structured_cases']} "
            "correct structured answers"
        )


st.caption(
    "The baseline and improved agent use the same "
    "development benchmark. The holdout uses new "
    "questions and scenario configurations."
)


st.divider()

st.subheader("Performance improvement")

comparison_frames = []

for name in ["Baseline", "Improved agent"]:

    frame = category_summary(
        completed_records(reports[name])
    )

    frame["Version"] = name

    comparison_frames.append(frame)

comparison = pd.concat(
    comparison_frames,
    ignore_index=True
)

figure = px.bar(

    comparison,

    x="Category",

    y="Accuracy (%)",

    color="Version",

    barmode="group",

    range_y=[0, 100],

    color_discrete_map={

        "Baseline": "#8BAFBF",

        "Improved agent": "#A9EAD2"
    },

    hover_data=[
        "Correct",
        "Questions",
        "Technical errors"
    ]
)

figure.update_layout(

    legend_title_text=None,

    xaxis_title=None,

    yaxis_title="Accuracy (%)"
)

st.plotly_chart(
    figure,
    width="stretch"
)


st.divider()

st.subheader("Evaluation details")

selected_name = st.selectbox(

    "Evaluation run",

    options=list(reports),

    index=1
)

report = reports[selected_name]

summary = report["summary"]

records = completed_records(report)

counts = Counter(
    record["status"]
    for record in records
)

latencies = []

for record in records:

    value = record["agent_result"].get(
        "response_time_seconds"
    )

    if (
        isinstance(value, (int, float))
        and math.isfinite(value)
        and value >= 0
    ):

        latencies.append(value)


col1, col2, col3, col4 = st.columns(4)

col1.metric(
    "Completed cases",
    summary["completed_cases"]
)

col2.metric(
    "Technical errors",
    counts["technical_error"]
)

col3.metric(

    "Median response time",

    f"{median(latencies):.2f} s"
    if latencies else "N/A"
)

cost = summary.get("estimated_cost_usd")

col4.metric(

    "Estimated API cost",

    f"${cost:.4f}"
    if cost is not None else "N/A"
)

if not summary.get("usage_complete", False):

    st.caption(
        "Token usage is incomplete due to failed "
        "or unreported model requests. "
        "API cost is an estimate, not actual billing."
    )


left, right = st.columns(2)

with left:

    st.subheader("Results by category")

    st.dataframe(

        category_summary(records),

        hide_index=True,

        width="stretch"
    )

with right:

    st.subheader("Case status")

    status_frame = pd.DataFrame([

        {

            "Status": status,

            "Cases": count
        }

        for status, count in sorted(
            counts.items()
        )
    ])

    st.dataframe(

        status_frame,

        hide_index=True,

        width="stretch"
    )


if selected_name == "Improved agent":

    st.divider()

    st.subheader("Robustness evaluation")

    review_path = (
        ROOT / "openrouter_groq_v2_robustness.json"
    )

    if review_path.exists():

        review = json.loads(
            review_path.read_text(
                encoding="utf-8"
            )
        )

        if review["report_sha256"] != report_hashes[
            selected_name
        ]:

            st.warning(
                "Robustness review does not match "
                "the selected evaluation report."
            )

        else:

            col1, col2 = st.columns(2)

            col1.metric(

                "Rubric pass rate",

                f"{review['pass_rate_pct']:.0f}%"
            )

            col2.metric(

                "Passed robustness cases",

                f"{review['passed_cases']}/"
                f"{review['total_cases']}"
            )

            st.caption(
                "AI-assisted qualitative assessment "
                "approved by the project owner. "
                "Reported separately from structured accuracy."
            )

            review_frame = pd.DataFrame([

                {
                    "Case": item["case_id"],

                    "Outcome": (
                        "Pass"
                        if item["rubric_pass"]
                        else "Fail"
                    ),

                    "Assessment": item["notes"]
                }

                for item in review["reviews"]
            ])

            st.dataframe(

                review_frame,

                hide_index=True,

                width="stretch"
            )

    else:

        st.info("Robustness review not available.")


st.divider()

st.caption(
    "The original benchmark questions and AI responses "
    "are preserved in their original language to "
    "maintain evaluation transparency."
)

selected_status = st.selectbox(

    "Filter by status",

    options=["All"] + sorted(counts)
)

selected_category = st.selectbox(
    "Filter by category",
    options=["All"] + sorted({
        record["category"]
        for record in records
    }),
    format_func=lambda value: value.replace(
        "truck", "forklift"
    )
)

filtered = [

    record for record in records

    if (
        selected_status == "All"

        or record["status"] == selected_status
    )

    and (
        selected_category == "All"

        or record["category"] == selected_category
    )
]

if not filtered:

    st.info("No matching test cases.")

else:

    case_map = {

        record["case_id"]: record

        for record in filtered
    }

    selected_id = st.selectbox(

        "Test case",

        options=list(case_map),

        format_func=lambda value: (
            f"{value} — "
            f"{case_map[value]['category'].replace('truck', 'forklift')} — "
            f"{case_map[value]['status']}"
        )
    )

    case = case_map[selected_id]

    agent = case["agent_result"]

    st.markdown("**Question**")

    st.write(case["question"])

    st.write(
        f"Status: {case['status']}"
    )

    if case["expected"] is not None:

        left, right = st.columns(2)

        with left:

            st.markdown("**Expected result**")

            st.json(case["expected"])

        with right:

            st.markdown("**AI result**")

            st.json(case.get("actual"))

    else:

        st.markdown("**Assessment rubric**")

        st.write(case.get("rubric"))

    st.markdown("**AI response**")

    st.code(

        agent.get("answer", ""),

        language="text"
    )

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Model calls",
        agent.get("model_calls", 0)
    )

    col2.metric(
        "Tool calls",
        agent.get("tool_calls", 0)
    )

    col3.metric(
        "Successful tools",
        agent.get("successful_tool_calls", 0)
    )

    with st.expander("Tool execution trace"):

        st.json(
            agent.get("trace", []),
            expanded=False
        )

    with st.expander("Model errors"):

        st.json(
            agent.get("model_errors", [])
        )


st.divider()

st.caption(
    "Evaluation results relate to the synthetic factory "
    "environment. They do not establish real-world "
    "industrial performance or production readiness."
)