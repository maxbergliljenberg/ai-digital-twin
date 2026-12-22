# AI Digital Twin
### Intelligent Supply Chain System

A simulation-based digital twin for industrial production
and material flows. The project combines Business Intelligence,
Data Engineering, Machine Learning, Optimization and
agent-based AI within an integrated decision support system.

Developed by Max B Liljenberg.

**[Explore the live demo](https://ai-digital-twin-max.streamlit.app/)**

## Project Objective

The system is designed to investigate how changes in
production, material supply and internal logistics affect
a factory's operational and financial performance.

Users can configure a factory, analyze disruptions,
compare scenarios and identify cost-effective actions
to achieve production targets.

All factory data is synthetic.

## Features

| Module | Functionality |
|---|---|
| Home | Introduction, business case and system capabilities |
| Executive Dashboard | Overall production and delivery KPIs |
| Factory Builder | Configuration of production lines, inventory, forklifts and material flows |
| Factory Overview | Visualization of factory structure and material flows |
| Factory Results | Detailed simulation results and financial KPIs |
| Production Analytics | Analysis of production, material shortages and blocked flows |
| Factory History | Historical simulations and scenario comparisons |
| Scenario Simulator | What-if analysis and production disruption simulation |
| Root Cause Analysis | Diagnostic and counterfactual analysis of operational deviations |
| Optimization | Evaluation of overtime strategies and production targets |
| Predictive Analytics | ML-based production forecasting and risk classification |
| AI Business Agent | Natural language analysis and analytical tool calling |
| AI Evaluation | Documented evaluation of AI agent performance |
| System Information | System architecture and detailed user guidance |
| User Guide | Step-by-step introduction to the application |

## System Architecture

```mermaid
flowchart TD
    A[Factory Configuration] --> B[Simulation Engine]
    B --> C[Raw Simulation Events]
    C --> D[Validation and ETL Pipeline]
    D --> E[DuckDB Data Warehouse]
    E --> F[Analytics and KPIs]
    F --> G[Streamlit Dashboards]
    B --> H[Simulation Experiments]
    H --> I[Machine Learning]
    I --> G
    B --> J[Optimization and Diagnostics]
    J --> G
    E --> K[AI Business Agent]
    J --> K
    K --> G
```

## Technology Stack

- **Python** – application logic and data processing
- **SimPy** – discrete-event simulation
- **DuckDB and SQL** – data warehouse and analytical data models
- **Pandas and NumPy** – data processing
- **Scikit-learn** – regression and classification
- **Streamlit and Plotly** – interactive decision support
- **Graphviz** – system architecture visualization
- **GPT-OSS 120B** – AI agent with analytical tool calling
- **OpenRouter and Groq** – model access and inference
- **Pytest** – automated testing

## Business Analysis Example

A component production disruption on LINE_02 causes
the factory to fall short of its weekly production target.

| KPI | Reference | Disruption | Optimized Overtime |
|---|---:|---:|---:|
| Finished products | 1,800 | 1,724 | 1,814 |
| Fill rate | 100% | 96.89% | 96.89% |
| Production shortfall | 0 | 76 | 0 |
| Saturday overtime | 0 h | 0 h | 6 h |

The optimizer identifies six hours of full-factory
Saturday overtime as the lowest-cost feasible option
among the evaluated strategies, given a production
target of 1,800 units and a minimum fill rate of 95%.

Overtime is evaluated in one-hour increments.

Five hours of full-factory overtime result in
1,799 finished products, which is one unit below
the production target.

Six hours result in 1,814 finished products,
exceeding the production target by 14 units.

Overtime restores production volume but does not
retroactively compensate for missed customer deliveries.

## Data Engineering

The system includes a multi-stage data pipeline:

1. Export of raw simulation events.
2. Data quality checks and validation.
3. Loading into the data warehouse.
4. Transformation into staging tables and views.
5. Construction of fact and dimension tables.
6. KPI calculation and reconciliation.
7. Creation of operational analytical models.

The latest validated dataset contains eight
simulation runs and 150,514 events.

## Machine Learning

The production models are based on 300 unique
synthetic simulation experiments, divided into
240 training observations and 60 test observations.

The experimental design includes six variables:

- Customer demand.
- Door production cycle time.
- Loaded transport time.
- Production downtime on LINE_02.
- Forklift downtime for TRUCK_02.
- Saturday overtime.

Random Forest was selected as the regression model
after comparison with alternative models.

| Evaluation | MAE, Finished Products |
|---|---:|
| Standard test dataset | 0.12 |
| New combinations within the experimental design | 0.12 |
| Interpolation | 12.56 |
| Extrapolation | 16.58 |

The stress evaluation demonstrates that prediction
accuracy decreases outside the original parameter levels.

Full simulation can therefore be used to validate
predictions when required.

The models are specific to the reference factory
and do not automatically generalize to custom
factory configurations.

## AI Agent and Evaluation

AI Business Agent uses GPT-OSS 120B with
specialized factory analysis tools.

The agent can retrieve KPIs, compare simulation runs,
perform diagnostics and evaluate alternative
overtime strategies.

| Evaluation | Result |
|---|---:|
| Baseline agent, structured questions | 46/90 (51.11%) |
| Improved agent, structured questions | 85/90 (94.44%) |
| Holdout evaluation | 30/30 (100%) |
| Robustness assessment | 9/10 (90%) |

The improved agent achieved an increase of
43.33 percentage points on the structured
development benchmark.

The improved evaluation included 100 questions,
of which 90 were assessed automatically and
10 through an AI-assisted assessment approved
by the project owner.

The holdout evaluation includes previously unused
questions and new synthetic simulation runs
within the same factory model.

Original benchmark questions and agent responses
are preserved to maintain evaluation transparency.

## Testing

The project achieved 489 passing automated tests
in the latest completed full test run.

Test coverage includes:

- Simulation logic
- Production and transport flows
- Inventory and material management
- Data quality and ETL
- KPI calculations
- Machine learning
- Optimization
- AI tools and agent logic
- Public demo restrictions

## Local Installation

Python 3.12 is recommended.

Install the project dependencies from the root directory:

```bash
python -m pip install -r requirements.txt
```

To use AI Business Agent, create a local `.env` file:

```dotenv
OPENROUTER_API_KEY=your_api_key
```

API keys must never be committed to version control.

Start the application:

```bash
python -m streamlit run app.py
```

Run the automated test suite:

```bash
python -m pytest -q
```

The data warehouse is located at:

```text
data/factory/factory_twin.duckdb
```

If exported simulation runs are available,
the data warehouse can be rebuilt using:

```bash
python -m src.pipeline.run_factory_pipeline
```

## Public Demo Mode

The application includes a separate public demonstration
mode activated through the environment variable:

```dotenv
PUBLIC_DEMO=1
```

Public demo mode restricts:

- Writing to the shared data warehouse.
- Factory size and simulation parameters.
- Overtime optimization.
- AI request usage.

The local development environment retains
full functionality when public demo mode is disabled.

## Limitations

The project uses a synthetic factory model and
is not connected to a real industrial facility.

Economic assumptions, production volumes and
transport parameters are constructed for analytical
and demonstration purposes.

Machine learning and AI evaluation results demonstrate
performance within the investigated simulation scenarios.

They should not be interpreted as verified prediction
accuracy, risk assessment or production readiness
in real industrial operations.

## Developer

**Max B Liljenberg**

Business Administration with a specialization in
Business Intelligence.

Areas of interest:

- Business Intelligence
- Data Analytics
- Artificial Intelligence
- Supply Chain Management
- Business Decision Support