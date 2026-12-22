
import streamlit as st


st.title("User Guide")

st.caption(
    "A step-by-step guide to using AI Digital Twin."
)


st.markdown("""
No prior knowledge of programming, simulation
or data analytics is required.

This guide demonstrates how to understand factory
performance, identify operational problems and
evaluate alternative solutions.

All examples are based on the reference factory
configuration.
""")

st.divider()


# STEP 1

st.header("Step 1 – Understand the factory")

st.markdown("""
Start by exploring factory performance under normal
operating conditions.

1. Open **Executive Dashboard** in the sidebar.
2. Select the `reference` scenario.
3. Review the following KPIs:

| KPI | Expected result | Description |
|---|---:|---|
| Finished products | 1,800 | Number of finished vehicles |
| Completed transports | 1,092 | Completed internal transport jobs |
| Fill rate | 100% | Share of customer demand fulfilled |

Next, open **Factory Overview** to explore how
production lines, storage locations, forklifts
and material flows are connected.
""")

st.divider()


# STEP 2

st.header("Step 2 – Modify production capacity")

st.markdown("""
Investigate what happens when the final assembly
line operates at a slower production rate.

1. Open **Factory Builder** with the reference
   factory configuration.
2. Scroll to **Production Lines**.
3. Locate `ASSEMBLY_01`.
4. Change **Cycle time (seconds)** from `240` to `270`.
5. Click **Apply production configuration**.
6. Scroll to **Simulation preview**.
7. Click **Run factory simulation**.
""")

col1, col2 = st.columns(2)

col1.metric(
    "Finished products",
    "1,600",
    "-200"
)

col2.metric(
    "Fill rate",
    "90%",
    "-10 percentage points"
)


st.markdown("""
The figures above show the expected results when
all other factory parameters remain unchanged.

Open **Factory Results** to explore production,
forklift performance, inventory levels and
financial KPIs in more detail.
""")


st.info(
    "Increasing the assembly cycle time by 30 seconds "
    "reduces total production by 200 vehicles "
    "in this scenario."
)


st.markdown("""
Before continuing, restore the assembly cycle time
to `240` seconds and click
**Apply production configuration** again.
""")

st.divider()


# STEP 3

st.header("Step 3 – Investigate a production disruption")

st.markdown("""
Compare a normal production week with a week
affected by a production disruption.

1. Open **Factory History**.
2. Select `reference` as the reference scenario.
3. Select `disruption_test` as the alternative scenario.
4. Review the differences in production and deliveries.

| KPI | Reference | Disruption |
|---|---:|---:|
| Finished products | 1,800 | 1,724 |
| Fill rate | 100% | 96.89% |
| Unfulfilled units | 0 | 56 |

To investigate the underlying cause:

1. Open **Root Cause Analysis**.
2. Select the same two scenarios.
3. Click **Run root cause analysis**.
4. Review the resources and disruptions affecting
   production performance.
""")


st.info(
    "A 480-minute disruption on LINE_02 contributes "
    "to a reduction of 76 finished vehicles "
    "in this scenario."
)

st.divider()


# STEP 4

st.header("Step 4 – Identify a corrective action")

st.markdown("""
Use the optimization module to investigate how
overtime can help the factory recover its
production target.

1. Open **Optimization**.
2. Select the `disruption_test` scenario.
3. Enter the following parameters:

| Parameter | Value |
|---|---|
| Affected production line | LINE_02 |
| Production target | 1800 |
| Maximum Saturday overtime (hours) | 8 |
| Require minimum fill rate | Enable |
| Minimum fill rate (%) | 95 |

4. Click **Optimize overtime**.
5. Wait for the optimization to complete.
""")


col1, col2, col3 = st.columns(3)

col1.metric(
    "Recommended overtime",
    "6 hours"
)

col2.metric(
    "Finished products",
    "1,814"
)

col3.metric(
    "Fill rate",
    "96.89%"
)


st.markdown("""
The expected recommendation is six hours of
full-factory Saturday overtime.

Five hours would result in 1,799 finished vehicles,
which is one vehicle below the production target.

Because overtime is evaluated in whole-hour
increments, six hours result in a production
surplus of 14 vehicles.

However, earlier missed customer deliveries mean
that the fill rate remains below 100%.

Next, increase **Minimum fill rate (%)** to `100`
and run the optimization again.

The system should report that none of the evaluated
strategies satisfy all selected requirements.
""")

st.divider()


# STEP 5

st.header("Step 5 – Use the AI Business Agent")

st.markdown("""
The AI Business Agent allows users to explore
factory performance using natural language.

1. Open **AI Business Agent**.
2. Select an example under **Example question**,
   or write your own question.
3. Click **Run analysis**.
4. Review the response and supporting tool results.
""")


st.subheader("Example questions")


questions = [

    "Which saved factory simulations are available?",

    "Compare finished products and fill rate between "
    "the latest reference and disruption_test scenarios.",

    "Which production disruption is configured in "
    "the latest run with scenario_id disruption_test? "
    "Specify the production line and downtime in minutes.",

    "How many finished products can be achieved with "
    "six hours of full-factory Saturday overtime "
    "in the latest disruption_test scenario?",

    "Optimize the latest disruption_test scenario "
    "for LINE_02 with a production target of 1800, "
    "a maximum of 8 Saturday overtime hours and "
    "a minimum fill rate of 95%. "
    "Identify the best strategy."
]


for index, question in enumerate(questions, start=1):

    st.markdown(f"**Question {index}**")

    st.code(
        question,
        language=None,
        wrap_lines=True
    )


st.markdown("""
Expand **Analysis trace** to inspect the analytical
tools used by the agent and the data retrieved
from the platform.

AI-generated responses may contain errors and
should be verified against the underlying
analytical results.
""")


st.info(
    "The public demo allows five AI analyses "
    "per user session per hour."
)

st.divider()


# ADDITIONAL FEATURES

st.header("Explore additional features")

st.markdown("""
After completing these five steps, you can also
explore the following modules:

- **Production Analytics:** investigate individual
  production lines and daily production performance.
- **Scenario Simulator:** evaluate alternative
  production disruptions, cycle times, forklift
  availability and overtime schedules.
- **Predictive Analytics:** explore machine learning
  predictions of production performance and
  production risk.
- **AI Evaluation:** review the evaluation methodology
  and performance of the AI Business Agent.
- **System Information:** learn about the technical
  architecture, analytical methods and limitations
  of the platform.
""")


st.success(
    "By completing these steps, you will have explored "
    "the complete analytical workflow, from monitoring "
    "factory performance to identifying problems "
    "and evaluating corrective actions."
)


st.caption(
    "All factory data is synthetic. "
    "Expected results are based on the specified "
    "simulation conditions and do not represent "
    "validated real-world factory performance."
)
