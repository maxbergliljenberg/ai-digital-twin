
import streamlit as st


st.title("AI Digital Twin")

st.caption(
    "Intelligent Supply Chain System"
)


st.markdown("""
### From operational challenges to informed decisions

AI Digital Twin is an interactive decision-support
platform designed to explore how an industrial factory
operates and how different business decisions affect
production, material flows, deliveries and costs.

The platform combines discrete-event simulation,
Business Intelligence, machine learning, economic
optimization and artificial intelligence.

Its purpose is to help users understand the consequences
of operational decisions before implementing them
in a real-world production environment.
""")


st.divider()

st.header("What can the platform be used for?")


col1, col2, col3 = st.columns(3)

with col1:

    st.subheader("Understand operations")

    st.markdown("""
    - Monitor production and deliveries.
    - Analyze material flows and internal transport.
    - Identify production bottlenecks.
    - Explore financial and operational KPIs.
    """)


with col2:

    st.subheader("Anticipate consequences")

    st.markdown("""
    - Simulate production disruptions.
    - Adjust factory capacity.
    - Predict production outcomes.
    - Evaluate alternative scenarios.
    """)


with col3:

    st.subheader("Improve decisions")

    st.markdown("""
    - Identify the causes of operational deviations.
    - Evaluate overtime strategies.
    - Compare costs and performance.
    - Use AI-assisted business analysis.
    """)


st.divider()

st.header(
    "Business case – an unexpected production disruption"
)

st.markdown("""
Imagine a car factory with a weekly production target
of 1,800 vehicles.

During the week, an eight-hour production disruption
occurs on a component line manufacturing car doors.

The resulting component shortage affects final
assembly, putting the weekly production target at risk.

How many vehicles will be lost? What are the consequences
for customer deliveries? And which corrective action is
the most cost-effective?
""")


col1, col2, col3 = st.columns(3)

col1.metric(
    "Production target",
    "1,800 vehicles"
)

col2.metric(
    "Production after disruption",
    "1,724 vehicles",
    "-76 vehicles"
)

col3.metric(
    "Production after optimization",
    "1,814 vehicles",
    "+90 vs. disruption"
)


st.markdown("""
### Why are 14 additional vehicles produced?

Under uninterrupted operating conditions, the final
assembly line produces 15 vehicles per hour.

The optimization engine evaluates overtime strategies
in whole-hour increments.

For the full-factory overtime strategy, the following
production outcomes are obtained:

| Saturday overtime | Finished vehicles | Difference from target |
|---|---:|---:|
| 0 hours | 1,724 | -76 |
| 4 hours | 1,784 | -16 |
| 5 hours | 1,799 | -1 |
| 6 hours | 1,814 | +14 |
| 7 hours | 1,829 | +29 |
| 8 hours | 1,844 | +44 |

Five hours of overtime leave the factory one vehicle
below its production target.

Six hours are therefore the most cost-effective
feasible alternative among the evaluated strategies,
given the selected production and delivery requirements.

The production surplus of 14 vehicles results from
the whole-hour intervals used in the optimization.

### How the platform supports the decision

**Executive Dashboard and Production Analytics**

Provide an overview of factory performance and
identify deviations from planned production levels.

**Factory Builder and Factory Overview**

Represent the factory's production lines, storage
locations, forklifts and material flows.

Different factory structures and operating conditions
can be configured and evaluated.

**Scenario Simulator**

Simulates the production disruption and its
consequences across the factory.

**Factory Results and Factory History**

Provide detailed simulation results and enable
comparisons between normal operating conditions
and disrupted production scenarios.

**Root Cause Analysis**

Investigates how the disruption affects material
availability and final production.

**Predictive Analytics**

Estimates expected production and identifies the
risk of missing the production target within the
scope of the trained machine learning models.

**Optimization**

Evaluates alternative overtime strategies to
identify the most cost-effective feasible solution
among the investigated alternatives.

**AI Business Agent**

Enables users to ask business questions in natural
language and receive analyses supported by the
platform's data and analytical tools.
""")


st.divider()

st.header("From analysis to corrective action")

st.markdown("""
In this simulation scenario, the optimization engine
identifies six hours of full-factory Saturday overtime
as the most cost-effective evaluated strategy that
achieves the production target and the minimum
fill rate requirement of 95%.

| KPI | Normal week | Disruption | Optimized scenario |
|---|---:|---:|---:|
| Finished vehicles | 1,800 | 1,724 | 1,814 |
| Production shortfall | 0 | 76 | 0 |
| Fill rate | 100% | 96.89% | 96.89% |
| Saturday overtime | 0 h | 0 h | 6 h |

Although the production target is recovered, the
fill rate remains below 100% because some customer
orders were not fully delivered earlier in the week.

Recovering production volume does not necessarily
mean recovering missed customer deliveries.
""")


st.info(
    "This example illustrates why production volume, "
    "delivery performance and economic consequences "
    "must be evaluated together."
)


st.divider()

st.header("About the project")

st.markdown("""
AI Digital Twin is an independent portfolio project
developed to demonstrate how data analytics,
simulation and artificial intelligence can support
industrial operations and business decision-making.

The platform emphasizes reproducible analysis,
data quality, automated testing, machine learning
evaluation and the reliability of AI-assisted analysis.

**User Guide**

Provides practical, step-by-step instructions
for exploring the platform.

**System Information**

Describes the technical architecture, data pipeline,
simulation engine and analytical methods.

**AI Evaluation**

Presents the evaluation methodology and performance
of the AI Business Agent.
""")


st.caption(
    "All factory data is synthetic. The business case "
    "is based on a verified simulation scenario and "
    "does not represent actual factory operations."
)
