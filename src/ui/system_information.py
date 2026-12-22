import streamlit as st


ARCHITECTURE = r"""
digraph DigitalTwin {

    graph [
        rankdir=TB,
        bgcolor="#111317",
        pad=0.25,
        nodesep=0.35,
        ranksep=0.55,
        splines=polyline
    ]

    node [
        shape=box,
        style="rounded,filled",
        fillcolor="#1A1C20",
        color="#59636D",
        fontcolor="#F2F4F3",
        fontname="Arial",
        fontsize=12,
        margin="0.22,0.14"
    ]

    edge [
        color="#8BAFBF",
        fontcolor="#B7C2C8",
        fontname="Arial",
        fontsize=10,
        arrowsize=0.7
    ]

    config [
        label="Factory Builder\nConfiguration / YAML",
        color="#A9EAD2"
    ]

    simulation [
        label="Simulation Engine\nPython + SimPy",
        color="#A9EAD2",
        fillcolor="#17352C"
    ]

    results [
        label="Simulation results\nEvents + operational KPIs"
    ]

    raw [
        label="Raw data export\nJSON / JSONL"
    ]

    pipeline [
        label="Data Pipeline\nValidation + transformation"
    ]

    warehouse [
        label="Data Warehouse\nDuckDB\nFacts + dimensions",
        color="#A9EAD2",
        fillcolor="#17352C"
    ]

    bi [
        label="Business Intelligence\nDashboards + history"
    ]

    experiments [
        label="Simulation experiments\nTraining + test datasets"
    ]

    models [
        label="Machine Learning\nScikit-learn models"
    ]

    predictions [
        label="Predictive Analytics\nProduction + risk forecast"
    ]

    tools [
        label="Analysis tools\nSQL + RCA + optimization"
    ]

    decision [
        label="Decision Support\nScenarios + recommendations"
    ]

    agent [
        label="AI Business Agent\nTool calling",
        color="#A9EAD2",
        fillcolor="#17352C"
    ]

    gateway [
        label="Model gateway\nGroq / OpenRouter"
    ]

    model [
        label="GPT-OSS 120B\nLanguage model"
    ]

    evaluation [
        label="AI Evaluation\nBenchmark + model responses"
    ]

    evaluation_ui [
        label="Evaluation Dashboard\nAccuracy + robustness"
    ]

    config -> simulation

    simulation -> results

    results -> raw

    raw -> pipeline

    pipeline -> warehouse

    warehouse -> bi

    simulation -> experiments

    experiments -> models

    models -> predictions

    warehouse -> tools

    simulation -> tools [
        style=dashed,
        label="Scenario replay",
        constraint=false
    ]

    tools -> decision

    tools -> agent [
        dir=both
    ]

    agent -> gateway [
        dir=both
    ]

    gateway -> model [
        dir=both
    ]

    agent -> evaluation

    warehouse -> evaluation [
        style=dashed,
        label="Reference values",
        constraint=false
    ]

    evaluation -> evaluation_ui

    { rank=same; raw; experiments }

    { rank=same; warehouse; models }

    { rank=same; bi; tools; predictions }
}
"""


st.title("System Information")

st.caption(
    "Architecture, workflow and interpretation"
)

architecture_tab, guide_tab, concepts_tab = st.tabs([

    "System Architecture",

    "Detailed User Guide",

    "KPIs and Limitations"
])


with architecture_tab:

    st.subheader("System architecture")

    st.graphviz_chart(
        ARCHITECTURE,
        width="stretch"
    )

    st.caption(
        "Solid arrows represent the main data flows. "
        "Dashed arrows represent scenario replay "
        "and reference data used for evaluation."
    )

    st.markdown("""
### How the system works

AI Digital Twin combines industrial simulation,
business analytics, data engineering, machine learning
and AI-powered decision support.

**Simulation Engine**

Simulates dependencies between production lines,
inventory, forklifts, suppliers and customers.
Each simulation generates events and operational KPIs.

**Data Engineering**

Simulation data is exported, validated and transformed
into fact and dimension tables in DuckDB.
Analytical views provide verifiable KPIs.

**Business Intelligence**

Dashboards visualize production volumes, deliveries,
capacity, transport performance and scenario history.

**Machine Learning**

Simulation experiments are used to train models
for production forecasting and classification
of production target risk.

**Decision Support**

Scenario analysis, counterfactual analysis and
optimization are used to investigate consequences
and compare alternative actions.

**AI Engineering**

The AI agent selects specialized analytical tools.
Calculations are performed using SQL and the simulation
engine, while the language model interprets questions
and explains results.

**AI Evaluation**

Agent responses are compared against systematically
generated reference answers.

Evaluation covers accuracy, technical errors,
robustness and performance on previously unseen scenarios.
    """)


with guide_tab:

    st.subheader("Complete workflow")

    st.markdown("""
Follow the workflow below to build a factory,
identify production problems and evaluate
potential corrective actions.
    """)

    with st.expander(
        "1. Factory Builder — Build the factory",
        expanded=True
    ):

        st.markdown("""
### Simulation settings

Define the number of days to simulate.
The reference factory uses a full week with
regular production from Monday to Friday
and optional weekend overtime.

### Materials and inventory

Define material types, units per rack,
initial inventory levels and storage capacity.

Each storage location must be connected to
the correct material and factory area.

### Production lines

Configure each production line:

- Cycle time in seconds.
- Input materials and consumption per cycle.
- Output components and quantities per cycle.
- Input and output storage locations.
- Optional overtime.

Component production lines supply parts to
final assembly. They do not have to form
a sequential production chain.

### Forklifts and transport routes

Define forklift home areas and transport capacity.

Configure transport routes, travel times and
which resources are eligible to perform transport jobs.

A forklift can supply production lines with
materials and transport completed racks.

### Suppliers and customers

Configure delivery intervals, delivery quantities
and customer demand.

### Disruptions and overtime

Add scheduled disruptions for production lines
or forklifts.

Specify the day, start time and duration.

Configure overtime for resources that should
operate during the weekend.

### Run the simulation

1. Review all configuration parameters.
2. Apply the configuration changes.
3. Click **Run factory simulation**.
4. Review the simulation results.
5. Run a new simulation after changing the configuration.
6. Save the simulation under a descriptive scenario name
   if you want to analyze it later.

Saving simulations may be restricted in the public demo.
        """)

    with st.expander(
        "2. Factory Overview — Inspect material flows"
    ):

        st.markdown("""
Factory Overview illustrates the structural
material flows within the factory.

Verify that the correct materials move from
storage locations to production lines and
onward to final assembly.

Use this view to identify incorrect connections,
missing transport routes and unrealistic dependencies.

The diagram is schematic and does not represent
physical distances or a scale-accurate factory layout.
        """)

    with st.expander(
        "3. Factory Results — Analyze the simulation"
    ):

        st.markdown("""
Factory Results displays the results of the latest
simulation performed in Factory Builder.

Investigate:

- Total finished products and fill rate.
- Production by line and day.
- Forklift workload.
- Material shortage and blocking events.
- Inventory levels and completed transports.
- Estimated activity costs.

If the factory configuration changes, a new simulation
must be performed for the results to reflect those changes.
        """)

    with st.expander(
        "4. Factory History — Save and compare simulations"
    ):

        st.markdown("""
When a simulation is saved, its configuration,
results and event data are exported.

In the local version, use **Update data warehouse**
to validate and import new simulation runs.

Each simulation has a unique run ID.
Two simulations can have the same scenario name
but different configurations.

Select the appropriate reference and alternative
simulation runs to compare production volumes,
deliveries and transport performance.
        """)

    with st.expander(
        "5. Executive Dashboard and Production Analytics"
    ):

        st.markdown("""
Use Executive Dashboard to obtain an overall
view of factory performance.

Production Analytics provides more detailed
analysis of individual production lines,
daily variations, capacity and operational issues.

Select the saved simulation run on which
the analysis should be based.

Examples of comparisons include:

- Finished products and delivered units.
- Fill rate and unfulfilled demand.
- Performance before and after a disruption.
- Differences between production lines.
        """)

    with st.expander(
        "6. Scenario Simulator — Perform what-if analysis"
    ):

        st.markdown("""
Select a saved factory simulation as a starting point.

Modify parameters such as production cycle times,
input buffer capacity or production downtime.

Simulate the alternative scenario and compare
its results with the reference scenario.

You can also investigate the effects of activating
overtime for selected production resources.

This demonstrates how changing operating conditions
affects the modeled factory without overwriting
the reference configuration.
        """)

    with st.expander(
        "7. Root Cause Analysis — Identify underlying causes"
    ):

        st.markdown("""
Select a reference scenario and an alternative
scenario containing disruptions.

Begin by examining observed differences in KPIs.

Counterfactual analysis allows the system to simulate
what would have happened if configured disruptions
had been removed.

Use the results to investigate which disruptions
should be prioritized.

The effects of multiple disruptions are not necessarily
additive. Combined recovery may therefore differ
from the sum of individual recovery effects.
        """)

    with st.expander(
        "8. Optimization — Identify an overtime strategy"
    ):

        st.markdown("""
Select a saved scenario containing a production problem.

Specify:

1. The affected production line.
2. The production target.
3. Maximum allowed overtime hours.
4. An optional minimum fill rate requirement.

The system simulates alternative overtime strategies
and compares their estimated costs and operational results.

If none of the evaluated strategies satisfies the
requirements, the system reports that no feasible
alternative was identified.

Weekend overtime can recover production volume
without retroactively improving deliveries
for previously missed customer orders.

Costs are based on synthetic assumptions.

The optimizer selects the best strategy among
the evaluated alternatives, rather than all
theoretically possible factory strategies.
        """)

    with st.expander(
        "9. Predictive Analytics — Use machine learning models"
    ):

        st.markdown("""
The machine learning models were developed using
300 simulation experiments based on the reference factory,
with 240 training observations and 60 test observations.

The experiment variables include:

- Customer demand.
- Door production cycle time (LINE_02).
- Loaded transport time.
- Production downtime on LINE_02.
- Forklift downtime for TRUCK_02.
- Saturday overtime.

The regression model estimates total finished products.

The classification model estimates the risk
of missing the production target.

LINE_02 was selected because it was central to
the original production disruption scenario.

Changes to other production lines or forklifts
can be investigated using Scenario Simulator.

Use **Validate against simulation** to compare
the prediction with a complete simulation.

Pay attention to interpolation and extrapolation warnings.

The models were developed for a specific reference factory.
They are not automatically validated for every
custom factory created in Factory Builder.
        """)

    with st.expander(
        "10. AI Business Agent — Ask business questions"
    ):

        st.markdown("""
The AI Business Agent provides access to the
factory's analytical tools through natural language.

Example questions:

- Which factory simulations are available?
- How many finished products were produced
  in the latest reference scenario?
- How many transport jobs did forklift TRUCK_03 complete
  in the latest reference scenario?
- What production disruption is configured
  in the latest disruption_test scenario?
- How many finished products can be produced
  with six hours of full-factory Saturday overtime
  in the latest disruption_test scenario?

Specify a scenario name or unique run ID
to reduce ambiguity.

Review the tool calls and their results.

Agent responses should be based on system data,
but the language model can still misinterpret
information or make mistakes.
        """)

    with st.expander(
        "11. AI Evaluation — Evaluate agent performance"
    ):

        st.markdown("""
AI Evaluation displays results from saved
evaluation reports.

The baseline and improved agent are compared
using the same development benchmark.

The holdout evaluation uses new questions and
two new factory scenarios to investigate
the agent's ability to generalize within
the simulation environment.

The robustness assessment evaluates the handling
of missing data, confidential information,
fabricated values and tool limitations.

Select a test case to inspect:

- The original question.
- The expected answer.
- The agent's actual response.
- Executed tool calls.
- Recorded model errors.

This page reads saved evaluation results
and does not perform new AI requests.
        """)

    st.subheader("Recommended demo")

    st.markdown("""
A suitable demonstration begins by investigating
the reference factory and comparing its performance
with a factory affected by a component production stop.

Use Root Cause Analysis to investigate
the production loss.

Then use Optimization to evaluate production
recovery through overtime.

Finally, use the AI Business Agent to summarize
the analysis and investigate additional business questions.
    """)


with concepts_tab:

    st.subheader("Operational KPIs")

    st.markdown("""
| KPI | Meaning |
|---|---|
| Finished products | Number of completed final products |
| Produced units | Number of units produced by a specific line |
| Delivered units | Number of units delivered to customers |
| Unfulfilled units | Customer demand that was not fulfilled |
| Fill rate | Delivered units divided by ordered units |
| Material shortage events | Recorded material shortage events |
| Output blocked events | Recorded output blocking events |
| Completed transports | Number of completed transport jobs |
| Cross-area transports | Transport jobs served across factory areas |
| Recorded busy time | Recorded busy time for forklift transport jobs |
| Production gap | Shortfall relative to the production target |
| Overtime cost | Estimated overtime premium |
| Activity cost | Estimated cost of simulated operational activities |
    """)

    st.subheader("Important limitations")

    st.markdown("""
- The system uses synthetic factory data.
- The factory model has not been calibrated against
  a real industrial facility.
- Simulation results depend on defined model assumptions.
- Material shortage and blocking event counts
  are not equivalent to downtime in minutes.
- Economic assumptions do not represent actual
  costs at Volvo or any other company.
- Machine learning predictions depend on
  the training dataset and experimental design.
- AI evaluation results apply to the tested
  questions and scenarios.
- Results support decision-making but do not
  guarantee real-world production outcomes.
    """)